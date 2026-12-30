# Flow diagram

```mermaid
flowchart TD
    S([Start]) --> C[Calling agent]
    C -->|key 1 or 3| D[Detail agent + FAQ RAG]
    C -->|no answer / wrong key twice| H[Human handoff]
    C -->|key 2| R[Save record]
    D -->|urgent, unclear, unknown question,<br>do not call, not home| H
    D -->|clear| R
    H --> R
    R -->|more customers| C
    R -->|queue empty| X[Decision agent:<br>free, move, hold, fill from waiting list]
    X --> E([Schedule + human queue + reasons])
```
