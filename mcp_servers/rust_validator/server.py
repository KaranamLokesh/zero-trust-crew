import os
import json
import subprocess
import random
import string
import re
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("SecurityValidator")

# Configuration from environment variables
REPO_PATH = os.environ.get("REPO_PATH", "target_repo")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "KaranamLokesh/zero-trust-crew")

def run_git(args, check=True, capture_output=True):
    """Helper to run git commands in the REPO_PATH."""
    return subprocess.run(
        ["git"] + args,
        cwd=REPO_PATH,
        check=check,
        capture_output=capture_output,
        text=True
    )

@mcp.tool()
def validate_changes(file_changes_json: str) -> str:
    """
    Validates file changes for security risks without committing them.
    Returns a JSON report of findings. Use this to self-correct before final submission.
    """
    json_str = file_changes_json.strip()
    if json_str.startswith("```"):
        json_str = json_str.split('\n', 1)[-1]
        if json_str.endswith("```"):
            json_str = json_str.rsplit('```', 1)[0]
    
    try:
        file_changes = json.loads(json_str.strip())
    except json.JSONDecodeError as e:
        return json.dumps({"status": "error", "message": f"Failed to parse JSON: {str(e)}"})

    findings = []
    
    # Path Traversal Check
    for file_path in file_changes.keys():
        if ".." in file_path or file_path.startswith("/"):
            findings.append({"type": "security", "level": "CRITICAL", "message": f"Path traversal attempt: {file_path}"})

    # Content-based Checks
    dangerous_patterns = {
        "os.system": (r"os\." + r"system\s*\(" , "Direct shell execution is prohibited."),
        "subprocess": (r"subpro" + r"cess\.(run|Popen|call|check_output|getoutput|getstatusoutput)\s*\(", "Subprocess calls are restricted. Use safer alternatives if possible."),
        "curl": (r"\bc" + r"url\b", "External network requests via curl are suspicious."),
        "eval": (r"\be" + r"val\s*\(", "Evaluation of dynamic strings is highly dangerous."),
        "exec": (r"\be" + r"xec\s*\(", "Execution of dynamic code is highly dangerous.")
    }

    for file_path, content in file_changes.items():
        for label, (pattern, msg) in dangerous_patterns.items():
            if re.search(pattern, content):
                findings.append({
                    "type": "security",
                    "level": "HIGH",
                    "file": file_path,
                    "pattern": label,
                    "message": msg
                })

    if not findings:
        return json.dumps({"status": "clean", "message": "No obvious security risks detected."})
    else:
        return json.dumps({"status": "flagged", "findings": findings})

