"""Show saved checkpoints: python show_checkpoints.py meeting-1"""
import sys

from graph import build_graph

config = {"configurable": {"thread_id": sys.argv[1]}}
for snap in reversed(list(build_graph().get_state_history(config))):
    print("step", snap.metadata["step"], "| next:", snap.next, "| saved:", list(snap.values))
