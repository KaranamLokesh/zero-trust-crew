# I will begin by researching the project structure and the specific MCP server implementations to ensure the `crewai` script correctly integrates with the local tools and follows the requested sequential task flow.
# I'll now examine the contents of the `read_only_fs` and `rust_validator` server files to identify their tool definitions and ensuring the `crewai` agents are correctly configured.
# I'll use `cli_help` to check the `crewai` documentation for instructions on integrating MCP servers using `MCPServerStdio` and ensuring the script is correctly implemented.
# I'll now check the `crew/main.py` file to see if there's any existing usage of `crewai` and MCP servers, which will help me understand how to properly implement the `MCPServerStdio` connection in the new script.
# I'll re-examine the `crew/main.py` file to confirm its actual contents and see if it contains any useful `crewai` or MCP server usage information.
# I'll search for `MCPServerStdio` in the codebase to see if it's already being used, which will give me a better understanding of how to implement it correctly in the new script.
# I'll now examine the `MCPServerStdio` definition in `venv/lib/python3.13/site-packages/crewai/mcp/config.py` to understand its structure and ensure I'm using it correctly in the final script.
# I'll now check `venv/lib/python3.13/site-packages/crewai/agents/agent_builder/base_agent.py` to understand how to correctly pass the `MCPServerConfig` to the `Agent`.
# I'll search for `mcp` in this file to find where the `MCPServerConfig` is used and how to correctly pass it to the `Agent`.
# I'll now check the `.env` file to see which API keys are available, which will help me decide which LLM to use for the `crewai` agents.
# I'll now check the `Agent` class in `crewai/agent/core.py` to confirm that the `mcps` attribute is available in version 1.14.1, ensuring the script will work correctly.
# I'll check the `crewai` version in `venv/lib/python3.13/site-packages/crewai/__init__.py` to ensure I'm using the correct version-specific features in the script.
# I'll now verify the contents of `venv/lib/python3.13/site-packages/crewai/mcp/__init__.py` to confirm that `MCPServerStdio` is indeed exported and available for use in the script.
# ```python
import os
from crewai import Agent, Task, Crew
from crewai.mcp import MCPServerStdio
from dotenv import load_dotenv

# Load environment variables (e.g., OPENAI_API_KEY fro
# m .env)
load_dotenv()

# 1. Configuration for MCP Servers using MCPServerStdio
# Investigator's server: Provides read-only access to the issue and codebase
read_only_fs_server = MCPServerStdio(
    command="python",
    args=["mcp_servers/read_only_fs/server.py"]
)

# Sentinel's server: Provides security validation and git commit tools
rust_validator_server = MCPServerStdio(
    command="python",
    args=["mcp_servers/rust_validator/server.py"]
)

# 2. Define Agents
investigator = Agent(
    role='Bug Investigator',
    goal='Identify bugs in the codebase and understand the reported issue.',
    backstory='You are an expert at finding bugs and understanding project structures using specialized file system tools.',
    mcps=[read_only_fs_server],
    verbose=True
)

air_gapped_engineer = Agent(
    role='Senior Python Developer',
    goal='Write safe python refactors based strictly on context provided by the investigator.',
    backstory='You are a senior developer who works in an air-gapped environment. You do not have external tools and rely solely on the information provided to you to write clean, corrected Python code.',
    verbose=True
)

sentinel = Agent(
    role='Security Reviewer',
    goal='Review the proposed code changes, validate them for security risks, and commit the fix.',
    backstory='You are a security expert who uses automated validation tools to ensure code safety before committing changes to the repository.',
    mcps=[rust_validator_server],
    verbose=True
)

# 3. Define Sequential Tasks
task1 = Task(
    description='Read the issue description from target_repo/issue.txt and the current codebase from target_repo/calculator.py using your tools.',
    expected_output='A summary of the issue and the content of the current codebase.',
    agent=investigator
)

task2 = Task(
    description='Based on the investigator\'s findings, provide the corrected Python code for calculator.py. Output ONLY the code itself, without any explanations or markdown formatting.',
    expected_output='The corrected Python code for calculator.py.',
    agent=air_gapped_engineer,
    context=[task1]
)

task3 = Task(
    description='Take the corrected Python code provided by the AirGappedEngineer and pass it to your "stage_and_validate_commit" tool as the "code_content" argument to analyze the Git diff and commit the fix.',
    expected_output='Confirmation of the security validation and commit status.',
    agent=sentinel,
    context=[task2]
)

# 4. Instantiate the Crew
crew = Crew(
    agents=[investigator, air_gapped_engineer, sentinel],
    tasks=[task1, task2, task3],
    verbose=True
)

# 5. Execute kickoff()
if __name__ == "__main__":
    result = crew.kickoff()
    print("\n\n########################")
    print("## Crew Execution Result")
    print("########################\n")
    print(result)