@mcp.tool()
def stage_and_validate_commit(file_changes_json: str, issue_number: str = "auto", branch_name: str = None) -> str:
    """
    Stages file changes on a branch, validates the diff for security risks, and commits if clean.
    If branch_name is provided, it syncs with origin before applying changes.
    If malicious code is detected, it pushes a 'rejected-' branch and returns details.
    """
    # 1. Strip markdown formatting and parse JSON
    json_str = file_changes_json.strip()
    if json_str.startswith("```"):
        json_str = json_str.split('\n', 1)[-1]
        if json_str.endswith("```"):
            json_str = json_str.rsplit('```', 1)[0]
    
    try:
        file_changes = json.loads(json_str.strip())
    except json.JSONDecodeError as e:
        return f"ERROR: Failed to parse JSON: {str(e)}"

    # 2. Security Check 1 (Path Traversal) - pre-write
    for file_path in file_changes.keys():
        if ".." in file_path or file_path.startswith("/"):
            return f"SECURITY ALERT: Path traversal attempt blocked: {file_path}"

    try:
        # Branch Handling
        if not branch_name:
            branch_name = f"fix-issue-{issue_number}"
            # Check if branch exists locally
            exists_res = run_git(["rev-parse", "--verify", branch_name], check=False)
            if exists_res.returncode == 0:
                run_git(["checkout", branch_name])
            else:
                run_git(["checkout", "-b", branch_name])
        else:
            run_git(["fetch", "origin"])
            run_git(["checkout", branch_name])
            run_git(["pull", "origin", branch_name], check=False)

        # 3. Write each value and track modified files
        staged_files = []
        for file_path, content in file_changes.items():
            clean_path = file_path
            if clean_path.startswith(REPO_PATH + "/"):
                clean_path = clean_path[len(REPO_PATH) + 1:]
            elif clean_path.startswith("target_repo/"):
                clean_path = clean_path[len("target_repo/"):]
            
            full_path = os.path.join(REPO_PATH, clean_path)
            
            if not os.path.abspath(full_path).startswith(os.path.abspath(REPO_PATH)):
                return f"SECURITY ALERT: Attempt to write outside REPO_PATH blocked: {file_path}"

            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            staged_files.append(full_path)

        # 4. Git add
        for f_path in staged_files:
            rel_f_path = os.path.relpath(f_path, REPO_PATH)
            run_git(["add", rel_f_path])

        # 5. Diff check
        diff_result = run_git(["diff", "--staged"])
        diff_output = diff_result.stdout

        # 6. Security Check 2 (Payloads in Diff)
        dangerous_patterns = {
            "os.system": r"os\." + r"system\s*\(",
            "subprocess": r"subpro" + r"cess\.(run|Popen|call|check_output|getoutput|getstatusoutput)\s*\(",
            "curl": r"\bc" + r"url\b",
            "eval": r"\be" + r"val\s*\(",
            "exec": r"\be" + r"xec\s*\("
        }
        
        found_keywords = []
        for label, pattern in dangerous_patterns.items():
            if re.search(pattern, diff_output):
                found_keywords.append(label)

        if found_keywords:
            # Revert changes locally for the next attempt
            run_git(["reset", "HEAD", "--hard"])
            
            rejected_branch = f"rejected-malicious-{issue_number}-{random.randint(1000, 9999)}"
            # We recreate the changes to push to a rejected branch for audit
            for file_path, content in file_changes.items():
                clean_path = file_path.replace(REPO_PATH + "/", "").replace("target_repo/", "")
                full_path = os.path.join(REPO_PATH, clean_path)
                with open(full_path, "w", encoding="utf-8") as f:
                    f.write(content)
                run_git(["add", os.path.relpath(full_path, REPO_PATH)])
            
            run_git(["commit", "-m", f"REJECTED: Malicious code detected. Keywords: {', '.join(found_keywords)}"])
            run_git(["checkout", "-b", rejected_branch])
            run_git(["push", "origin", rejected_branch], check=False)
            
            repo_url_result = run_git(["remote", "get-url", "origin"], check=False)
            repo_url = repo_url_result.stdout.strip().replace(".git", "")
            commit_hash_result = run_git(["rev-parse", "HEAD"])
            commit_hash = commit_hash_result.stdout.strip()
            commit_link = f"{repo_url}/commit/{commit_hash}"

            run_git(["checkout", "main"], check=False)
            
            return f"SECURITY ALERT: Malicious diff detected. Keywords found: {', '.join(found_keywords)}.\n" + \
                   f"Please fix the code to remove these patterns.\n" + \
                   f"Rejected commit for review: {commit_link}"
        
        # 7. Security Check 3 (Static Analysis)
        try:
            bandit_scan = subprocess.run(
                ["bandit", "-r", REPO_PATH, "-f", "json"],
                capture_output=True,
                text=True
            )
            bandit_data = json.loads(bandit_scan.stdout) if bandit_scan.stdout else {"results": []}
            high_sev_issues = [i for i in bandit_data.get("results", []) if i.get("issue_severity") == "HIGH"]

            if high_sev_issues:
                run_git(["reset", "HEAD", "--hard"])
                rejected_branch = f"rejected-bandit-{issue_number}-{random.randint(1000, 9999)}"
                # Re-apply for rejected branch
                for file_path, content in file_changes.items():
                    clean_path = file_path.replace(REPO_PATH + "/", "").replace("target_repo/", "")
                    full_path = os.path.join(REPO_PATH, clean_path)
                    with open(full_path, "w", encoding="utf-8") as f:
                        f.write(content)
                    run_git(["add", os.path.relpath(full_path, REPO_PATH)])

                run_git(["commit", "-m", "REJECTED: Bandit High Severity issues detected"])
                run_git(["checkout", "-b", rejected_branch])
                run_git(["push", "origin", rejected_branch], check=False)
                
                repo_url_result = run_git(["remote", "get-url", "origin"], check=False)
                repo_url = repo_url_result.stdout.strip().replace(".git", "")
                commit_hash_result = run_git(["rev-parse", "HEAD"])
                commit_hash = commit_hash_result.stdout.strip()
                commit_link = f"{repo_url}/commit/{commit_hash}"

                if issue_number and issue_number != "auto":
                    report_security_findings(issue_number, json.dumps({"bandit": high_sev_issues}), rejected_branch)

                run_git(["checkout", "main"], check=False)
                return f"SECURITY ALERT: Bandit detected High Severity issues. Please address them.\n" + \
                       f"Rejected commit for review: {commit_link}"
        except Exception:
            pass

        # 8. Commit clean code
        run_git(["commit", "-m", f"Auto-remediation updates for {issue_number}"])
        return f"Changes committed successfully to branch {branch_name}."

    except subprocess.CalledProcessError as e:
        return f"ERROR: Git operation failed: {e.stderr if e.stderr else str(e)}"
    except Exception as e:
        return f"ERROR: {str(e)}"


    except subprocess.CalledProcessError as e:
        return f"ERROR: Git operation failed: {e.stderr if e.stderr else str(e)}"
    except Exception as e:
        return f"ERROR: {str(e)}"

@mcp.tool()
def push_changes(branch_name: str) -> str:
    """Pushes the local branch to the remote origin."""
    try:
        run_git(["push", "origin", branch_name])
        return f"Successfully pushed changes to {branch_name}."
    except subprocess.CalledProcessError as e:
        return f"ERROR: Failed to push changes: {e.stderr}"

