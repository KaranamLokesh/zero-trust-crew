import streamlit as st
import json
import asyncio
from crew.main import read_only_fs_server, run_crew

st.set_page_config(page_title="Zero-Trust Crew UI", layout="wide")

st.title("🛡️ Zero-Trust Crew: Auto-Remediation")
st.markdown("Select a GitHub issue to investigate and fix with our secure agent crew.")

# Helper to run async MCP calls
def call_mcp(tool_name, args=None):
    return read_only_fs_server.call(tool_name, args)

# 1. Fetch Issues
if "issues" not in st.session_state:
    with st.spinner("Fetching GitHub issues..."):
        issues_json = call_mcp("list_issues")
        try:
            st.session_state.issues = json.loads(issues_json)
        except:
            st.error(f"Failed to fetch issues: {issues_json}")
            st.session_state.issues = []

# 2. UI Layout
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("Open Issues")
    if not st.session_state.issues:
        st.write("No open issues found.")
    else:
        # Create a display for the issues
        issue_options = {f"#{i['number']}: {i['title']}": i for i in st.session_state.issues}
        selected_label = st.selectbox("Select an issue", options=list(issue_options.keys()))
        selected_issue = issue_options[selected_label]

        st.info(f"**Status:** {selected_issue['state']}")
        
        if st.button("🚀 Run Auto-Fix", use_container_width=True):
            st.session_state.running = True
            st.session_state.current_issue = selected_issue['number']

with col2:
    if selected_issue:
        st.subheader(f"Issue #{selected_issue['number']}: {selected_issue['title']}")
        
        # Display Issue Body
        with st.expander("View Issue Description", expanded=True):
            with st.spinner("Loading description..."):
                issue_body = call_mcp("read_issue", {"issue_number": str(selected_issue['number'])})
                st.markdown(issue_body)
        
        if st.session_state.get("running") and st.session_state.get("current_issue") == selected_issue['number']:
            with st.status("Agents are working...", expanded=True) as status:
                st.write("Investigating bug...")
                # In a real app, we'd stream logs. Here we just run the crew.
                try:
                    result = run_crew(str(st.session_state.current_issue))
                    st.session_state.result = result
                    st.session_state.running = False
                    status.update(label="Work Complete!", state="complete", expanded=False)
                except Exception as e:
                    st.error(f"Error running crew: {str(e)}")
                    st.session_state.running = False

        if "result" in st.session_state and st.session_state.get("current_issue") == selected_issue['number']:
            result_text = str(st.session_state.result)
            
            # Check for security alerts
            if "SECURITY ALERT" in result_text:
                st.error("### 🚨 Security Alert: Code Rejection")
                st.markdown(result_text)
                
                # Extract Rejected Commit Link
                if "Rejected commit link:" in result_text:
                    reject_link = result_text.split("Rejected commit link:")[1].strip().split("\n")[0].strip()
                    if reject_link.startswith("http"):
                        st.info(f"The malicious code was pushed to a rejected branch for inspection: [View Rejected Commit]({reject_link})")
            else:
                st.success("### ✅ Final Result")
                st.markdown(result_text)
            
            # Extract PR link if possible
            if "Pull Request created successfully:" in result_text:
                pr_link = result_text.split("Pull Request created successfully:")[1].strip().split("\n")[0].strip()
                if pr_link.startswith("http"):
                    st.balloons()
                    st.markdown(f"#### [🔗 View Pull Request on GitHub]({pr_link})")
                else:
                    st.markdown("#### [🔗 View Pull Requests on GitHub](https://github.com/KaranamLokesh/zero-trust-crew/pulls)")
    else:
        st.write("Select an issue from the left to begin.")

st.sidebar.markdown("---")
st.sidebar.write("Powered by **CrewAI** & **MCP**")
if st.sidebar.button("Refresh Issues"):
    del st.session_state.issues
    st.rerun()
