"""The three agents, the human handoff node and the routing rules."""
from typing import Optional, TypedDict

from . import rag
from .data import SCRIPT, SLOTS, TECHNICIANS, VISITS, WAITLIST
from .extract import extract

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."


class State(TypedDict):
    queue: list          # customer ids still to call
    current: Optional[dict]
    records: dict        # id -> final record of each call
    schedule: dict       # "T1|S1" -> booking (one key per slot, so no double booking)
    tickets: list        # human handoff queue
    logs: list           # decision log
    do_not_call: list


def initial_state() -> State:
    schedule = {f"{t}|{s}": {"customer": c, "status": "booked", "reason": "Booked earlier"}
                for c, (_, t, s) in VISITS.items()}
    return State(queue=list(VISITS), current=None, records={}, schedule=schedule,
                 tickets=[], logs=[], do_not_call=[])


def name_of(cid: str) -> str:
    return VISITS[cid][0] if cid in VISITS else WAITLIST[cid][0]


def open_slots(schedule: dict) -> list:
    return [f"{t}|{s}" for s in SLOTS for t in TECHNICIANS if f"{t}|{s}" not in schedule]


def place_call(cid: str) -> dict:
    """Simulated telephony: retry once on no answer or wrong key."""
    rec = {"id": cid, "key": None, "responses": [], "transcript": [], "status": "hold",
           "details": {}, "ticket": None}
    for key in SCRIPT[cid]["keys"][:2]:
        rec["transcript"].append(("agent", MENU))
        if key is None:
            rec["responses"].append("no_answer")
            continue
        rec["transcript"].append(("customer", f"[key {key}]"))
        if key in ("1", "2", "3"):
            rec["key"] = key
            rec["responses"].append(f"key_{key}")
            reply = {"1": "Thank you, your visit is noted as confirmed.",
                     "2": "Your visit is cancelled. Call us any time to book again.",
                     "3": "Sure, let us find a new time."}[key]
            rec["transcript"].append(("agent", reply))
            break
        rec["responses"].append(f"wrong_key_{key}")
        rec["transcript"].append(("agent", "Sorry, that is not a valid option."))
    return rec


# --- Agent 1: calling ---------------------------------------------------------
def calling_agent(state: State) -> dict:
    cid, *rest = state["queue"]
    if cid in state["do_not_call"]:  # consent check before dialling
        rec = {"id": cid, "key": None, "responses": [], "transcript": [], "status": "hold",
               "details": {}, "ticket": ("normal", "On do-not-call list; contact manually")}
        return {"queue": rest, "current": rec}
    rec = place_call(cid)
    if rec["key"] == "2":
        rec["status"] = "cancelled"
    elif rec["key"] is None:
        what = "did not answer" if rec["responses"][-1] == "no_answer" else "pressed a wrong key"
        rec["ticket"] = ("normal", f"Customer {what} twice; confirm manually before dispatch")
    return {"queue": rest, "current": rec}


# --- Agent 2: details ---------------------------------------------------------
def _offer(state: State) -> list:
    """Slots that still have a free technician, allowing for moves already requested."""
    taken = {}
    for r in state["records"].values():
        want = r["details"].get("preferred_slot")
        if r["status"] == "confirmed" and want and want != VISITS[r["id"]][2]:
            taken[want] = taken.get(want, 0) + 1
    free = {}
    for key in open_slots(state["schedule"]):
        s = key.split("|")[1]
        free[s] = free.get(s, 0) + 1
    return [s for s in SLOTS if free.get(s, 0) - taken.get(s, 0) > 0]


def detail_agent(state: State) -> dict:
    rec = state["current"]
    cid, booked = rec["id"], VISITS[rec["id"]][2]
    say = lambda text: rec["transcript"].append(("agent", text))
    details, full_slot, unanswered = {}, None, None
    say("Please tell me the appliance problem, a landmark and your preferred time.")

    for reply in SCRIPT[cid]["replies"]:
        rec["transcript"].append(("customer", reply))
        try:
            found = extract(reply)
        except Exception as error:  # model down or bad output -> a person takes over
            rec["ticket"] = ("normal", f"Could not process reply ({type(error).__name__})")
            break
        for k, v in found.model_dump().items():
            if k == "urgent":
                details[k] = v or details.get(k, False)
            elif k == "time_confidence":
                if v != "none":
                    details[k] = v
            elif k == "preferred_day":
                if v == "later":
                    details[k] = v
            elif v is not None:
                details[k] = v

        if details["urgent"]:
            say("Please switch off the appliance, unplug it only if it is safe, and do not "
                "use it. A person will call you right away.")
            break
        if found.intent == "do_not_call":
            say("Understood. We will not make automated calls to you again.")
            break
        if found.intent == "not_available":
            say("Noted. A person will check what you would like to do.")
            break
        if found.question:
            try:
                reply_text = rag.answer(found.question)
            except Exception:
                reply_text = None
            if reply_text is None:
                unanswered = found.question
                say("I do not have that information. I will pass it to our team.")
            else:
                say(reply_text)
        want = details.get("preferred_slot")
        if want and want != booked and details.get("preferred_day") != "later":
            offer = _offer(state)
            if want not in offer:
                full_slot = want
                say(f"{SLOTS[want]} is full. Available: "
                    + ", ".join(SLOTS[s] for s in offer))
                details.pop("preferred_slot")
            else:
                full_slot = None

    details.setdefault("intent", "proceed")
    details.setdefault("urgent", False)
    rec["details"] = details
    want = details.get("preferred_slot")

    # First matching rule wins: safety and consent come before scheduling.
    if rec["ticket"]:
        pass
    elif details["urgent"]:
        rec["ticket"] = ("urgent", "Safety risk reported (burning/smoke/shock); call now")
    elif details["intent"] == "do_not_call":
        state["do_not_call"].append(cid)
        rec["ticket"] = ("normal", "Asked not to be called; check if the visit still stands "
                                   "using a non-automated channel")
    elif details["intent"] == "not_available":
        rec["ticket"] = ("normal", "Pressed 1 but then said they will not be home")
    elif details.get("preferred_day") == "later":
        rec["status"] = "later"
        rec["ticket"] = ("normal", "Wants another day; agree a new date")
    elif details.get("time_confidence") == "vague":
        rec["ticket"] = ("normal", "Time preference is unclear; confirm an exact slot")
    elif full_slot:
        rec["ticket"] = ("normal", f"Asked for full slot {SLOTS[full_slot]}; none accepted")
    elif rec["key"] == "3" and not want:
        rec["ticket"] = ("normal", "Wants to reschedule but gave no usable time")
    else:
        rec["status"] = "confirmed"
        missing = [f for f in ("problem", "landmark") if not details.get(f)]
        if unanswered:
            rec["ticket"] = ("normal", f"Question not in FAQ: {unanswered}")
        elif missing:
            rec["ticket"] = ("normal", f"Visit confirmed but missing: {', '.join(missing)}")
    return {"current": rec, "do_not_call": state["do_not_call"]}


