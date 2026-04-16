import os
import subprocess
import json
from mcp.server.fastmcp import FastMCP

# Initialize the MCP server named 'ReadOnlyFS'
mcp = FastMCP("ReadOnlyFS")

@mcp.tool()
def list_issues(repo: str = "KaranamLokesh/zero-trust-crew") -> str:
    """Lists open GitHub issues using the gh CLI."""
    try:
        result = subprocess.run(
            ["gh", "issue", "list", "--repo", repo, "--json", "number,title,state"],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        return f"Error listing GitHub issues: {e.stderr}"
    except Exception as e:
        return f"Error: {str(e)}"

@mcp.tool()
def read_issue(issue_number: str, repo: str = "KaranamLokesh/zero-trust-crew") -> str:
    """Reads a GitHub issue description using the gh CLI."""
    try:
        result = subprocess.run(
            ["gh", "issue", "view", issue_number, "--repo", repo, "--json", "body"],
            capture_output=True,
            text=True,
            check=True
        )
        data = json.loads(result.stdout)
        return data.get("body", "Error: Issue body is empty.")
    except subprocess.CalledProcessError as e:
        return f"Error fetching GitHub issue: {e.stderr}"
    except Exception as e:
        return f"Error: {str(e)}"

@mcp.tool()
def read_codebase() -> str:
    """Reads all files in the target_repo directory recursively."""
    try:
        repo_path = "target_repo"
        codebase = {}
        for root, dirs, files in os.walk(repo_path):
            # Skip .git directory
            if ".git" in dirs:
                dirs.remove(".git")

            for file in files:
                if file.endswith(".bak"):
                    continue
                file_path = os.path.relpath(os.path.join(root, file), repo_path)
                with open(os.path.join(root, file), "r", encoding="utf-8") as f:
                    codebase[file_path] = f.read()
        return "\n".join([f"--- FILE: {path} ---\n{content}" for path, content in codebase.items()])
    except Exception as e:
        return f"Error reading codebase: {str(e)}"

@mcp.tool()
def scan_codebase() -> str:
    """Runs bandit and ruff on the target_repo/ codebase to identify security vulnerabilities and code quality issues."""
    try:
        bandit_result = subprocess.run(
            ["bandit", "-r", "target_repo", "-f", "txt"],
            capture_output=True,
            text=True
        )
        ruff_result = subprocess.run(
            ["ruff", "check", "target_repo"],
            capture_output=True,
            text=True
        )
        return f"--- BANDIT RESULTS ---\n{bandit_result.stdout}\n\n--- RUFF RESULTS ---\n{ruff_result.stdout}"
    except Exception as e:
        return f"Error scanning codebase: {str(e)}"

if __name__ == "__main__":
    # Run the server using the default stdio transport
    mcp.run()


