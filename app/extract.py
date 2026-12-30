"""Free text (Hindi / English / Hinglish) -> structured Details.

Two layers:
1. An extractor: LLM through LangChain if MODEL is set, otherwise simple rules.
2. Safety guards (burning smell, do-not-call, not home) that ALWAYS run, so the
   model can never switch off an urgent case.
"""
import os
import re
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Details(BaseModel):
    intent: Literal["proceed", "not_available", "do_not_call"] = "proceed"
    appliance: Optional[str] = None
    problem: Optional[str] = None
    landmark: Optional[str] = None
    preferred_slot: Optional[Literal["S1", "S2", "S3", "S4"]] = None
    preferred_day: Literal["tomorrow", "later"] = "tomorrow"
    time_confidence: Literal["clear", "vague", "none"] = "none"
    urgent: bool = False
    question: Optional[str] = Field(None, description="A question the customer asked")


URGENT = r"burn(ing|t)?\b|smoke|spark|electric shock|gas leak|jalne|dhuan|dhua\b|current lag|जलने|धुआं|धुआँ|करंट"
DNC = r"(do not|don't|dont) call|stop calling|(call|phone) mat|(कॉल|फोन) मत"
NOT_HOME = r"(will not|won't|wont|not) (be )?(at )?home|ghar (pe|par) (nahi|nahin)|घर पर नहीं"
APPLIANCES = {
    "fridge": r"fridge|refrigerator|फ्रिज", "washing machine": r"washing machine|वॉशिंग",
    "microwave": r"microwave", "AC": r"\bac\b|air condition|एसी", "geyser": r"geyser|गीज़र",
    "TV": r"\btv\b|टीवी",
}
LANDMARK = r"\bnear\b|opposite|behind|next to|ke (paas|pass|saamne|samne|peeche)|के (पास|सामने|पीछे)"
VAGUE = r"maybe|sometime|shayad|around|after lunch|anytime|kabhi bhi|शायद"
LATER = r"day after|next week|parso|परसों|monday|tuesday|some other day"


def _slot_for(text: str) -> Optional[str]:
    m = re.search(r"\b(\d{1,2})\s*(am|pm|baje|o'?clock|बजे)", text)
    if m:
        hour = int(m.group(1))
        if hour < 8:
            hour += 12
        for slot, (start, end) in {"S1": (9, 11), "S2": (11, 13),
                                   "S3": (14, 16), "S4": (16, 18)}.items():
            if start <= hour < end:
                return slot
        return None
    for slot, pattern in (("S3", r"after lunch|afternoon|dopahar|दोपहर"),
                          ("S4", r"evening|shaam|शाम"),
                          ("S1", r"morning|subah|सुबह")):
        if re.search(pattern, text):
            return slot
    return None


def rule_extract(text: str) -> Details:
    """Offline fallback. Deliberately simple: the LLM handles general language."""
    low = text.lower()
    d = Details()
    for sentence in re.split(r"[.!।;]", text):
        s = sentence.strip()
        if not s:
            continue
        for name, pattern in APPLIANCES.items():
            if re.search(pattern, s.lower()):
                d.appliance, d.problem = name, s
        if re.search(LANDMARK, s.lower()):
            d.landmark = s
    d.preferred_slot = _slot_for(low)
    if re.search(VAGUE, low):
        d.time_confidence = "vague"
    elif d.preferred_slot:
        d.time_confidence = "clear"
    if re.search(LATER, low):
        d.preferred_day = "later"
    if "?" in text or re.search(r"how much|kitna|kitne|कितना", low):
        d.question = text.strip()
    return d


PROMPT = """You extract details from a customer's reply about a home appliance repair visit.
The reply may be Hindi, English or Hinglish. Fill only what the customer actually said.
Slots: S1 09:00-11:00, S2 11:00-13:00, S3 14:00-16:00, S4 16:00-18:00.
time_confidence is "vague" if they hedge (maybe, sometime, after lunch).
preferred_day is "later" only if they ask for a day other than tomorrow."""


def llm_extract(text: str) -> Details:
    from langchain.chat_models import init_chat_model

    model = init_chat_model(os.environ["MODEL"], temperature=0)
    return model.with_structured_output(Details).invoke(
        [("system", PROMPT), ("human", text)])


def extract(text: str) -> Details:
    d = llm_extract(text) if os.getenv("MODEL") else rule_extract(text)
    low = text.lower()
    if re.search(URGENT, low):
        d.urgent = True
    if re.search(NOT_HOME, low):
        d.intent = "not_available"
    if re.search(DNC, low):
        d.intent = "do_not_call"
    return d
