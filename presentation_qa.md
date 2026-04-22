# Presentation Q&A: Scaling Developer Velocity

## Question 1: How much "Code" do I actually have to write to add a new agent or a new tool?

**Answer:**
Very little! That’s the core usability win.
- **To add an Agent:** You just define a new `Agent` object in Python and give it a `backstory` and a `goal`. The LLM does the heavy lifting of interpreting that persona.
- **To add a Tool:** Using **FastMCP**, you can turn a regular Python function into an AI-ready tool with a single decorator (`@mcp.tool()`). You don't have to worry about JSON-RPC schemas or complex API glue code.

---

## Question 2: Why not just use GitHub Copilot? How is this "more usable"?

**Answer:**
Copilot is an excellent *assistant*, but it's still "me-driven." You have to trigger it, guide it, and review it line-by-line. 
Our CrewAI + MCP setup is **"goal-driven."** 
Instead of asking for a snippet, you give a goal: *"Fix issue #101."* The agents autonomously read the code, analyze dependencies, run security scanners, and create a PR. The usability shift is moving from **"AI as a tool"** to **"AI as a teammate"** that handles the end-to-end workflow.

---

## Question 3: How does the AI "hear" my feedback in GitHub comments?

**Answer:**
This is part of the **PR Revision Crew**. 
We have an MCP tool called `read_pr_comments`. When you run the Revision Crew, the first task for the **Analyst Agent** is to fetch those comments. 
Because the agent has the "backstory" of a code reviewer, it understands your feedback (e.g., "Use a list comprehension here") and maps it directly to the code it sees in the diff. It then instructs the **Engineer Agent** to make the specific changes and push a new commit. You stay in GitHub; the AI stays in GitHub.

---

## Question 4: Is MCP just another way to write plugins? 

**Answer:**
Think of MCP as the **USB-C of the AI world**. 
Before MCP, if you wrote a tool for CrewAI, you couldn't easily use it in Claude Desktop or LangChain. 
MCP is a **universal standard**. If you build an MCP server to talk to your company's private database, *any* MCP-compatible agent can use it immediately. This makes the ecosystem incredibly "pluggable" and reduces the "siloing" of AI tools.

---

## Question 5: What happens if the AI makes a mistake? How do I "debug" its thoughts?

**Answer:**
Usability isn't just about speed; it's about **transparency**. 
We use an **SQLite Remediation Registry** to save the "Thought Stream" of every agent. In our Streamlit Hub, you can look up any historical run and see the exact internal debate the agents had before they committed code. 
If an agent hallucinated, you can see exactly where its logic went off the rails, tweak its `backstory`, and run it again. It makes "debugging AI" feel more like "coaching a junior dev."
