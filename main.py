"""Run the whole day.  python main.py          (LangGraph)
                      python main.py --local  (same nodes, no LangGraph installed)"""
import sys
from pathlib import Path

from app.agents import EDGES, NODES, ROUTES, initial_state, name_of
from app.data import SLOTS, TECHNICIANS
from app.store import save


def run_local(state):
    node = "call"
    while True:
        state.update(NODES[node](state))
        if node == "decide":
            return state
        node = EDGES.get(node) or ROUTES[node][0](state)


def run(local: bool):
    if local:
        return run_local(initial_state())
    from app.graph import build_graph

    return build_graph().invoke(
        initial_state(), config={"recursion_limit": 100, "run_name": "confirm-visits"})


def report(state):
    print("\nSCHEDULE")
    for tid, tech in TECHNICIANS.items():
        for sid, time in SLOTS.items():
            b = state["schedule"].get(f"{tid}|{sid}")
            line = (f"{b['customer']} {name_of(b['customer']):7} {b['status']:9} {b['reason']}"
                    if b else "-- free")
            print(f"  {tech:7} {time}  {line}")
    print("\nHUMAN QUEUE (urgent first)")
    for t in sorted(state["tickets"], key=lambda t: t["priority"] != "urgent"):
        print(f"  [{t['priority']}] {t['customer']}: {t['reason']}")
    print("\nDECISIONS")
    for x in state["logs"]:
        print(f"  {x['customer']}: {x['decision']} - {x['reason']}")


if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    result = run("--local" in sys.argv)
    report(result)
    save(result, Path(__file__).parent / "out")
