"""MeetMate AI: Streamlit user interface."""
import streamlit as st
from langgraph.types import Command

from graph import build_graph

st.set_page_config(page_title="MeetMate AI")
st.title("MeetMate AI")


@st.cache_resource
def get_graph():
    return build_graph()


WORK = {
    "supervisor": "checking what is left and choosing the next agent",
    "analyst": "writing summary, minutes and decisions",
    "action_items": "finding tasks, owners and deadlines",
    "email_writer": "drafting the follow-up email",
    "validator": "checking the email against the transcript",
    "rewrite": "fixing the email and checking it again",
    "human_review": "waiting for your approval",
    "human_rewrite": "fixing the email using your feedback",
    "send_email": "saving the approved email in the outbox folder",
    "escalate": "refusing: this is not a meeting transcript",
}


def run(data):
    try:
        with st.status("Agents are working...", expanded=True) as box:
            for event in graph.stream(data, config, stream_mode="tasks"):
                name = event["name"]
                if "input" in event:            # this node has just started
                    box.update(label=f"{name} is {WORK.get(name, 'working')}...")
                elif not event.get("error") and not event.get("interrupts"):
                    line = f"✅ **{name}**: {WORK.get(name, 'done')}"
                    st.write(line)
        st.rerun()
    except Exception as error:
        st.error(f"Error: {error}. Progress is saved. Refresh the page and click Resume.")


graph = get_graph()
meeting_id = st.text_input("Meeting ID (use the same ID to resume)", "meeting-1")
config = {"configurable": {"thread_id": meeting_id}}
snapshot = graph.get_state(config)
state = snapshot.values

if not state:  # new meeting
    file = st.file_uploader("Upload transcript (.txt)", type="txt")
    if file and st.button("Analyze"):
        run({"transcript": file.read().decode("utf-8", errors="ignore")})
    st.stop()

# full history, read from the SQLite checkpoints (stays after refresh or restart)
past = list(graph.get_state_history(config))[1:]  # skip the newest (not finished yet)
with st.expander("Agent history (all steps)", expanded=True):
    number = 0
    for snap in reversed(past):
        for name in snap.next:
            if name in WORK:
                number += 1
                st.write(f"{number}. ✅ **{name}**: {WORK[name]}")

if "analysis" in state and state["analysis"].get("is_meeting", True):
    a = state["analysis"]
    st.subheader("Summary")
    st.write(a["summary"])
    st.subheader("Minutes of Meeting")
    for point in a["minutes"]:
        st.markdown(f"- {point}")
    st.subheader("Decisions")
    for point in a["decisions"]:
        st.markdown(f"- {point}")

if "tasks" in state:
    st.subheader("Action Items")
    st.table(state["tasks"])

if snapshot.next == ("human_review",):  # graph is paused for the human
    st.subheader("Review Email")
    check = state["validation"]
    if not check["approved"]:
        st.warning(f"Validator: {check['feedback']}")
    subject = st.text_input("Subject", state["email"]["subject"], key=f"s_{meeting_id}_{state['revisions']}")
    body = st.text_area("Body", state["email"]["body"], height=300, key=f"b_{meeting_id}_{state['revisions']}")
    reason = st.text_area("What should be changed? (for Request Changes)",
                          key=f"r_{meeting_id}_{state['revisions']}")
    col1, col2, col3 = st.columns(3)
    if col3.button("Request Changes"):
        if reason.strip():
            run(Command(resume={"action": "revise", "feedback": reason}))
        else:
            st.warning("Please write what should be changed.")
    if col1.button("Approve and Send", type="primary"):
        run(Command(resume={"action": "approve",
                            "email": {"subject": subject, "body": body}}))
    if col2.button("Reject"):
        run(Command(resume={"action": "reject"}))
elif snapshot.next:  # stopped in the middle (error or app closed)
    if st.button("Resume workflow"):
        run(None)
else:
    st.info(f"Email status: {state.get('status')}")
    if "email" in state:
        st.subheader("Final Email")
        st.write(f"**Subject:** {state['email']['subject']}")
        st.text(state["email"]["body"])