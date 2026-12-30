# Traces and 3-minute demo

## Two LangSmith traces
1. Success: fill in `.env`, run `python main.py`, open the `confirm-visits` run, click Share.
2. Failure: run `MODEL=openai:does-not-exist python main.py`
   (PowerShell: `$env:MODEL="openai:does-not-exist"; python main.py`).
   The model calls fail, the graph still finishes, and replies go to the human queue. Share that run.

## Video
| Time | Show |
|---|---|
| 0:00-0:30 | Problem and `docs/flow.md` |
| 0:30-1:30 | `python main.py`: schedule and human queue; point to cases 5, 6, 7 |
| 1:30-2:00 | Successful and failed traces |
| 2:00-2:30 | SQL schedule query, Mongo human-cases query, a rejected double booking |
| 2:30-3:00 | Integration page and limits |

## Review questions to prepare
- **Why hold instead of cancel?** Silence is not consent to cancel.
- **Why keyword guards with an LLM?** Safety and consent must not depend on model output.
- **What stops double booking?** One dictionary key per slot in code, a unique constraint in the database.
- **Where is the conditional routing?** `after_call`, `after_detail`, `after_save` in `agents.py`.
- **Where is the state?** `State` in `agents.py`.
- **How does RAG avoid inventing a price?** It answers only from retrieved FAQ text, else returns nothing.
