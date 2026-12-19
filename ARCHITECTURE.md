# Architecture

```mermaid
flowchart TD
  UI[React dashboard] --> API[FastAPI]
  API --> G[LangGraph intent / plan / selection]
  G --> R[Read-only tools]
  R --> P[Action proposals]
  P --> DB[(SQLite actions and audit)]
  G --> CP[(Graph checkpoints)]
  DB --> UI
  UI --> A[Explicit action decision]
  A --> V[Validate token and stored parameters]
  V --> W[Approved write]
  R --> Google[Google APIs or mock adapter]
  W --> Google
  V --> DB
```

The graph plans reads and proposes actions. The approval boundary lives in the API and store. A write consumes a short-lived token in a database transaction before calling the adapter. The browser never supplies replacement parameters during execution.

## Modules

- `backend` exposes HTTP endpoints and local OAuth setup.
- `agent` contains the conditional graph and provider adapter.
- `tools` contains Google and mock adapters.
- `security` contains schemas, action state and audit persistence.
- `frontend` contains the dashboard.
- `tests` covers validation, security and API workflow.

## Persistence

SQLite stores actions, audit records and graph checkpoints. The Store interface isolates persistence operations for a future PostgreSQL implementation. PostgreSQL support requires a new store and LangGraph PostgreSQL checkpointer. Run one application instance with the provided SQLite deployment.

## Failure handling

External failures consume the approval and mark the action failed. An interrupted execution can remain in executing state. Check Google before proposing a replacement to avoid duplicates.