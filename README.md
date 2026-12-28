# MeetMate AI

A LangGraph multi-agent meeting assistant with Human-in-the-Loop. It turns a meeting transcript into a summary, minutes, decisions, action items and a follow-up email.

## Features
- Supervisor-based multi-agent workflow
- Custom state schema and Pydantic outputs
- SQLite checkpointing: resume a run by `thread_id` (Meeting ID)
- Manual approval before the critical tool: approve, request changes or reject
- Refuses text that is not a meeting transcript
- Live agent progress and history

## Workflow
    START -> supervisor -> analyst / action_items / email_writer / validator / rewrite -> supervisor
    supervisor -> human_review -> approve -> send_email -> END
                              -> changes -> human_rewrite -> supervisor
                              -> reject  -> END
    supervisor -> escalate -> END   (not a meeting)

## Tech stack
Python, LangGraph, Google Gemini, Streamlit, SQLite, Pydantic

## Run
1. `pip install -r requirements.txt`
2. Rename `.env.example` to `.env` and add your Gemini API key
3. `streamlit run app.py`
4. Upload `sample_transcript.txt`

In this demo the approved email is saved in the `outbox/` folder, not actually sent.

## Team contribution
| Member | Part |
|---|---|
| Member 1 | State and schemas, AI agents and prompts, project setup |
| Member 2 | Supervisor graph, human approval, checkpointing, Streamlit UI |
