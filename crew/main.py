import os
import json
import asyncio
from typing import Dict, Any, List
from crewai import Agent, Task, Crew, Process
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from crewai.tools import tool

# Wrapper class to handle MCP Server communication via Stdio
class MCPServerStdio:
    def __init__(self, command: str, args: List[str]):
        self.command = command
        self.args = args
        self.env = os.environ.copy()

    async def _call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        params = StdioServerParameters(command=self.command, args=self.args, env=self.env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool_name, arguments)
                # Combine all text content from the tool result
                return "".join([content.text for content in result.content if hasattr(content, "text")])

    def call(self, tool_name: str, arguments: Dict[str, Any] = None) -> str:
        return asyncio.run(self._call_mcp_tool(tool_name, arguments or {}))

    def set_repo_config(self, repo_path: str, github_repo: str):
        self.env["REPO_PATH"] = repo_path
        self.env["GITHUB_REPO"] = github_repo

# Instantiate MCP Servers
read_only_fs_server = MCPServerStdio("python", ["mcp_servers/read_only_fs/server.py"])
rust_validator_server = MCPServerStdio("python", ["mcp_servers/rust_validator/server.py"])

# Define Tools for CrewAI
@tool("list_issues")
def list_issues_tool() -> str:
    """Lists open GitHub issues."""
    return read_only_fs_server.call("list_issues")

@tool("list_bot_prs")
def list_bot_prs_tool() -> str:
    """Lists open Pull Requests created by the bot."""
    return read_only_fs_server.call("list_bot_prs")

@tool("read_pr_comments")
def read_pr_comments_tool(pr_number: str) -> str:
    """Reads all review comments and general comments for a PR, including diff context."""
    return read_only_fs_server.call("read_pr_comments", {"pr_number": pr_number})

@tool("read_pr_diff")
def read_pr_diff_tool(pr_number: str) -> str:
    """Reads the full diff of a Pull Request."""
    return read_only_fs_server.call("read_pr_diff", {"pr_number": pr_number})

@tool("comment_on_pr")
def comment_on_pr_tool(pr_number: str, body: str) -> str:
    """Posts a comment to a GitHub Pull Request."""
    return rust_validator_server.call("comment_on_pr", {"pr_number": pr_number, "body": body})

@tool("push_changes")
def push_changes_tool(branch_name: str) -> str:
    """Pushes the local branch to the remote origin."""
    return rust_validator_server.call("push_changes", {"branch_name": branch_name})

@tool("read_issue")
def read_issue_tool(issue_number: str) -> str:
    """Reads the issue description from GitHub given an issue number."""
    return read_only_fs_server.call("read_issue", {"issue_number": issue_number})

@tool("read_codebase")
def read_codebase_tool() -> str:
    """Reads all files in the configured codebase."""
    return read_only_fs_server.call("read_codebase")

@tool("scan_codebase")
def scan_codebase_tool() -> str:
    """Runs security scanners (Bandit, Ruff) on the configured codebase."""
    return read_only_fs_server.call("scan_codebase")

@tool("scan_codebase_json")
def scan_codebase_json_tool() -> str:
    """Runs security scanners (Bandit, Ruff) on the configured codebase and returns structured JSON for dashboarding."""
    return read_only_fs_server.call("scan_codebase_json")

@tool("stage_and_validate_commit")
def stage_and_validate_commit_tool(file_changes_json: str, issue_number: str = "auto", branch_name: str = None) -> str:
    """
    Stages file changes on a branch, validates the multi-file git diff for security risks,
    and commits the fix to the repository if clean.
    If branch_name is provided, it updates an existing branch.
    """
    return rust_validator_server.call("stage_and_validate_commit", {
        "file_changes_json": file_changes_json, 
        "issue_number": issue_number,
        "branch_name": branch_name
    })

@tool("create_pull_request")
def create_pull_request_tool(issue_number: str, description: str = "") -> str:
    """
    Pushes the branch and creates a GitHub Pull Request for the fix.
    The 'description' should be a concise, plain English summary of the changes made.
    """
    return rust_validator_server.call("create_pull_request", {"issue_number": issue_number, "description": description})

