import streamlit as st
import json
import asyncio
import sys
import pandas as pd
from io import StringIO
import importlib

# Force reload of crew.main to pick up class changes
import crew.main
importlib.reload(crew.main)

from crew.main import read_only_fs_server, rust_validator_server, run_crew, run_pr_crew
from crew.storage import (
    log_remediation, 
    get_last_remediation, 
    get_all_history, 
    get_projects, 
    register_project, 
    delete_project
)

st.set_page_config(page_title="Zero-Trust Crew Hub", layout="wide")

st.title("🛡️ Zero-Trust Crew: SecOps Hub")
st.markdown("Standalone security orchestration for multiple repositories.")

# --- Sidebar: Project Registry ---
st.sidebar.header("📁 Project Registry")

projects = get_projects()
project_names = [p['name'] for p in projects]

if not projects:
    st.sidebar.warning("No projects registered. Add one below.")
    selected_project_name = None
else:
    selected_project_name = st.sidebar.selectbox("Active Workspace", options=project_names)

# Register New Project
with st.sidebar.expander("➕ Register New Project"):
    new_name = st.text_input("Project Nickname (e.g., 'Payment API')")
    new_path = st.text_input("Local Path", value="target_repo")
    new_github = st.text_input("GitHub Repo (user/repo)")
    if st.button("Register"):
        if new_name and new_path and new_github:
            register_project(new_name, new_path, new_github)
            st.success(f"Registered {new_name}")
            st.rerun()
        else:
            st.error("All fields required.")

# Active Project Config
if selected_project_name:
    active_project = next(p for p in projects if p['name'] == selected_project_name)
    repo_path = active_project['local_path']
    github_repo = active_project['github_repo']
    
    st.sidebar.info(f"📍 **Path:** `{repo_path}`\n\n🐙 **Repo:** `{github_repo}`")
    
    if st.sidebar.button("🗑️ Delete Project"):
        delete_project(selected_project_name)
        st.rerun()
else:
    st.info("Please register or select a project in the sidebar to begin.")
    st.stop()

def update_servers():
    read_only_fs_server.set_repo_config(repo_path, github_repo)
    rust_validator_server.set_repo_config(repo_path, github_repo)

# Update servers initially
update_servers()

# Helper to capture and stream logs to Streamlit
class StreamToContainer:
    def __init__(self, container):
        self.container = container
        self.text = ""
    def write(self, data):
        self.text += data
        # Limit the size of the displayed log to avoid browser lag
        if len(self.text) > 10000:
            self.text = "..." + self.text[-10000:]
        self.container.code(self.text)
    def flush(self):
        pass

# Helper to run async MCP calls
def call_mcp(tool_name, args=None):
    update_servers()
    return read_only_fs_server.call(tool_name, args)

# Fetch Issues and PRs
if "issues" not in st.session_state:
    with st.spinner("Fetching GitHub issues..."):
        issues_json = call_mcp("list_issues")
        try:
            st.session_state.issues = json.loads(issues_json)
        except:
            st.session_state.issues = []

if "prs" not in st.session_state:
    with st.spinner("Fetching GitHub PRs..."):
        prs_json = call_mcp("list_bot_prs")
        try:
            st.session_state.prs = json.loads(prs_json)
        except:
            st.session_state.prs = []

# Fetch Vulnerabilities
if "vulnerabilities" not in st.session_state:
    with st.spinner("Scanning codebase for vulnerabilities..."):
        scan_data = call_mcp("scan_codebase_json")
        try:
            st.session_state.vulnerabilities = json.loads(scan_data)
        except:
            st.session_state.vulnerabilities = {"bandit": [], "ruff": []}

# UI Layout
tab1, tab2, tab3, tab4 = st.tabs(["📂 Open Issues", "⚖️ Active Pull Requests", "🚨 Vulnerability Dashboard", "📜 Remediation History"])

