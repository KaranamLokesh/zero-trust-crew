---
marp: true
theme: default
paginate: true
backgroundColor: #f9f9f9
style: |
  section { font-family: 'Segoe UI', sans-serif; }
  h1 { color: #2c3e50; }
  h2 { color: #34495e; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
  footer { font-size: 12px; }
  .tech-flex { background-color: #3498db; color: white; padding: 5px 10px; border-radius: 5px; font-weight: bold; }
  .note { font-size: 0.8em; color: #7f8c8d; font-style: italic; }
---

# From Chatbots to Colleagues
## Building Autonomous Agent Crews with CrewAI and MCP

**Moving Beyond Prompt-Response to Agentic AI workflows**

<!--
Speaker Notes:
(0:00 - 1:30)
Welcome everyone! Today, we're talking about a fundamental shift in how we interact with Artificial Intelligence. 
We're moving away from simply asking a chatbot a question and waiting for an answer. Instead, we are entering the era of Agentic AI, where AI systems act as autonomous colleagues.
In this session, we'll dive into the architecture of multi-agent systems using CrewAI, and demystify the Model Context Protocol (MCP) to show you how to build AI teams that don't just talk, but actually get work done.
Our objective today: ensuring you can easily integrate these agents and MCPs into your everyday dev workflows.
-->

---

# The Evolution of AI Assistants
## From Oracles to Agents

- **Phase 1: Chatbots (The Oracle)**
  - We ask, it generates text. Prompt -> Response.
- **Phase 2: Copilots (The Assistant)**
  - Context-aware autocomplete. It sits beside us while *we* work.
- **Phase 3: Agents (The Colleague)**
  - Goal-oriented, autonomous systems. It plans, uses tools, and executes multi-step workflows.

<!--
Speaker Notes:
(1:30 - 3:00)
To understand where we are going, let's look at where we've been. 
Phase 1 was the Oracle phase. Think ChatGPT. You type a prompt, you get text back. It's conversational, but limited.
Phase 2 is the Copilot phase. The AI is integrated into your IDE or workspace, assisting you while YOU do the driving. It's helpful, but still requires constant hand-holding.
We are now entering Phase 3: Agents. These aren't just autocomplete tools; they are goal-oriented systems that can plan tasks, interact with external tools, and execute workflows autonomously. They are moving from assistants to colleagues who can take the lead on specific tasks.
-->

---

# What is Agentic AI?
## Action Over Generation

- **Beyond Text:** Agentic AI focuses on **taking action** in real-world environments.
- **Reasoning Loop:** Observe -> Think -> Act.
- **Tool Use:** An agent's power is defined by the tools it can access (APIs, CLIs, Databases).
- **The Goal:** Automating complex, end-to-end workflows (e.g., "Find a bug, fix it, and create a Pull Request").

<!--
Speaker Notes:
(3:00 - 4:30)
So what exactly is Agentic AI? 
At its core, it's about Action over Generation. It's not just about writing a good email or a script snippet. 
Agents operate on a reasoning loop. They observe their environment, think about the next step, and then take an action using a tool.
If you want an agent to fix a bug, it needs tools to read code, run tests, and interact with Git. This ability to execute end-to-end workflows—not just generate the code, but apply it—is what makes Agentic AI so powerful.
-->

---

# The Orchestration Challenge
## Why One AI Isn't Enough

- **The "God Agent" Problem:** A single LLM prompted to do *everything* becomes confused, loses context, and hallucinations spike.
- **Context Windows:** Piling every tool and instruction into one massive prompt degrades reasoning quality.
- **The Solution:** Specialized, multi-agent systems. Division of labor.

<!--
Speaker Notes:
(4:30 - 6:00)
When developers first start building agents, they usually try to build one massive "God Agent" that can do everything—write code, review PRs, manage Jira, deploy to AWS.
But this leads to the orchestration challenge. When you stuff too many tools and instructions into a single context window, the LLM's performance degrades. It loses focus, gets overwhelmed by options, and makes mistakes.
The solution to this is the same as in human organizations: division of labor. We need specialized, multi-agent systems where each agent is an expert in a narrow domain.
-->

---

# Enter CrewAI
## Orchestrating Autonomous "Crews"

- **CrewAI:** A framework for building collaborative AI agents.
- **Core Concept:** Treat agents like employees in a company.
- **Key Components:**
  - **Agents:** Specific roles with backstories and goals.
  - **Tasks:** Defined objectives with expected outputs.
  - **Crews:** Groups of agents working together (Sequential, Hierarchical).

<!--
Speaker Notes:
(6:00 - 7:00)
This brings us to CrewAI. CrewAI is a framework designed specifically to orchestrate multi-agent systems.
The mental model here is simple: treat your AI agents like employees in a company.
Instead of one massive script, you define individual Agents with specific roles, goals, and backstories. You give them Tasks. And you organize them into Crews that collaborate to achieve a final outcome.
-->

---

# The Collaborative Loop
## Critique, Refinement, and "The Peer Review"

- **Self-Correction:** Agents don't just act; they evaluate.
- **The Critic Pattern:** 
  - **Agent A (The Doer):** Executes the task.
  - **Agent B (The Reviewer):** Critiques the output against a rubric.
- **Result:** Higher quality code and significantly reduced hallucinations.
- **System Thinking:** It's not about one smart prompt; it's about a smart *process*.

<!--
Speaker Notes:
(7:00 - 8:30)
One of the most powerful aspects of "Agents as Systems" is the collaborative loop. 
In a single-prompt chatbot, if the AI makes a mistake, it's stuck with it. 
In a Crew, we implement patterns like "Critique and Refinement." You have one agent who is the "Doer" and another who is the "Reviewer." 
The Reviewer's sole job is to find flaws, check against PEP-8, or look for security vulnerabilities. If it finds an issue, it sends the task back to the Doer with feedback.
This iterative refinement is how we move from "AI-generated noise" to "production-ready code." It turns AI from a chatbot into a robust system.
-->

---

# Anatomy of a CrewAI Agent
## Giving AI a Persona

```python
refactor_engineer = Agent(
    role='Senior Python Architect',
    goal='Refactor legacy code for performance and readability.',
    backstory='You are a veteran engineer who loves clean code and PEP-8.',
    tools=[file_reader_tool],
    verbose=True
)
```

- **Role & Backstory:** Anchors the LLM's persona, improving the quality and style of its output.
- **Goal:** Keeps the agent focused on its specific task.

<!--
Speaker Notes:
(8:30 - 9:30)
Let's look at the anatomy of an agent.
In CrewAI, you define an agent by giving it a role, a goal, and a backstory. 
Why does this matter? Because LLMs are role-playing engines. By anchoring the agent as a "Senior Python Architect who loves clean code," you actually improve the quality and stylistic consistency of its output.
The goal keeps it focused, preventing it from getting distracted by unrelated parts of a codebase.
-->

---

# Complex Workflows
## Code Refactoring & Git Automation

- **The Target Workflow:** We want a system that can autonomously refactor a legacy module and submit a Pull Request.
- **The Steps required:**
  1. Read and analyze the target code.
  2. Plan the refactor.
  3. Rewrite the code.
  4. Create a Git branch, commit, and push a PR.
- **How do we connect our AI to the file system and GitHub?**

<!--
Speaker Notes:
(9:30 - 10:30)
Let's ground this in a real-world complex workflow: Code Refactoring and Git Automation.
Imagine we want our Crew to autonomously refactor a legacy module and submit a PR for us to review.
This requires several discrete steps: analyzing code, planning, rewriting, and finally, executing Git commands.
But LLMs are just text engines living in the cloud. How do we actually connect our Crew to our local file system, or to our enterprise GitHub instance?
-->

---

# The Tooling Problem
## The "N x M" Integration Nightmare

- Historically, every agent framework had to write custom API integrations for every tool.
- LangChain tools, LlamaIndex tools, CrewAI tools...
- Connecting to GitHub, Slack, Notion, and local files meant writing brittle, custom Python scripts.
- **We need a universal standard for AI tools.**

<!--
Speaker Notes:
(10:30 - 11:30)
This brings us to the Tooling Problem. 
Historically, if you wanted an AI to talk to GitHub, you had to write a custom Python script wrapping the GitHub API. 
Every framework—LangChain, CrewAI, AutoGen—had its own incompatible tool formats. If you have N frameworks and M data sources, you have an N times M integration nightmare.
It's brittle and hard to maintain. To scale Agentic AI, we desperately need a universal standard for how AI talks to tools.
-->

---

# Tools: Giving AI "Hands"
## From Libraries to Capabilities

- **What is a Tool?** A bridge between the LLM's reasoning and your local environment.
- **Wrapping GitPython:** 
  - Instead of teaching an AI the Git CLI, we give it a `commit_tool()`.
- **The "Power User" Secret:** If you can write a Python function, you can give an agent a new capability.
- **The Code is the Interface:** Type hints and docstrings are how the agent "understands" what the tool does.

<!--
Speaker Notes:
(11:30 - 13:00)
We often say tools are the "hands" of AI. But what does that actually look like for a developer?
It means taking existing, powerful libraries like GitPython or Boto3 and wrapping them in a simple interface that an agent can understand. 
The magic here is that the LLM uses your code's docstrings and type hints to figure out when and how to call the tool. 
If you can write a Python function with clear arguments, you can give your AI the ability to interact with any infrastructure you own. It's that easy.
-->

---

# Demystifying MCP
## The Model Context Protocol

- **What is it?** An open standard introduced by Anthropic.
- **The Concept:** Think of it as "USB-C for AI Agents."
- **How it works:** 
  - An **MCP Client** (like our CrewAI agent).
  - An **MCP Server** (a lightweight app that exposes tools and resources).
  - They communicate via a standardized protocol (JSON-RPC).

<!--
Speaker Notes:
(13:00 - 14:00)
Enter the Model Context Protocol, or MCP.
MCP is an open standard, recently championed by Anthropic, that solves the integration nightmare.
The best way to think about MCP is that it's like USB-C for AI Agents.
You have an MCP Client—in our case, our CrewAI framework. And you have an MCP Server—a small application that sits close to your data and exposes specific tools. They communicate over a standardized JSON-RPC protocol.
-->

---

# Why MCP is the Key to Scaling
## Standardized Tool Communication

- **Write Once, Run Anywhere:** An MCP server built for GitHub can be used by Claude Desktop, a CrewAI script, or any future AI framework.
- **Security & Boundaries:** The MCP server securely manages API keys locally. The LLM only receives the tool interface.
- **Discoverability:** Agents can dynamically ask the server, "What tools do you have available?"

<!--
Speaker Notes:
(14:00 - 15:00)
Why is MCP the key to scaling the next generation of AI agents? 
Because of standardization. If I write an MCP server that interfaces with GitHub, I can use it in CrewAI today, Claude Desktop tomorrow, and a completely different framework next year. "Write once, run anywhere."
It's also vastly better for security. The MCP server holds your API keys and lives on your infrastructure. The LLM in the cloud just gets a description of the tools.
-->

---

# From Brittle Glue Code to Plug-and-Play
## The Interoperability Revolution

- **Before MCP:** 
  - "I need to write a custom wrapper for GitHub for LangChain."
  - "Now I need a different one for CrewAI."
- **With MCP:** 
  - Run one **GitHub MCP Server**. 
  - Every agent, every framework, and even your IDE (like Claude Desktop) can use it instantly.
- **Ecosystem over Silos:** Focus on building value, not writing integrations.

<!--
Speaker Notes:
(15:00 - 16:30)
Let's talk about the "Glue Code" nightmare. Before MCP, every time you wanted to use a tool in a new framework, you had to rewrite the integration. It was brittle, manual, and exhausting.
MCP turns this into a plug-and-play ecosystem. 
Once you have an MCP server for your database or your company's internal API, it becomes a universal resource. 
Your CrewAI agents can use it, your junior developers can use it through their AI-enabled IDEs, and your CI/CD pipeline can use it. We are moving from silos to a shared language for tools.
-->

---

# Architecture of an MCP-Equipped Crew
## Putting it Together

1. **CrewAI Framework (The Brains):** Orchestrates the agents and manages the reasoning loop.
2. **MCP Clients:** Embedded in the agents, translating intent into standard requests.
3. **MCP Servers (The Hands):**
   - *FileSystem MCP:* Reads/Writes local `.py` files.
   - *GitHub MCP:* Manages Git branches and Pull Requests.

<!--
Speaker Notes:
(16:30 - 17:30)
So, let's look at the architecture of our MCP-Equipped Crew.
At the top, we have the CrewAI framework acting as the brains. It manages the agents and the reasoning loop.
Embedded inside our agents are MCP Clients. 
These clients connect to specialized MCP Servers, which are the "hands" of our system. We might have a FileSystem MCP server for reading and writing code, and a GitHub MCP server for managing source control.
-->

---

# Building the Workflow: Step 1
## The Code Analyst

- **Agent:** The Analyst
- **Goal:** Understand the current state of the target code.
- **Tooling:** Connected to the **FileSystem MCP Server**.
- **Action:** Autonomously calls `read_file` to fetch the source code and identifies areas for refactoring.

<!--
Speaker Notes:
(17:30 - 18:15)
Let's build our refactoring workflow step by step. 
Step 1: The Code Analyst agent.
Its goal is to understand the current state of our legacy code. 
Because it's connected to the FileSystem MCP server, it can autonomously call a `read_file` tool. It fetches the code, analyzes it, and writes a brief report on what needs to be improved.
-->

---

# Building the Workflow: Step 2
## The Refactor Engineer

- **Agent:** The Engineer
- **Goal:** Write the optimized version of the code.
- **Tooling:** Connected to the **FileSystem MCP Server**.
- **Action:** Takes the Analyst's report, generates the new code, and uses the `write_file` tool to overwrite the legacy file.

<!--
Speaker Notes:
(18:15 - 19:00)
Step 2: The task is passed to The Refactor Engineer. 
This agent's goal is to actually rewrite the code. 
It takes the context provided by the Analyst, generates a clean, optimized version of the Python script. 
It then uses the same FileSystem MCP server, but this time it calls the `write_file` tool to save the new code to disk. 
-->

---

# Building the Workflow: Step 3
## The Git Automator

- **Agent:** The DevOps Specialist
- **Goal:** Safely submit the changes for human review.
- **Tooling:** Connected to the **GitHub MCP Server**.
- **Action:** 
  1. `create_branch("refactor-calculator")`
  2. `commit_changes("Optimize calculator logic")`
  3. `create_pull_request("Automated Refactor")`

<!--
Speaker Notes:
(19:00 - 19:45)
Step 3: The task moves to the Git Automator agent. 
Its goal is to take those local file changes and safely submit them for human review. 
This agent is connected to a different server: the GitHub MCP Server.
Autonomously, it decides to call tools to create a new branch, commit the modified files, and push a Pull Request to our repository. 
-->

---

# Standardized Tool Communication in Action
## Under the Hood

When the DevOps agent creates a PR, it isn't writing API requests. It's asking the MCP server:

```json
{
  "method": "tools/call",
  "params": {
    "name": "create_pull_request",
    "arguments": {
      "title": "Refactor calculator.py",
      "branch": "feature/refactor"
    }
  }
}
```

<!--
Speaker Notes:
(19:45 - 20:30)
Let's look under the hood.
When our agent decides to create a PR, it doesn't need to know the GitHub REST API schema. It simply outputs a standard JSON-RPC request defined by MCP.
It says, "Call the tool named create_pull_request with these arguments."
The MCP server receives this, translates it into the complex GitHub API calls, and returns the result. This abstraction makes agents incredibly resilient.
-->

---

# Lessons Learned in Building Agentic Teams
## Tips for Success

- **Keep Agents Focused:** Do not give an agent more tools than it strictly needs.
- **Clear Task Descriptions:** Treat task descriptions like Jira tickets for AI.
- **Human-in-the-Loop:** For critical actions (like merging PRs), always end at a human approval gate.

<!--
Speaker Notes:
(20:30 - 21:15)
As you start building your own Agentic teams, here are a few lessons we've learned.
First, keep your agents focused. Narrow scopes reduce hallucination.
Second, treat your task descriptions like Jira tickets. Be incredibly explicit about what you want the agent to output.
And third, always design with a Human-in-the-Loop. Agents are colleagues, but they are junior colleagues. Have them create PRs, not push directly to main.
-->

---

# Security & Trust: The "Zero Trust" Agent
## Operating Safely in Your Codebase

- **The Challenge:** Giving an AI "Write" access to your repo is scary.
- **Zero Trust Principles:**
  - **Local Execution:** MCP servers run on *your* machine, not in the LLM's cloud.
  - **Credential Isolation:** The LLM never sees your tokens or passwords.
  - **Scoped Tools:** Give the agent `read_file`, but not `delete_repo`.
- **Auditability:** Every tool call is logged by the MCP host.

<!--
Speaker Notes:
(21:15 - 22:15)
A major hurdle for adoption is security. You don't want to just hand your GitHub credentials to a cloud-based LLM. 
This is why we advocate for a "Zero Trust" approach. 
Because MCP servers run locally, your sensitive credentials never leave your infrastructure. The LLM only gets a description of the tool. 
Furthermore, you can scope these tools. You can give an agent the power to create a branch, but not the power to delete a repository. You have total control.
-->

---

# Getting Started with CrewAI and MCP
## Your Next Steps

1. **Explore CrewAI:** `pip install crewai` and build your first 2-agent system.
2. **Find MCP Servers:** Check out the open-source community for existing servers.
3. **Equip Your Crew:** Connect the MCP servers to your agents.
4. **Iterate:** Start with read-only workflows before adding write automation.

<!--
Speaker Notes:
(22:15 - 23:00)
If you want to get started with this today, start by pip installing CrewAI and just trying to get two agents to talk to each other to solve a logic puzzle.
Then, look up open-source MCP servers. Connect them, and start small—build a workflow that just reads data and generates a report before you start letting agents write code.
-->

---

# Your First 24 Hours with Agents
## A Roadmap to Adoption

- **Hour 1:** Install CrewAI & MCP. Run a simple "Hello World" agent.
- **Hour 4:** Connect a pre-built MCP server (e.g., FileSystem).
- **Hour 8:** Build a "Reviewer/Writer" loop for a task like writing tests.
- **Hour 24:** Integrate the agent into your real workflow.
- **Goal:** Start small, prove value, then automate the boring stuff.

<!--
Speaker Notes:
(23:00 - 24:00)
So, how do you actually start? Follow this 24-hour roadmap.
Don't try to automate your entire job on day one. 
Start by just getting an agent to read a file and summarize it. 
By hour 8, try to get two agents to argue about a code change. 
By the end of the day, you'll have a system that actually saves you time on a real-world task. The goal is to automate the boring parts so you can focus on the architecture.
-->

---

# Key Takeaways
## What to Remember

1. **Agents are Systems, Not Chatbots:** Move beyond single-prompt interactions. Architect "crews" that collaborate, critique, and refine.
2. **Tools are the "Hands" of AI:** An agent's power is defined by its toolset. Wrapping libraries into tools enables AI to interact directly with your codebase.
3. **MCP is the Future of Interoperability:** Standardizing tool discovery moves us away from brittle "glue code" to a plug-and-play ecosystem.

<!--
Speaker Notes:
(24:00 - 24:30)
If you take away anything from this session, let it be these three points:
First, Agents are systems. Stop trying to prompt-engineer a single LLM to do everything. Build collaborative crews.
Second, Tools are the hands of AI. Your agent is only as good as the tools you give it. 
And finally, MCP is the future. It is the standardized protocol that allows us to move towards a true plug-and-play ecosystem.
-->

---

# Conclusion
## The Era of AI Colleagues

- Moving from single-turn conversations to autonomous workflows.
- **CrewAI** provides the organizational structure (Roles, Teams, Tasks).
- **MCP** provides the physical capabilities (Standardized Tools).
- Together, they allow us to build systems that **don't just talk, but act.**

<!--
Speaker Notes:
(24:30 - 25:00)
To conclude, we are officially in the era of AI Colleagues. 
By combining CrewAI's organizational structure with the standardized tool access provided by MCP, we can finally scale these systems.
We have the architecture to build AI that doesn't just generate text, but actively participates in our engineering workflows and gets real work done. 
Thank you!
-->

---

# Thank You & Q&A

**Project Repository:** [Link to your GitHub repo]

**Documentation:** crewai.com | modelcontextprotocol.io

**Contact:** [Your Name / Twitter / LinkedIn]

*Let's build autonomous teams together.*