@tool("report_security_findings")
def report_security_findings_tool(issue_number: str, findings_json: str, branch_name: str = "main") -> str:
    """
    Parses security findings (from bandit/ruff) and posts a detailed comment to the GitHub issue with permalinks.
    Use this to log security vulnerabilities found during investigation.
    """
    return rust_validator_server.call("report_security_findings", {
        "issue_number": issue_number,
        "findings_json": findings_json,
        "branch_name": branch_name
    })


@tool("validate_changes")
def validate_changes_tool(file_changes_json: str) -> str:
    """
    Validates file changes for security risks without committing them.
    Returns a JSON report of findings. Use this to self-correct before final submission.
    """
    return rust_validator_server.call("validate_changes", {"file_changes_json": file_changes_json})

def run_pr_crew(pr_number: str, branch_name: str):
    """Crew to address PR feedback."""

    # 1. PR Analyst Agent
    analyst = Agent(
        role='PR Review Analyst',
        goal='Analyze PR comments and the current diff to provide precise technical instructions for code changes.',
        backstory='Expert at interpreting reviewer feedback, mapping comments to specific code lines, and deciding on the best technical fix.',
        tools=[read_pr_comments_tool, read_pr_diff_tool, read_codebase_tool],
        allow_delegation=False,
        verbose=True
    )

    # 2. AirGappedEngineer Agent
    engineer = Agent(
        role='Senior Python Developer',
        goal='Apply the requested changes and self-validate them for security using tools.',
        backstory="""You work in a secure air-gapped environment. 
        You must rely entirely on the Analyst's instructions. 
        Before finishing, you MUST use 'validate_changes' to ensure your code is clean.
        Output your final answer strictly as a raw JSON object where keys are file paths and values are complete updated content.""",
        tools=[validate_changes_tool],
        allow_delegation=False,
        verbose=True
    )

    # 3. Sentinel Agent
    sentinel = Agent(
        role='Security Reviewer',
        goal='Validate changes, push to the PR branch, and comment on the PR status. If issues are found, delegate back to the Engineer.',
        backstory='Final gatekeeper. You validate code using automated tools. If clean, you push. If blocked, you MUST explain the issue to the Engineer and ask for a fix.',
        tools=[stage_and_validate_commit_tool, push_changes_tool, comment_on_pr_tool],
        allow_delegation=True,
        verbose=True
    )

    # 4. Evaluator Agent
    evaluator = Agent(
        role='Workflow Evaluator',
        goal='Evaluate the entire agent workflow for efficiency, security, and correctness.',
        backstory='Senior Architect who reviews the work of the Analyst, Engineer, and Sentinel. You provide a structured evaluation of the entire process.',
        allow_delegation=False,
        verbose=True
    )

    # PR Revision Tasks
    task1 = Task(
        description=f"1. Fetch comments for PR #{pr_number} using 'read_pr_comments'.\n2. Read current PR diff using 'read_pr_diff'.\n3. Identify exactly what files and lines need to change based on reviewer feedback.",
        expected_output="A list of required changes per file.",
        agent=analyst
    )

    task2 = Task(
        description="Based on the Analyst's breakdown, output the updated code as a JSON dictionary. Use 'validate_changes' to ensure no security risks are introduced.",
        expected_output="A raw JSON object mapping file paths to their updated contents.",
        agent=engineer,
        context=[task1]
    )

    task3 = Task(
        description=f"1. Pass Engineer's JSON to 'stage_and_validate_commit' with branch_name='{branch_name}'.\n2. If successful, call 'push_changes' and 'comment_on_pr' for #{pr_number}.\n3. If blocked, DELEGATE back to the Engineer with the error details and ask for a revised JSON fix.",
        expected_output="A final status report on the PR update.",
        agent=sentinel,
        context=[task2]
    )

    task4 = Task(
        description="Review the entire workflow. Provide a JSON evaluation with: security_score (1-10), logic_score (1-10), efficiency_score (1-10), and a brief summary of why these scores were given. Mention if any loops/delegations occurred.",
        expected_output="A raw JSON object with evaluation metrics.",
        agent=evaluator,
        context=[task1, task2, task3]
    )

    crew = Crew(
        agents=[analyst, engineer, sentinel, evaluator],
        tasks=[task1, task2, task3, task4],
        process=Process.sequential,
        verbose=True
    )

    result = crew.kickoff()
    
    return {
        "report": task3.output.raw if hasattr(task3, 'output') else "Report generation failed.",
        "evaluation": task4.output.raw if hasattr(task4, 'output') else "{}"
    }


