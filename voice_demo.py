import os
import subprocess

os.environ["LANGSMITH_TRACING"] = "false"

from main import run
from app.agents import name_of

PS = ("Add-Type -AssemblyName System.Speech;"
      "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
      "$s.SelectVoiceByHints($env:GENDER);$s.Speak($env:LINE)")


def speak(text, gender):
    subprocess.run(["powershell", "-NoProfile", "-Command", PS],
                   env={**os.environ, "LINE": text, "GENDER": gender})


state = run(local=False)
for cid in ["C05", "C06", "C07"]:
    print(f"\n===== Call to {name_of(cid)} =====")
    for who, text in state["records"][cid]["transcript"]:
        print(f"{who.upper()}: {text}")
        line = text.replace("[key ", "Pressed ").replace("]", "")
        speak(line, "Female" if who == "agent" else "Male")
    ticket = state["records"][cid]["ticket"]
    print("HUMAN HANDOFF:", ticket[1] if ticket else "not needed")