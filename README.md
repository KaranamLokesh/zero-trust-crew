# Zero Trust Crew

A secure, multi-agent AI system built with [CrewAI](https://crewai.com) and [Model Context Protocol (MCP)](https://modelcontextprotocol.io) designed to investigate and fix bugs in a target repository using a "Zero Trust" architecture.

## Overview

The Zero Trust Crew demonstrates a security-first approach to autonomous coding. By isolating tools into specialized MCP servers and restricting agent capabilities, the system ensures that code modifications are validated and committed only after passing security checks.

## Architecture

The crew consists of three specialized agents, each with restricted access:

1.  **Bug Investigator**:
    *   **Goal**: Identify bugs and understand the reported issue.
    *   **Tools**: Connected to a **Read-Only File System MCP Server**. It can read the issue description and codebase but cannot modify any files.
2.  **Senior Python Developer (Air-Gapped)**:
    *   **Goal**: Write safe Python refactors based strictly on the investigator's findings.
    *   **Access**: Operates in an "air-gapped" manner with no direct tool access. It relies entirely on the context provided by the Investigator.
3.  **Security Reviewer (Sentinel)**:
    *   **Goal**: Review proposed changes, validate them for security risks, and commit the fix.
    *   **Tools**: Connected to a **Rust Validator MCP Server**. It can analyze git diffs, run security validations, and perform git commits.

## Project Structure

```text
.
├── crew/
│   └── main.py              # CrewAI orchestration and agent definitions
├── mcp_servers/
│   ├── read_only_fs/        # MCP server for secure, read-only file access
│   └── rust_validator/      # MCP server for security validation and git tools
├── target_repo/             # The codebase being analyzed and fixed
├── .env                     # Environment variables (API keys)
└── requirements.txt         # Project dependencies
```

## Getting Started

### Prerequisites

*   Python 3.10+
*   OpenAI API Key (or other LLM provider supported by CrewAI)

### Installation

1.  Clone the repository.
2.  Create and activate a virtual environment:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Set up your environment variables:
    Create a `.env` file in the root directory and add your API key:
    ```text
    OPENAI_API_KEY=your_api_key_here
    ```

### Running the Crew

Execute the main script to start the bug-fixing process:

```bash
python crew/main.py
```

The crew will:
1.  Analyze `target_repo/issue.txt` and `target_repo/calculator.py`.
2.  Propose a fix for the identified issue.
3.  Validate the fix using the `rust_validator` server.
4.  Commit the changes to the `target_repo` if they pass validation.
