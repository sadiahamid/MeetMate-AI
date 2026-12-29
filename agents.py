"""The four AI agents (Gemini)."""
import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from schemas import Analysis, ActionItems, Email, Validation

load_dotenv()


def ask_gemini(schema, prompt):
    llm = ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"))
    return llm.with_structured_output(schema).invoke(prompt).model_dump()


# ---------- 3. Agents (each one is a node) ----------
def analyst_agent(state):
    prompt = ("Analyze this meeting transcript. Use only facts from it. If it is not a meeting transcript, set is_meeting to false.\n\n"
              + state["transcript"])
    return {"analysis": ask_gemini(Analysis, prompt)}


def action_item_agent(state):
    prompt = ("Extract all action items with owner and deadline. Do not guess.\n"
              "If a date or owner changed during the discussion, use only the last one "
              "that was agreed. A rejected suggestion is not a deadline.\n\n"
              + state["transcript"])
    return {"tasks": ask_gemini(ActionItems, prompt)["tasks"]}


def email_agent(state):
    feedback = state.get("validation", {}).get("feedback", "")
    prompt = (f"Write a short professional follow-up email.\n"
              f"Summary and decisions: {state['analysis']}\n"
              f"Tasks: {state['tasks']}\n"
              f"Fix this feedback if any: {feedback}")
    return {"email": ask_gemini(Email, prompt),
            "revisions": state.get("revisions", 0) + 1}


def validator_agent(state):
    prompt = (f"Check the email against the transcript. Reject it only for wrong "
              f"or invented facts, or missing tasks.\n\n"
              f"Transcript: {state['transcript']}\nEmail: {state['email']}")
    return {"validation": ask_gemini(Validation, prompt)}
