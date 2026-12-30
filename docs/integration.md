# Integration design

```mermaid
flowchart LR
    B[Booking platform] -->|GET /visits?date=<br>GET /waitlist| W[Agent service<br>LangGraph]
    B -->|webhook visit.changed| W
    W -->|start call| T[Telephony<br>Twilio / Exotel]
    T -->|webhooks: status, keypress, speech| W
    W <--> L[LLM + FAQ index]
    W --> P[(PostgreSQL)]
    W --> M[(MongoDB)]
    W -->|PATCH /visits/id<br>PUT /schedule/date| B
    W -->|POST /tickets| H[Human agent desk]
```

**APIs**
| Call | Use |
|---|---|
| `GET /visits?date=`, `GET /waitlist` | Nightly load |
| `PATCH /visits/{id}` | Status: confirmed, hold, cancelled, rescheduled |
| `PUT /schedule/{date}` | Publish the technician plan |
| `POST /tickets` | Human handoff with priority and reason |

**Webhooks**
- `POST /hooks/telephony`: call status, keypress, transcript. Verify the signature; dedupe on `(call_id, event_type, sequence)`.
- `POST /hooks/booking`: customer changed or cancelled in the app. This overrides the call result.

**Tables:** `customers` (with `do_not_call`), `technicians`, `visits`, `waiting_list`, `call_responses`, `schedule`. Production adds `outbox` (pending updates to the platform) and `webhook_events` (dedupe).

**Failure handling**
| Failure | Action |
|---|---|
| No answer | Retry once (production: after 30 min), then human; slot stays on hold |
| Telephony down | Retry with backoff; after the cut-off time, give the call list to a human |
| LLM error or invalid output | Human ticket; keyword safety checks still run |
| Booking API down | Keep in `outbox`, retry with an idempotency key |
| Two writers want one slot | Unique constraint rejects the second; re-plan or ticket |
| Duplicate or late webhook | Ignore by event key |
| Service restarts mid-run | Production: LangGraph Postgres checkpointer resumes the run |
| Urgent ticket not picked up | Page a supervisor after 5 minutes |

**Privacy and consent:** check `do_not_call` before every dial, call within permitted hours, mask phone numbers in logs and traces.