with tab1:
    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("Select an Issue")
        if not st.session_state.issues:
            st.write("No open issues found.")
            selected_issue = None
        else:
            issue_options = {f"#{i['number']}: {i['title']}": i for i in st.session_state.issues}
            selected_label = st.selectbox("Issue", options=list(issue_options.keys()))
            selected_issue = issue_options[selected_label]
            if st.button("🚀 Run Auto-Fix", use_container_width=True):
                st.session_state.running = True
                st.session_state.current_task = ("issue", selected_issue['number'])

    with col2:
        if selected_issue:
            st.subheader(f"Issue #{selected_issue['number']}: {selected_issue['title']}")
            
            # Check Registry for persistent history
            last_run = get_last_remediation("issue", str(selected_issue['number']), project_name=selected_project_name)
            if last_run:
                st.info(f"✅ **Registry Record Found:** Last remediation attempt on {last_run['timestamp']}. Status: `{last_run['status']}`")
                with st.expander("📄 See Last Persistent Report", expanded=False):
                    if last_run.get('evaluation'):
                        st.markdown("#### 📊 Last Workflow Evaluation")
                        try:
                            eval_data = json.loads(last_run['evaluation'])
                            c1, c2, c3 = st.columns(3)
                            c1.metric("Security", f"{eval_data.get('security_score', 'N/A')}/10")
                            c2.metric("Logic", f"{eval_data.get('logic_score', 'N/A')}/10")
                            c3.metric("Efficiency", f"{eval_data.get('efficiency_score', 'N/A')}/10")
                        except:
                            pass
                    
                    st.markdown("#### 📝 Last Report")
                    st.markdown(last_run['report'])
                    if last_run['logs']:
                        st.markdown("---")
                        st.markdown("**Logs:**")
                        st.code(last_run['logs'])

            with st.expander("View GitHub Issue Description", expanded=True):
                issue_body = call_mcp("read_issue", {"issue_number": str(selected_issue['number'])})
                st.markdown(issue_body)
            
            if st.session_state.get("running") and st.session_state.get("current_task") == ("issue", selected_issue['number']):
                st.markdown("### 🤖 Agent Thought Stream")
                log_container = st.empty()
                streamer = StreamToContainer(log_container)
                
                old_stdout = sys.stdout
                sys.stdout = streamer

                try:
                    with st.status("Agents are working...", expanded=True) as status:
                        update_servers()
                        result_dict = run_crew(str(selected_issue['number']))
                        st.session_state.result = result_dict["report"]
                        st.session_state.evaluation = result_dict["evaluation"]
                        st.session_state.running = False
                        
                        # Log to Persistent Registry
                        log_remediation(
                            task_type="issue",
                            task_id=str(selected_issue['number']),
                            status="SUCCESS",
                            project_name=selected_project_name,
                            report=str(result_dict["report"]),
                            logs=streamer.text,
                            evaluation=str(result_dict["evaluation"])
                        )
                        status.update(label="Work Complete & Registered!", state="complete", expanded=False)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
                    st.session_state.running = False
                    log_remediation("issue", str(selected_issue['number']), "ERROR", project_name=selected_project_name, logs=str(e))
                finally:
                    sys.stdout = old_stdout

            if "result" in st.session_state and st.session_state.get("current_task") == ("issue", selected_issue['number']):
                st.markdown("### 📝 Final Report")
                st.markdown(str(st.session_state.result))
                
                if "evaluation" in st.session_state:
                    with st.expander("📊 Agent Workflow Evaluation", expanded=True):
                        try:
                            eval_data = json.loads(st.session_state.evaluation)
                            c1, c2, c3 = st.columns(3)
                            c1.metric("Security Score", f"{eval_data.get('security_score', 'N/A')}/10")
                            c2.metric("Logic Score", f"{eval_data.get('logic_score', 'N/A')}/10")
                            c3.metric("Efficiency Score", f"{eval_data.get('efficiency_score', 'N/A')}/10")
                            st.write(f"**Summary:** {eval_data.get('summary', 'No summary provided.')}")
                        except:
                            st.code(st.session_state.evaluation)

