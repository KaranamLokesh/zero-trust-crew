from mcp.server.fastmcp import FastMCP

# Initialize the MCP server named 'ReadOnlyFS'
mcp = FastMCP("ReadOnlyFS")

@mcp.tool()
def read_issue() -> str:
    """Reads the file at target_repo/issue.txt"""
    try:
        with open("target_repo/issue.txt", "r") as f:
            return f.read()
    except FileNotFoundError:
        return "Error: target_repo/issue.txt not found."
    except Exception as e:
        return f"Error reading issue: {str(e)}"

@mcp.tool()
def read_codebase() -> str:
    """Reads the file at target_repo/calculator.py"""
    try:
        with open("target_repo/calculator.py", "r") as f:
            return f.read()
    except FileNotFoundError:
        return "Error: target_repo/calculator.py not found."
    except Exception as e:
        return f"Error reading codebase: {str(e)}"

if __name__ == "__main__":
    # Run the server using the default stdio transport
    mcp.run()