# --- Human handoff ------------------------------------------------------------
def human_handoff(state: State) -> dict:
    rec = state["current"]
    priority, reason = rec["ticket"]
    tickets = state["tickets"] + [{"customer": rec["id"], "priority": priority, "reason": reason}]
    return {"tickets": tickets}


def save_record(state: State) -> dict:
    rec = state["current"]
    return {"records": {**state["records"], rec["id"]: rec}, "current": None}


# --- Agent 3: decision --------------------------------------------------------
def decision_agent(state: State) -> dict:
    schedule = dict(state["schedule"])
    records = dict(state["records"])
    tickets = list(state["tickets"])
    logs = []

    def log(cid, decision, reason):
        logs.append({"customer": cid, "decision": decision, "reason": reason,
                     "sent_to_human": any(t["customer"] == cid for t in tickets)})

    def key_of(cid):
        return next(k for k, v in schedule.items() if v["customer"] == cid)

    # 1. Free cancelled and postponed slots first.
    for cid, r in records.items():
        if r["status"] in ("cancelled", "later"):
            del schedule[key_of(cid)]
            why = "Customer cancelled" if r["status"] == "cancelled" else "Customer wants another day"
            log(cid, "slot freed", why)

    # 2. Keep, move or hold the remaining visits.
    for cid, r in records.items():
        if r["status"] == "hold":
            key = key_of(cid)
            reason = r["ticket"][1]
            schedule[key] = {"customer": cid, "status": "hold", "reason": reason}
            log(cid, "hold: do not dispatch", reason)
        elif r["status"] == "confirmed":
            old = key_of(cid)
            tech, slot = old.split("|")
            want = r["details"].get("preferred_slot") or slot
            if want == slot:
                schedule[old] = {"customer": cid, "status": "confirmed",
                                 "reason": "Customer confirmed the booked slot"}
                log(cid, "confirmed", schedule[old]["reason"])
                continue
            free = sorted((k for k in open_slots(schedule) if k.endswith(want)),
                          key=lambda k: not k.startswith(tech))
            if free:
                del schedule[old]
                schedule[free[0]] = {"customer": cid, "status": "confirmed",
                                     "reason": f"Moved from {SLOTS[slot]} at customer's request"}
                log(cid, "moved", schedule[free[0]]["reason"])
            else:
                reason = f"Requested slot {SLOTS[want]} is no longer free"
                schedule[old] = {"customer": cid, "status": "hold", "reason": reason}
                tickets.append({"customer": cid, "priority": "normal", "reason": reason})
                log(cid, "hold: do not dispatch", reason)

    # 3. Fill open slots from the waiting list, only after they press 1.
    waiting = sorted(WAITLIST, key=lambda w: WAITLIST[w][2])
    for key in open_slots(schedule):
        slot = key.split("|")[1]
        for wid in list(waiting):
            pref = WAITLIST[wid][1]
            if pref not in (None, slot) or wid in state["do_not_call"]:
                continue
            waiting.remove(wid)
            rec = place_call(wid)
            if rec["key"] == "1":
                rec["status"] = "confirmed"
                reason = f"Waiting list priority {WAITLIST[wid][2]}, confirmed on call"
                schedule[key] = {"customer": wid, "status": "confirmed", "reason": reason}
                records[wid] = rec
                log(wid, "booked from waiting list", reason)
                break
            rec["status"] = "cancelled" if rec["key"] == "2" else "hold"
            records[wid] = rec
            log(wid, "stays off schedule", "Declined the slot" if rec["key"] == "2"
                else "Did not confirm the offered slot")
    for wid in waiting:
        log(wid, "still waiting", "No open slot matched their preference")
    return {"schedule": schedule, "records": records, "tickets": tickets, "logs": logs}


# --- Routing ------------------------------------------------------------------
def after_call(state: State) -> str:
    rec = state["current"]
    if rec["key"] in ("1", "3"):
        return "detail"
    return "human" if rec["ticket"] else "save"


def after_detail(state: State) -> str:
    return "human" if state["current"]["ticket"] else "save"


def after_save(state: State) -> str:
    return "call" if state["queue"] else "decide"


NODES = {"call": calling_agent, "detail": detail_agent, "human": human_handoff,
         "save": save_record, "decide": decision_agent}
ROUTES = {"call": (after_call, ["detail", "human", "save"]),
          "detail": (after_detail, ["human", "save"]),
          "save": (after_save, ["call", "decide"])}
EDGES = {"human": "save"}
