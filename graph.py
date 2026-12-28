"""LangGraph workflow: supervisor, human review, checkpointing."""
import sqlite3
from pathlib import Path

from langchain_core.tools import tool
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt

from agents import (analyst_agent, action_item_agent, email_agent,
                    validator_agent)
from schemas import MeetingState


# ---------- 4. Supervisor: decides which agent runs next ----------
def supervisor(state):
    return {}  # it only routes, it does not change the state


def route(state):
    if "analysis" not in state:
        return "analyst"
    if not state["analysis"].get("is_meeting", True):
        return "escalate"   # refuse: wrong kind of input
    if "tasks" not in state:
        return "action_items"
    if "email" not in state:
        return "email_writer"
    if "validation" not in state:
        return "validator"
    # failed check: rewrite, but at most 2 drafts to avoid an endless loop
    if not state["validation"]["approved"] and state["revisions"] < 2:
        return "rewrite"
    return "human_review"


def escalate(state):
    return {"status": "refused: not a meeting transcript, please check it manually"}


def rewrite(state):
    result = email_agent(state)
    check = validator_agent({**state, **result})
    return {**result, **check}


# ---------- 5. Human-in-the-loop ----------
def human_review(state):
    # the graph pauses here until the user answers
    answer = interrupt({"email": state["email"]})
    if answer["action"] == "approve":
        return {"email": answer["email"], "status": "approved"}
    if answer["action"] == "revise":
        # the reviewer's reason goes back to the email writer as feedback
        return {"validation": {"approved": False, "feedback": answer["feedback"]},
                "status": "changes requested"}
    return {"status": "rejected"}


def human_rewrite(state):
    note = (f"Reviewer asked: {state['validation']['feedback']}\n"
            f"Change this email accordingly: {state['email']}")
    result = email_agent({**state, "validation": {"feedback": note}})
    check = validator_agent({**state, **result})
    return {**result, **check}


@tool
def send_email_tool(subject: str, body: str) -> str:
    """Send the follow-up email (demo: saves it in the outbox folder)."""
    Path("outbox").mkdir(exist_ok=True)
    name = f"email_{abs(hash(body))}.txt"
    Path("outbox", name).write_text(f"Subject: {subject}\n\n{body}", encoding="utf-8")
    return "sent (saved in outbox folder)"


def send_email(state):
    # the critical tool runs only after human approval
    return {"status": send_email_tool.invoke(state["email"])}


def after_review(state):
    if state["status"] == "approved":
        return "send_email"
    if state["status"] == "changes requested":
        return "human_rewrite"
    return END


# ---------- 6. Build the graph ----------
def build_graph(db_path="meetmate.db"):
    g = StateGraph(MeetingState)
    agents = {"analyst": analyst_agent, "action_items": action_item_agent,
              "email_writer": email_agent, "validator": validator_agent,
              "rewrite": rewrite}
    g.add_node("supervisor", supervisor)
    for name, function in agents.items():
        g.add_node(name, function)
        g.add_edge(name, "supervisor")   # every agent reports back
    g.add_node("human_review", human_review)
    g.add_node("send_email", send_email)
    g.add_node("human_rewrite", human_rewrite)
    g.add_edge("human_rewrite", "supervisor")
    g.add_node("escalate", escalate)
    g.add_edge("escalate", END)

    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", route, [*agents, "human_review", "escalate"])
    g.add_conditional_edges("human_review", after_review, ["send_email", "human_rewrite", END])
    g.add_edge("send_email", END)

    conn = sqlite3.connect(db_path, check_same_thread=False)
    return g.compile(checkpointer=SqliteSaver(conn))