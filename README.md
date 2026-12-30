# Repair visit confirmation agent (text simulation, mock data)

## Setup
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env                                # add your keys
    python main.py                                      # LangGraph run
    python main.py --local                              # same nodes without LangGraph
    python -m pytest -q                                 # offline, no API key needed

Without `MODEL`, a rule-based extractor is used. With `MODEL`, LangChain structured output is used.

## Databases
    createdb repair
    psql -d repair -f schema.sql
    python main.py                  # writes out/load.sql and out/*.json
    psql -d repair -f out/load.sql
    psql -d repair -f queries.sql
Set `MONGO_URI` to also write to MongoDB, then in `mongosh`:

    use repair
    db.transcripts.findOne()
    db.decision_logs.find({ sent_to_human: true })

**Why PostgreSQL:** customers, visits, technicians, waiting list, call responses and the schedule are
fixed-shape, related records that need transactions and constraints.
**Why MongoDB:** transcripts, extracted JSON and decision logs vary in shape and length, are mostly
appended and read as whole documents.
**No double booking:** `UNIQUE (technician_id, visit_date, slot)` in `schema.sql`.

## Design
| Part | File |
|---|---|
| Calling, detail, decision agents, human handoff, routing | `app/agents.py` |
| LangGraph state graph | `app/graph.py` |
| LangChain structured output, safety guards | `app/extract.py` |
| RAG over `faq.md` (TF-IDF retrieval, grounded answer) | `app/rag.py` |
| Mock data and scripted customers | `app/data.py` |

## Policy choices
- A slot is never given away on silence or confusion. It is **held**: reserved, technician not dispatched.
- Order of rules: safety, consent, availability, different day, unclear time, full slot.
- Waiting-list customers are booked only after they press 1.
- Burning smell, do-not-call and not-home are also checked by keywords, so a model mistake cannot hide them.

## Test case results
| # | Behaviour | What the system does |
|---|---|---|
| 1 | Presses 7 | Says invalid, replays menu; second time holds slot, human ticket |
| 2 | No answer | Retries once; holds slot, human ticket |
| 3 | Presses 1, then "will not be home" | Later statement wins: hold, human ticket |
| 4 | "After lunch, maybe" | Marked vague: hold, human confirms exact time |
| 5 | Asks for a full slot | Says it is full, lists open slots, moves to the accepted one; old slot goes to waiting list |
| 6 | Burning smell | Safety advice, urgent ticket, no dispatch until a person calls |
| 7 | "How much will the repair cost?" | Not in FAQ: says so, human ticket; visit stays confirmed |
| 8 | "Do not call me again" | Sets `do_not_call`, hold, human follows up without automated calls |

## Limits
- Telephony and speech-to-text are simulated; replies are typed text.
- The offline extractor covers only simple phrasing.
- The `do_not_call` flag is saved but not reloaded from the database on the next run.
- The human handoff is a ticket queue; the graph does not pause for a person.