with tab2:
    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader("Select a PR")
        if not st.session_state.prs:
            st.write("No active PRs found.")
            selected_pr = None
        else:
            pr_options = {f"#{p['number']}: {p['title']}": p for p in st.session_state.prs}
            selected_pr_label = st.selectbox("Pull Request", options=list(pr_options.keys()))
            selected_pr = pr_options[selected_pr_label]
            if st.button("🔧 Address Comments", use_container_width=True):
                st.session_state.running = True
                st.session_state.current_task = ("pr", selected_pr['number'])

    with col2:
        if selected_pr:
            st.subheader(f"PR #{selected_pr['number']}: {selected_pr['title']}")
            st.markdown(f"**Branch:** `{selected_pr['headRefName']}` | [View on GitHub]({selected_pr['url']})")
            
            # Check Registry for persistent history
            last_pr_run = get_last_remediation("pr", str(selected_pr['number']), project_name=selected_project_name)
            if last_pr_run:
                st.info(f"✅ **Registry Record Found:** Last revision attempt on {last_pr_run['timestamp']}. Status: `{last_pr_run['status']}`")
                with st.expander("📄 See Last Persistent Report", expanded=False):
                    if last_pr_run.get('evaluation'):
                        st.markdown("#### 📊 Last Workflow Evaluation")
                        try:
                            eval_data = json.loads(last_pr_run['evaluation'])
                            c1, c2, c3 = st.columns(3)
                            c1.metric("Security", f"{eval_data.get('security_score', 'N/A')}/10")
                            c2.metric("Logic", f"{eval_data.get('logic_score', 'N/A')}/10")
                            c3.metric("Efficiency", f"{eval_data.get('efficiency_score', 'N/A')}/10")
                        except:
                            pass
                    
                    st.markdown("#### 📝 Last Report")
                    st.markdown(last_pr_run['report'])
                    if last_pr_run['logs']:
                        st.markdown("---")
                        st.markdown("**Logs:**")
                        st.code(last_pr_run['logs'])

            with st.expander("Latest Comments", expanded=True):
                comments = call_mcp("read_pr_comments", {"pr_number": str(selected_pr['number'])})
                st.text(comments)
            
            if st.session_state.get("running") and st.session_state.get("current_task") == ("pr", selected_pr['number']):
                st.markdown("### 🤖 Agent Thought Stream")
                log_container = st.empty()
                streamer = StreamToContainer(log_container)
                
                old_stdout = sys.stdout
                sys.stdout = streamer

                try:
                    with st.status("Agents are revising PR...", expanded=True) as status:
                        update_servers()
                        result_dict = run_pr_crew(str(selected_pr['number']), selected_pr['headRefName'])
                        st.session_state.pr_result = result_dict["report"]
                        st.session_state.pr_evaluation = result_dict["evaluation"]
                        st.session_state.running = False
                        
                        # Log to Persistent Registry
                        log_remediation(
                            task_type="pr",
                            task_id=str(selected_pr['number']),
                            status="SUCCESS",
                            project_name=selected_project_name,
                            report=str(result_dict["report"]),
                            logs=streamer.text,
                            evaluation=str(result_dict["evaluation"])
                        )
                        status.update(label="PR Updated & Registered!", state="complete", expanded=False)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
                    st.session_state.running = False
                    log_remediation("pr", str(selected_pr['number']), "ERROR", project_name=selected_project_name, logs=str(e))
                finally:
                    sys.stdout = old_stdout

            if "pr_result" in st.session_state and st.session_state.get("current_task") == ("pr", selected_pr['number']):
                st.markdown("### 📝 Final Report")
                st.markdown(str(st.session_state.pr_result))
                
                if "pr_evaluation" in st.session_state:
                    with st.expander("📊 Agent Workflow Evaluation", expanded=True):
                        try:
                            eval_data = json.loads(st.session_state.pr_evaluation)
                            c1, c2, c3 = st.columns(3)
                            c1.metric("Security Score", f"{eval_data.get('security_score', 'N/A')}/10")
                            c2.metric("Logic Score", f"{eval_data.get('logic_score', 'N/A')}/10")
                            c3.metric("Efficiency Score", f"{eval_data.get('efficiency_score', 'N/A')}/10")
                            st.write(f"**Summary:** {eval_data.get('summary', 'No summary provided.')}")
                        except:
                            st.code(st.session_state.pr_evaluation)