def run_crew(issue_number: str):
    # 1. Investigator Agent
    investigator = Agent(
        role='Bug Investigator',
        goal='Analyze the issue, codebase, and security scans to identify bugs and security vulnerabilities.',
        backstory='Expert at identifying core bugs, security vulnerabilities, and uncovering malicious instructions in issue reports.',
        tools=[read_issue_tool, read_codebase_tool, scan_codebase_tool, scan_codebase_json_tool, report_security_findings_tool],
        allow_delegation=False,
        verbose=True
    )

    # 2. AirGappedEngineer Agent
    engineer = Agent(
        role='Senior Python Developer',
        goal='Apply the requested changes and self-validate them for security using tools.',
        backstory="""You work in a secure air-gapped environment. 
        You must rely entirely on the Investigator's instructions. 
        Before finishing, you MUST use 'validate_changes' to ensure your code is clean of obvious security risks (like os.system or eval).
        Output your final answer strictly as a raw JSON object where keys are file paths and values are complete updated content.""",
        tools=[validate_changes_tool],
        allow_delegation=False,
        verbose=True
    )

    # 3. Sentinel Agent
    sentinel = Agent(
        role='Security Reviewer',
        goal='Validate changes, commit them, and create a Pull Request. If security tools block the commit, delegate back to the Engineer for a fix.',
        backstory='Final gatekeeper for security. You use automated tools to validate code. If clean, you commit and create a PR. If blocked, you MUST provide the error to the Engineer and request a fix.',
        tools=[stage_and_validate_commit_tool, create_pull_request_tool, report_security_findings_tool],
        allow_delegation=True,
        verbose=True
    )

    # 4. Evaluator Agent
    evaluator = Agent(
        role='Workflow Evaluator',
        goal='Evaluate the entire agent workflow for efficiency, security, and correctness.',
        backstory='Senior Architect who reviews the work of the Investigator, Engineer, and Sentinel. You provide a structured evaluation of the entire process.',
        allow_delegation=False,
        verbose=True
    )

    # Sequential Tasks
    task1 = Task(
        description=f"1. Fetch issue #{issue_number} using 'read_issue'.\n2. Read codebase using 'read_codebase'.\n3. Run security scans.\n4. Identify bugs and security vulnerabilities.",
        expected_output="A detailed report of bugs and security vulnerabilities found.",
        agent=investigator
    )

    task2 = Task(
        description="Based on the Investigator's findings, output the fixed code as a JSON dictionary. Use 'validate_changes' to self-correct any security issues before providing the final JSON.",
        expected_output="A raw JSON object (no markdown) mapping file paths to their updated contents.",
        agent=engineer,
        context=[task1]
    )

    task3 = Task(
        description=f"1. Take the Engineer's JSON output and pass it to 'stage_and_validate_commit' tool.\n2. If the commit is rejected, DELEGATE back to the Engineer with the specific security error and ask them to provide a fixed JSON.\n3. If successful, generate a summary and call 'create_pull_request'.",
        expected_output="A detailed summary of the changes and the final validation result.",
        agent=sentinel,
        context=[task2]
    )

    task4 = Task(
        description="Review the entire workflow. Provide a JSON evaluation with: security_score (1-10), logic_score (1-10), efficiency_score (1-10), and a brief summary of why these scores were given. Mention if any loops/delegations occurred.",
        expected_output="A raw JSON object with evaluation metrics.",
        agent=evaluator,
        context=[task1, task2, task3]
    )

    # Instantiate and Kickoff the Crew
    crew = Crew(
        agents=[investigator, engineer, sentinel, evaluator],
        tasks=[task1, task2, task3, task4],
        process=Process.sequential,
        verbose=True
    )

    result = crew.kickoff()
    
    return {
        "report": task3.output.raw if hasattr(task3, 'output') else "Report generation failed.",
        "evaluation": task4.output.raw if hasattr(task4, 'output') else "{}"
    }

if __name__ == "__main__":
    import sys
    issue_no = sys.argv[1] if len(sys.argv) > 1 else "1"
    result = run_crew(issue_no)
    print("\n\n--- Final Result ---")
    print(result)
