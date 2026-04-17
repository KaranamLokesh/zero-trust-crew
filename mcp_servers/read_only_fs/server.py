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
def list_bot_prs(repo: str = "KaranamLokesh/zero-trust-crew") -> str:
    """Lists open Pull Requests created by the bot using the gh CLI."""
    try:
        # We filter by PRs that have 'fix-issue-' in their head branch name or are authored by @me
        result = subprocess.run(
            ["gh", "pr", "list", "--repo", repo, "--json", "number,title,state,headRefName,url"],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        return f"Error listing PRs: {e.stderr}"
    except Exception as e:
        return f"Error: {str(e)}"

@mcp.tool()
def read_pr_comments(pr_number: str, repo: str = "KaranamLokesh/zero-trust-crew") -> str:
    """
    Reads all review comments and general comments for a PR.
    Includes the diff hunk (context) for review comments to help the agent understand exactly what code is being discussed.
    """
    try:
        # Fetch reviews and general comments
        result = subprocess.run(
            ["gh", "pr", "view", pr_number, "--repo", repo, "--json", "reviews,comments"],
            capture_output=True,
            text=True,
            check=True
        )
        data = json.loads(result.stdout)
        
        output = [f"--- Review Comments for PR #{pr_number} ---"]
        
        # Process Reviews (which contain inline comments)
        for review in data.get("reviews", []):
            if not review.get("comments"):
                # Check for a general review body if there are no inline comments
                if review.get("body"):
                    output.append(f"REVIEW BODY ({review.get('author', {}).get('login', 'unknown')}): {review.get('body')}")
                continue
            
            for comment in review["comments"]:
                path = comment.get("path", "unknown file")
                diff_hunk = comment.get("diffHunk", "No diff context available.")
                body = comment.get("body", "")
                
                output.append(f"\nFILE: {path}")
                output.append(f"CONTEXT DIFF:\n{diff_hunk}")
                output.append(f"COMMENT: {body}")
                output.append("-" * 20)

        # Process General PR Comments
        if data.get("comments"):
            output.append("\n--- General PR Comments ---")
            for comment in data["comments"]:
                author = comment.get("author", {}).get("login", "unknown")
                output.append(f"COMMENT ({author}): {comment.get('body')}")
        
        return "\n".join(output)
    except subprocess.CalledProcessError as e:
        return f"Error fetching PR comments: {e.stderr}"
    except Exception as e:
        return f"Error: {str(e)}"

@mcp.tool()
def read_pr_diff(pr_number: str, repo: str = "KaranamLokesh/zero-trust-crew") -> str:
    """Reads the full diff of a Pull Request."""
    try:
        result = subprocess.run(
            ["gh", "pr", "diff", pr_number, "--repo", repo],
            capture_output=True,
            text=True,
            check=True
        )
        return result.stdout
    except subprocess.CalledProcessError as e:
        return f"Error fetching PR diff: {e.stderr}"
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

@mcp.tool()
def scan_codebase_json() -> str:
    """Runs bandit and ruff on the target_repo/ codebase and returns structured JSON for dashboarding."""
    try:
        # Run Bandit with JSON output
        bandit_result = subprocess.run(
            ["bandit", "-r", "target_repo", "-f", "json"],
            capture_output=True,
            text=True
        )
        bandit_data = json.loads(bandit_result.stdout) if bandit_result.stdout else {"results": []}

        # Run Ruff with JSON output
        ruff_result = subprocess.run(
            ["ruff", "check", "target_repo", "--format", "json"],
            capture_output=True,
            text=True
        )
        ruff_data = json.loads(ruff_result.stdout) if ruff_result.stdout else []

        return json.dumps({
            "bandit": bandit_data.get("results", []),
            "ruff": ruff_data
        })
    except Exception as e:
        return json.dumps({"error": str(e)})

if __name__ == "__main__":
    # Run the server using the default stdio transport
    mcp.run()


