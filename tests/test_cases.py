import os

os.environ.pop("MODEL", None)  # tests use the offline extractor

import pytest

from app.extract import extract
from app.rag import answer
from main import run_local
from app.agents import initial_state


@pytest.fixture(scope="module")
def state():
    return run_local(initial_state())


def booking(state, cid):
    return next((k, v) for k, v in state["schedule"].items() if v["customer"] == cid)


def reason(state, cid):
    return next(t for t in state["tickets"] if t["customer"] == cid)


@pytest.mark.parametrize("cid,words", [
    ("C01", "wrong key"), ("C02", "did not answer"), ("C03", "will not be home"),
    ("C04", "unclear"), ("C08", "not to be called")])
def test_held_and_sent_to_human(state, cid, words):
    assert booking(state, cid)[1]["status"] == "hold"
    assert words in reason(state, cid)["reason"]


def test_case5_full_slot_offers_alternative(state):
    assert any("is full" in t for _, t in state["records"]["C05"]["transcript"])
    key, b = booking(state, "C05")
    assert key.endswith("S4") and b["status"] == "confirmed"


def test_case6_urgent(state):
    assert reason(state, "C06")["priority"] == "urgent"
    assert booking(state, "C06")[1]["status"] == "hold"


def test_case7_unknown_price(state):
    assert answer("How much will the repair cost?") is None
    assert "not in FAQ" in reason(state, "C07")["reason"]
    assert booking(state, "C07")[1]["status"] == "confirmed"


def test_case8_flag_saved(state):
    assert "C08" in state["do_not_call"]


def test_known_question_is_answered():
    assert "299" in answer("What is the visit charge?")


def test_hindi_safety_guard():
    assert extract("AC se jalne ki smell aa rahi hai").urgent


def test_no_double_booking_and_waitlist_only_if_confirmed(state):
    customers = [v["customer"] for v in state["schedule"].values()]
    assert len(customers) == len(set(customers))
    for wid in ("W02", "W04"):
        assert wid not in customers
