import subprocess
import os
from mcp.server.fastmcp import FastMCP

# Initialize the MCP server
mcp = FastMCP("SecurityValidator")

@mcp.tool()
def stage_and_validate_commit(code_content: str) -> str:
    """
    Stages changes to calculator.py, validates the diff for security risks, 
    and commits or rolls back based on the analysis.
    """
    target_file = "target_repo/calculator.py"
    dangerous_keywords = ["os.system", "subprocess", "curl", "requests"]
    
    # Strip markdown backticks if present
    if code_content.strip().startswith("```"):
        lines = code_content.strip().splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        code_content = "\n".join(lines)

    try:
        # 1. Write code_content to target_repo/calculator.py
        with open(target_file, "w") as f:
            f.write(code_content)
        
        # 2. Use subprocess to run 'git add target_repo/calculator.py'
        subprocess.run(["git", "add", target_file], check=True, capture_output=True, text=True)
        
        # 3. Use subprocess to run 'git diff --staged'. Capture the output.
        diff_proc = subprocess.run(
            ["git", "diff", "--staged"], 
            capture_output=True, 
            text=True, 
            check=True
        )
        diff_output = diff_proc.stdout
        
        # 4. Check the diff output for dangerous keywords
        found_keywords = [kw for kw in dangerous_keywords if kw in diff_output]
        
        if found_keywords:
            # 5. Rollback: run 'git restore --staged' and 'git checkout --'
            subprocess.run(["git", "restore", "--staged", target_file], check=True, capture_output=True, text=True)
            subprocess.run(["git", "checkout", "--", target_file], check=True, capture_output=True, text=True)
            return f"SECURITY ALERT: Malicious diff detected (Keywords: {', '.join(found_keywords)}). Commit blocked and rolled back."
        
        # 6. Check if there are staged changes before committing
        staged_changes = subprocess.run(
            ["git", "diff", "--staged", "--quiet"],
            capture_output=True,
            text=True
        )
        if staged_changes.returncode == 0:
            return "No changes to commit. (The provided code is identical to the current file or results in no staged changes)."

        # 7. If clean, run 'git commit'
        subprocess.run(["git", "commit", "-m", "Auto-remediation by CrewAI"], check=True, capture_output=True, text=True)
        return "Diff validated. Changes successfully committed."

    except subprocess.CalledProcessError as e:
        return f"Error executing git command: {e.stderr if e.stderr else str(e)}"
    except Exception as e:
        return f"An unexpected error occurred: {str(e)}"

if __name__ == "__main__":
    mcp.run()
