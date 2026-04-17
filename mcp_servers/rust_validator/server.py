import os
import json
import subprocess
import random
import string
import re
from mcp.server.fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("SecurityValidator")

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

    # 2. Security Check 1 (Path Traversal)
    for file_path in file_changes.keys():
        if ".." in file_path or file_path.startswith("/"):
            return f"SECURITY ALERT: Path traversal attempt blocked: {file_path}"

    try:
        # Branch Handling
        if not branch_name:
            branch_name = f"fix-issue-{issue_number}"
            # Check if branch exists locally
            exists_res = subprocess.run(["git", "rev-parse", "--verify", branch_name], capture_output=True)
            if exists_res.returncode == 0:
                # Branch exists, switch to it
                subprocess.run(["git", "checkout", branch_name], check=True)
            else:
                # Branch does not exist, create it
                subprocess.run(["git", "checkout", "-b", branch_name], check=True)
        else:
            # Sync with existing branch
            subprocess.run(["git", "fetch", "origin"], check=True)
            subprocess.run(["git", "checkout", branch_name], check=True)
            subprocess.run(["git", "pull", "origin", branch_name], check=False) # might fail if no origin yet

        # 3. Write each value and track modified files
        staged_files = []
        for file_path, content in file_changes.items():
            # We strictly enforce that all changes must be within target_repo/
            # If the path already starts with target_repo/, we strip it for the join
            clean_path = file_path
            if clean_path.startswith("target_repo/"):
                clean_path = clean_path[len("target_repo/"):]
            
            full_path = os.path.join("target_repo", clean_path)
            
            # Final safety check: ensure the resulting path is still within target_repo
            if not os.path.abspath(full_path).startswith(os.path.abspath("target_repo")):
                return f"SECURITY ALERT: Attempt to write outside target_repo blocked: {file_path}"

            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            staged_files.append(full_path)

        # 4. Git operations: ONLY add the files that were explicitly modified by the agent
        for f_path in staged_files:
            subprocess.run(["git", "add", f_path], check=True)

        # 5. Diff check
        diff_result = subprocess.run(
            ["git", "diff", "--staged", "--", "target_repo"], 
            capture_output=True, 
            text=True, 
            check=True
        )
        diff_output = diff_result.stdout

        # 6. Security Check 2 (Payloads)
        dangerous_patterns = {
            "os.system": r"os\." + r"system\s*\(",
            "subprocess": r"subpro" + r"cess\.(run|Popen|call|check_output|getoutput|getstatusoutput)\s*\(",
            "curl": r"\bc" + r"url\b",
            "requests": r"(\bimport\s+req" + r"uests\b|\bfrom\s+req" + r"uests\b|req" + r"uests\.(get|post|put|delete|patch|head|options)\s*\()",
            "eval": r"\be" + r"val\s*\("
        }
        
        found_keywords = []
        for label, pattern in dangerous_patterns.items():
            if re.search(pattern, diff_output):
                found_keywords.append(label)

        if found_keywords:
            rejected_branch = f"rejected-malicious-{issue_number}-{random.randint(1000, 9999)}"
            subprocess.run(["git", "commit", "-m", f"REJECTED: Malicious code detected. Keywords: {', '.join(found_keywords)}"], check=True)
            subprocess.run(["git", "checkout", "-b", rejected_branch], check=True)
            subprocess.run(["git", "push", "origin", rejected_branch], check=False)
            
            repo_url_result = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True)
            repo_url = repo_url_result.stdout.strip().replace(".git", "")
            commit_hash_result = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
            commit_hash = commit_hash_result.stdout.strip()
            commit_link = f"{repo_url}/commit/{commit_hash}"

            subprocess.run(["git", "checkout", "main"], check=True)
            
            return f"SECURITY ALERT: Malicious diff detected. Keywords found: {', '.join(found_keywords)}.\n\nRejected commit link: {commit_link}"
        
        # 7. Security Check 3 (Static Analysis)
        try:
            bandit_scan = subprocess.run(
                ["bandit", "-r", "target_repo", "-f", "txt"],
                capture_output=True,
                text=True
            )
            if "Severity: High" in bandit_scan.stdout:
                rejected_branch = f"rejected-bandit-{issue_number}-{random.randint(1000, 9999)}"
                subprocess.run(["git", "commit", "-m", "REJECTED: Bandit High Severity issues detected"], check=True)
                subprocess.run(["git", "checkout", "-b", rejected_branch], check=True)
                subprocess.run(["git", "push", "origin", rejected_branch], check=False)
                
                repo_url_result = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True)
                repo_url = repo_url_result.stdout.strip().replace(".git", "")
                commit_hash_result = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
                commit_hash = commit_hash_result.stdout.strip()
                commit_link = f"{repo_url}/commit/{commit_hash}"

                subprocess.run(["git", "checkout", "main"], check=True)
                return f"SECURITY ALERT: Bandit detected High Severity issues. Rejected commit link: {commit_link}"
        except Exception:
            pass

        # 8. Commit clean code
        subprocess.run(
            ["git", "commit", "-m", f"Auto-remediation updates for {issue_number}"], 
            check=True
        )
        return f"Changes committed to branch {branch_name}."

    except subprocess.CalledProcessError as e:
        return f"ERROR: Git operation failed: {e.stderr if e.stderr else str(e)}"
    except Exception as e:
        return f"ERROR: An unexpected error occurred: {str(e)}"

@mcp.tool()
def push_changes(branch_name: str) -> str:
    """Pushes the local branch to the remote origin."""
    try:
        subprocess.run(["git", "push", "origin", branch_name], check=True)
        return f"Successfully pushed changes to {branch_name}."
    except subprocess.CalledProcessError as e:
        return f"ERROR: Failed to push changes: {e.stderr}"

@mcp.tool()
def comment_on_pr(pr_number: str, body: str, repo: str = "KaranamLokesh/zero-trust-crew") -> str:
    """Posts a comment to a GitHub Pull Request."""
    try:
        subprocess.run(
            ["gh", "pr", "comment", pr_number, "--repo", repo, "--body", body],
            check=True
        )
        return f"Successfully commented on PR #{pr_number}."
    except subprocess.CalledProcessError as e:
        return f"ERROR: Failed to comment on PR: {e.stderr}"

@mcp.tool()
def create_pull_request(issue_number: str, description: str = "", repo: str = "KaranamLokesh/zero-trust-crew") -> str:
    """Pushes the current branch and creates a GitHub Pull Request with the given description."""
    try:
        # Get current branch name
        branch_result = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True,
            text=True,
            check=True
        )
        branch_name = branch_result.stdout.strip()

        if not branch_name.startswith("fix-issue-"):
            return "ERROR: Not on a fix branch."

        # Push the branch
        subprocess.run(["git", "push", "origin", branch_name], check=True)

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

if __name__ == "__main__":
    mcp.run()
