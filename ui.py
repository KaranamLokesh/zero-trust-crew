import streamlit as st
import json
import asyncio
import sys
import pandas as pd
from io import StringIO
from crew.main import read_only_fs_server, run_crew, run_pr_crew
from crew.storage import log_remediation, get_last_remediation, get_all_history

st.set_page_config(page_title="Zero-Trust Crew UI", layout="wide")

st.title("🛡️ Zero-Trust Crew: Auto-Remediation")
st.markdown("Secure agent crew for fixing bugs and addressing PR feedback.")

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
            last_run = get_last_remediation("issue", str(selected_issue['number']))
            if last_run:
                st.info(f"✅ **Registry Record Found:** Last remediation attempt on {last_run['timestamp']}. Status: `{last_run['status']}`")
                with st.expander("📄 See Last Persistent Report", expanded=False):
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
                        result = run_crew(str(selected_issue['number']))
                        st.session_state.result = result
                        st.session_state.running = False
                        
                        # Log to Persistent Registry
                        log_remediation(
                            task_type="issue",
                            task_id=str(selected_issue['number']),
                            status="SUCCESS",
                            report=str(result),
                            logs=streamer.text
                        )
                        status.update(label="Work Complete & Registered!", state="complete", expanded=False)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
                    st.session_state.running = False
                    log_remediation("issue", str(selected_issue['number']), "ERROR", logs=str(e))
                finally:
                    sys.stdout = old_stdout

            if "result" in st.session_state and st.session_state.get("current_task") == ("issue", selected_issue['number']):
                st.markdown("### 📝 Final Report")
                st.markdown(str(st.session_state.result))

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
            last_pr_run = get_last_remediation("pr", str(selected_pr['number']))
            if last_pr_run:
                st.info(f"✅ **Registry Record Found:** Last revision attempt on {last_pr_run['timestamp']}. Status: `{last_pr_run['status']}`")
                with st.expander("📄 See Last Persistent Report", expanded=False):
                    st.markdown(last_pr_run['report'])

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
                        result = run_pr_crew(str(selected_pr['number']), selected_pr['headRefName'])
                        st.session_state.pr_result = result
                        st.session_state.running = False
                        
                        # Log to Persistent Registry
                        log_remediation(
                            task_type="pr",
                            task_id=str(selected_pr['number']),
                            status="SUCCESS",
                            report=str(result),
                            logs=streamer.text
                        )
                        status.update(label="PR Updated & Registered!", state="complete", expanded=False)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
                    st.session_state.running = False
                    log_remediation("pr", str(selected_pr['number']), "ERROR", logs=str(e))
                finally:
                    sys.stdout = old_stdout

            if "pr_result" in st.session_state and st.session_state.get("current_task") == ("pr", selected_pr['number']):
                st.markdown("### 📝 Final Report")
                st.markdown(str(st.session_state.pr_result))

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
    history = get_all_history()
    if not history:
        st.write("No remediation history found in registry.")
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
