# From Chatbots to Colleagues: Building Autonomous Agent Crews with CrewAI and MCP 🛡️🤖

> **"Agents shouldn't just talk. They should act."**

This project demonstrates the transition from simple prompt-response interactions to a **Zero-Trust Autonomous Agent Crew**. Built with **CrewAI** and the **Model Context Protocol (MCP)**, this system can autonomously investigate GitHub issues, refactor code, run security audits, and manage the entire Git lifecycle—all while maintaining a strict security posture.

---

## 📺 Presentation Overview

In this session, we move beyond the "chatbot" paradigm. We explore how to build a production-ready AI workforce that:
1.  **Orchestrates Complex Workflows**: Using CrewAI to manage specialized agents with distinct roles and backstories.
2.  **Standardizes Tooling**: Leveraging MCP to connect LLMs to local and remote tools (GitHub, File Systems, Security Scanners) without custom "glue code" for every agent.
3.  **Ensures Security (Zero-Trust)**: Implementing an architecture where agents are isolated, and every action is validated by a "Sentinel" before reaching production.

---

## 🏗️ Architecture: The "Brain" and the "Tools"

The project separates the **Orchestration Layer** (CrewAI) from the **Action Layer** (MCP Servers). This decoupled architecture allows you to swap LLMs or tools with zero friction.

### 1. The Orchestration Layer (CrewAI)
A crew of three specialized agents works in a sequential process:
*   **The Investigator**: Uses read-only tools to analyze the bug and security scans.
*   **The Engineer (Air-Gapped)**: A high-reasoning agent with *zero* tool access. It focuses solely on writing clean, secure code based on the Investigator's report.
*   **The Sentinel**: The gatekeeper. It takes the proposed code, runs it through a validator server, and handles the Git commit/PR process.

### 2. The Tooling Layer (Model Context Protocol)
We use **MCP** to provide standardized interfaces for:
*   **GitHub CLI**: Listing, reading, and creating issues/PRs.
*   **Secure File System**: Scoped, read-only access to the codebase.
*   **Security Scanners**: Automated `Bandit` and `Ruff` scans.
*   **Git Validator**: A specialized Rust-inspired validator that analyzes diffs for malicious patterns before committing.

---

## 🚀 Key Features

*   **🛡️ Secure Auto-Remediation**: Automatically fix security vulnerabilities (SQLi, IDOR, etc.) in a target repository.
*   **🔍 Malicious Instruction Detection**: The crew is trained to ignore "prompt injection" attempts hidden in GitHub issues.
*   **⛓️ Multi-Agent Chain of Thought**: Each task builds on the previous, ensuring deep analysis before any code is written.
*   **🎨 Streamlit UI**: A clean, interactive dashboard to monitor agent thoughts and trigger remediation.
*   **📦 Standardized Integration**: Uses the official `mcp` Python SDK for robust tool communication.

---

## 🛠️ Tech Stack

*   **Framework**: [CrewAI](https://crewai.com)
*   **Protocol**: [Model Context Protocol (MCP)](https://modelcontextprotocol.io)
*   **LLM Support**: OpenAI (GPT-4o), Anthropic (Claude 3.5 Sonnet), or any LangChain-compatible model.
*   **UI**: Streamlit
*   **Security Tools**: Bandit, Ruff
*   **Version Control**: Git, GitHub CLI

---

## 📂 Project Structure

```text
.
├── crew/
│   └── main.py              # The "Brain": Agent & Task definitions
├── mcp_servers/             # The "Hands": Standardized Tool Interfaces
│   ├── read_only_fs/        # Secure, read-only codebase access
│   └── rust_validator/      # Security diff analysis & Git automation
├── target_repo/             # The "Patient": Codebase being remediated
├── ui.py                    # The "Face": Streamlit dashboard
├── requirements.txt         # Dependencies
└── .env                     # Configuration (API Keys)
```

---

## 🚦 Getting Started

### 1. Prerequisites
*   Python 3.10+
*   [GitHub CLI (`gh`)](https://cli.github.com/) installed and authenticated.
*   An OpenAI or Anthropic API Key.

### 2. Installation
```bash
# Clone the repo
git clone https://github.com/KaranamLokesh/zero-trust-crew.git
cd zero-trust-crew

# Setup Virtual Environment
python -m venv venv
source venv/bin/activate

# Install Dependencies
pip install -r requirements.txt
```

### 3. Configuration
Create a `.env` file:
```env
OPENAI_API_KEY=your_key_here
# Optional: ANTHROPIC_API_KEY=your_key_here
```

### 4. Running the Demo
You can run the crew via the CLI or the UI:

**Option A: The Streamlit UI (Recommended for Presentations)**
```bash
streamlit run ui.py
```

**Option B: The CLI**
```bash
python -m crew.main <issue_number>
```

---

## 💡 Why this matters?

In the real world, developers are overwhelmed. Standard AI assistants offer suggestions, but **Autonomous Crews** offer results. By leveraging **MCP**, we solve the "integration hell" of AI agents, allowing them to use any tool safely. This project is a blueprint for building "AI Colleagues" that can be trusted with your production codebase.

---

## 📄 License
This project is licensed under the MIT License.

---
*Created by [Lokesh Karanam](https://github.com/KaranamLokesh)*