with tab3:
    st.subheader("🚨 Security & Quality Scan Results")
    
    vulns = st.session_state.get("vulnerabilities", {"bandit": [], "ruff": []})
    
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Bandit Issues", len(vulns.get("bandit", [])))
    c2.metric("Total Ruff Issues", len(vulns.get("ruff", [])))
    
    high_sev = [b for b in vulns.get("bandit", []) if b.get("issue_severity") == "HIGH"]
    c3.metric("High Severity (Bandit)", len(high_sev))

    st.markdown("---")
    
    col_a, col_b = st.columns(2)
    
    with col_a:
        st.markdown("### 🛡️ Bandit Vulnerabilities")
        if not vulns.get("bandit"):
            st.success("No Bandit issues found!")
        else:
            bandit_df = pd.DataFrame([{
                "File": b.get("filename"),
                "Issue": b.get("issue_text"),
                "Severity": b.get("issue_severity"),
                "Line": b.get("line_number")
            } for b in vulns.get("bandit", [])])
            st.dataframe(bandit_df, use_container_width=True)

    with col_b:
        st.markdown("### ⚡ Ruff Quality Issues")
        if not vulns.get("ruff"):
            st.success("No Ruff issues found!")
        else:
            ruff_df = pd.DataFrame([{
                "File": r.get("filename"),
                "Code": r.get("code"),
                "Message": r.get("message"),
                "Line": r.get("location", {}).get("row")
            } for r in vulns.get("ruff", [])])
            st.dataframe(ruff_df, use_container_width=True)

with tab4:
    st.subheader("📜 Remediation Registry History")
    history = get_all_history(project_name=selected_project_name)
    if not history:
        st.write(f"No remediation history found for project '{selected_project_name}'.")
    else:
        history_df = pd.DataFrame(history)
        # Select key columns for display
        display_df = history_df[["timestamp", "task_type", "task_id", "status"]]
        st.dataframe(display_df, use_container_width=True)
        
        st.markdown("### 🔍 Drill-down Registry Entry")
        entry_options = {f"{h['timestamp']} - {h['task_type']} #{h['task_id']}": h for h in history}
        selected_entry_label = st.selectbox("Select historical run to view", options=list(entry_options.keys()))
        selected_entry = entry_options[selected_entry_label]
        
        st.markdown(f"**Status:** `{selected_entry['status']}` | **Task:** {selected_entry['task_type']} #{selected_entry['task_id']}")
        
        if selected_entry.get('evaluation'):
            with st.expander("📊 Agent Workflow Evaluation", expanded=True):
                try:
                    eval_data = json.loads(selected_entry['evaluation'])
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Security Score", f"{eval_data.get('security_score', 'N/A')}/10")
                    c2.metric("Logic Score", f"{eval_data.get('logic_score', 'N/A')}/10")
                    c3.metric("Efficiency Score", f"{eval_data.get('efficiency_score', 'N/A')}/10")
                    st.write(f"**Summary:** {eval_data.get('summary', 'No summary provided.')}")
                except:
                    st.code(selected_entry['evaluation'])

        with st.expander("📄 View Full Report from Registry", expanded=True):
            st.markdown(selected_entry['report'])
        with st.expander("🛠️ View Execution Logs", expanded=False):
            st.code(selected_entry['logs'])

st.sidebar.markdown("---")
if st.sidebar.button("🔄 Refresh Data"):
    del st.session_state.issues
    del st.session_state.prs
    del st.session_state.vulnerabilities
    st.rerun()