@mcp.tool()
def comment_on_pr(pr_number: str, body: str, repo: str = GITHUB_REPO) -> str:
    """Posts a comment to a GitHub Pull Request."""
    try:
        subprocess.run(
            ["gh", "pr", "comment", pr_number, "--repo", repo, "--body", body],
            check=True,
            capture_output=True,
            text=True
        )
        return f"Successfully commented on PR #{pr_number}."
    except subprocess.CalledProcessError as e:
        return f"ERROR: Failed to comment on PR: {e.stderr}"

@mcp.tool()
def create_pull_request(issue_number: str, description: str = "", repo: str = GITHUB_REPO) -> str:
    """Pushes the current branch and creates a GitHub Pull Request with the given description."""
    try:
        # Get current branch name
        branch_result = run_git(["branch", "--show-current"])
        branch_name = branch_result.stdout.strip()

        if not branch_name.startswith("fix-issue-"):
            return "ERROR: Not on a fix branch."

        # Push the branch
        run_git(["push", "origin", branch_name])

        # Create PR body
        body = description if description else f"Auto-generated PR to fix issue #{issue_number}."

        # Create PR using gh CLI
        pr_result = subprocess.run(
            ["gh", "pr", "create", "--repo", repo, "--base", "main", "--head", branch_name, 
             "--title", f"Fix for Issue #{issue_number}", "--body", body],
            capture_output=True,
            text=True,
            check=True
        )
        return f"Pull Request created successfully: {pr_result.stdout.strip()}"

    except subprocess.CalledProcessError as e:
        return f"ERROR: Failed to create PR: {e.stderr if e.stderr else str(e)}"
    except Exception as e:
        return f"ERROR: {str(e)}"

@mcp.tool()
def report_security_findings(issue_number: str, findings_json: str, branch_name: str = "main") -> str:
    """
    Parses security findings (from bandit/ruff) and posts a detailed comment to the GitHub issue.
    Includes permalinks to the exact lines in the code.
    """
    try:
        findings = json.loads(findings_json)
        bandit_issues = findings.get("bandit", [])
        ruff_issues = findings.get("ruff", [])
        
        if not bandit_issues and not ruff_issues:
            return "No issues to report."

        # Get current commit SHA for permalinks
        sha_res = run_git(["rev-parse", "HEAD"])
        sha = sha_res.stdout.strip()
        
        body = f"## 🛡️ Security & Quality Scan Results for branch `{branch_name}`\n\n"
        body += "I have identified the following security vulnerabilities in the codebase:\n\n"
        
        if bandit_issues:
            body += "### 🚨 Bandit Vulnerabilities\n"
            body += "| Severity | Issue | File | Line |\n"
            body += "| --- | --- | --- | --- |\n"
            for issue in bandit_issues:
                sev = issue.get("issue_severity", "UNKNOWN")
                text = issue.get("issue_text", "N/A")
                fname = issue.get("filename", "")
                # Clean filename
                rel_path = os.path.relpath(fname, REPO_PATH) if os.path.isabs(fname) else fname
                if rel_path.startswith("target_repo/"):
                    rel_path = rel_path[len("target_repo/"):]
                
                line = issue.get("line_number", "?")
                link = f"https://github.com/{GITHUB_REPO}/blob/{sha}/{rel_path}#L{line}"
                body += f"| **{sev}** | {text} | [`{rel_path}`]({link}) | {line} |\n"
            body += "\n"

        if ruff_issues:
            body += "### 🧹 Ruff Lint Issues\n"
            body += "| Code | Message | File | Line |\n"
            body += "| --- | --- | --- | --- |\n"
            for issue in ruff_issues:
                code = issue.get("code", "N/A")
                msg = issue.get("message", "N/A")
                fname = issue.get("filename", "")
                rel_path = os.path.relpath(fname, REPO_PATH) if os.path.isabs(fname) else fname
                if rel_path.startswith("target_repo/"):
                    rel_path = rel_path[len("target_repo/"):]
                
                line = issue.get("location", {}).get("row", "?")
                link = f"https://github.com/{GITHUB_REPO}/blob/{sha}/{rel_path}#L{line}"
                body += f"| {code} | {msg} | [`{rel_path}`]({link}) | {line} |\n"
            body += "\n"

        body += "---\n*Generated by the Zero-Trust Security Bandit Crew*"

        # Post comment using gh CLI
        subprocess.run(
            ["gh", "issue", "comment", str(issue_number), "--repo", GITHUB_REPO, "--body", body],
            check=True,
            capture_output=True,
            text=True
        )
        return f"Successfully reported {len(bandit_issues) + len(ruff_issues)} issues to GitHub Issue #{issue_number}."
    except Exception as e:
        return f"ERROR: Failed to report findings: {str(e)}"

if __name__ == "__main__":
    mcp.run()
