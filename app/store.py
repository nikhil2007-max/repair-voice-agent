"""PostgreSQL gets an SQL file; MongoDB gets documents (or JSON files if MONGO_URI is unset)."""
import json
import os
from pathlib import Path

from .data import SLOTS, TECHNICIANS, VISIT_DATE, VISITS, WAITLIST


def q(value) -> str:
    """Quote a value as an SQL literal."""
    if value is None:
        return "NULL"
    return "'" + str(value).replace("'", "''") + "'"


def write_sql(state, path: Path):
    rows = ["BEGIN;",
            "TRUNCATE schedule, call_responses, waiting_list, visits, technicians, customers "
            "RESTART IDENTITY;"]

    def insert(table, *values):
        rows.append(f"INSERT INTO {table} VALUES ({', '.join(q(v) for v in values)});")

    for cid in list(VISITS) + list(WAITLIST):
        name = VISITS[cid][0] if cid in VISITS else WAITLIST[cid][0]
        insert("customers", cid, name, cid in state["do_not_call"])
    for tid, name in TECHNICIANS.items():
        insert("technicians", tid, name)
    for cid, (_, _, slot) in VISITS.items():
        insert("visits", "V" + cid, cid, VISIT_DATE, SLOTS[slot])
    for wid, (_, pref, priority) in WAITLIST.items():
        insert("waiting_list", wid, SLOTS.get(pref), priority)
    for cid, rec in state["records"].items():
        for attempt, response in enumerate(rec["responses"], 1):
            insert("call_responses", cid, attempt, response)
    for key, booking in state["schedule"].items():
        tech, slot = key.split("|")
        insert("schedule", tech, VISIT_DATE, SLOTS[slot], booking["customer"],
               booking["status"], booking["reason"])
    rows.append("COMMIT;")
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def documents(state):
    return {
        "transcripts": [{"customer_id": c, "turns": [{"who": w, "text": t}
                         for w, t in r["transcript"]]} for c, r in state["records"].items()],
        "extracted": [{"customer_id": c, **r["details"]}
                      for c, r in state["records"].items() if r["details"]],
        "decision_logs": [{"customer_id": x["customer"], "decision": x["decision"],
                           "reason": x["reason"], "sent_to_human": x["sent_to_human"],
                           "visit_date": VISIT_DATE} for x in state["logs"]],
    }


def save(state, out: Path):
    out.mkdir(exist_ok=True)
    write_sql(state, out / "load.sql")
    docs = documents(state)
    for name, items in docs.items():
        (out / f"{name}.json").write_text(
            json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")
    if os.getenv("MONGO_URI"):
        from pymongo import MongoClient

        db = MongoClient(os.environ["MONGO_URI"]).repair
        for name, items in docs.items():
            db[name].delete_many({})
            if items:
                db[name].insert_many([dict(i) for i in items])
