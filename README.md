# Workspace Studio

A tool-using workspace agent with a review dashboard. It reads Google Sheets, searches Gmail, checks Calendar availability and proposes Gmail drafts and calendar events. Every write requires an action-specific human decision.

## Architecture

```mermaid
flowchart LR
  UI[React + Tailwind] --> API[FastAPI]
  API --> G[LangGraph]
  G --> R[Google read tools]
  R --> P[Proposals]
  P --> S[(SQLite)]
  S --> UI
  UI --> A[Approval validation]
  A --> W[Google write tools]
  A --> S
```

See [architecture](ARCHITECTURE.md) and [threat model](THREAT_MODEL.md).

## Features

- Natural-language planning with a configurable OpenAI-compatible LLM endpoint
- Deterministic mock mode for local demonstrations
- Sheets, Gmail and Calendar adapters
- Action review, rejection, expiring approvals and replay protection
- Execution timeline, tool activity, workspace results and audit log
- SQLite checkpoints and persistent action records

## Stack

Python, FastAPI, LangGraph, Pydantic, Google APIs, React, Tailwind and Vite.

## Local installation

Use Python 3.12 and Node.js 22 or newer.

```sh
python -m venv .venv
# Activate the environment for your shell
pip install -r requirements.txt
cd frontend
npm ci
npm run build
cd ..
uvicorn backend.main:app --reload
```

Open http://127.0.0.1:8000. The default mode is mock. Enter the prefilled instruction, review the proposed actions, then approve or reject each one.

For development run `npm run dev` in frontend alongside the backend.

## Environment

Copy .env.example to .env and export its variables in your shell before starting. The application reads process environment variables. Docker Compose loads .env automatically.

| Variable | Purpose |
| --- | --- |
| WORKSPACE_MODE | mock or google |
| DATABASE_PATH | SQLite action and audit file |
| GRAPH_DATABASE_PATH | SQLite graph checkpoint file |
| APP_API_KEY | Bearer key required for live mode |
| LLM_API_KEY | Provider key for live planning |
| LLM_BASE_URL | OpenAI-compatible API base |
| LLM_MODEL | Provider model identifier |
| GOOGLE_CLIENT_FILE | OAuth desktop client JSON path |
| GOOGLE_TOKEN_FILE | Authorized user token JSON path |

## Google OAuth

1. Create a Google Cloud project and enable Sheets, Gmail and Calendar APIs.
2. Configure the OAuth consent screen and add your account as a test user if applicable.
3. Create a Desktop OAuth client and download its JSON outside the repository.
4. Set GOOGLE_CLIENT_FILE and GOOGLE_TOKEN_FILE to private paths. Run `python -m backend.oauth` locally and complete consent.
5. Set WORKSPACE_MODE=google, a strong APP_API_KEY, LLM_API_KEY and the provider settings. Enter the app key in the dashboard. Supply a spreadsheet ID and range in your instruction.

Scopes include read-only Sheets, Gmail read and compose, Calendar free/busy and event creation. Google compose scope also permits sending at the provider level, but this application exposes no send tool. Google credentials remain server-side.

## Example instructions

- Check the project tracking sheet and draft reminders for overdue tasks.
- Search Gmail for project review conversations.
- Check my calendar next Monday from 09:00 to 10:00 UTC and propose a review meeting.

For live requests include the spreadsheet ID, range, timezone and intended recipients when relevant. The provider receives bounded workspace observations to prepare proposals. Review them before enabling a third-party provider.

## Docker and deployment

```sh
cp .env.example .env
docker compose up --build
```

Open http://127.0.0.1:8000. The included render.yaml deploys mock mode with a persistent disk. Configure secrets through the host secret manager. Live deployments also need a private OAuth token file mounted on the server. A Vercel frontend can host the built frontend with a same-origin /api reverse proxy to the backend. Keep the SQLite backend on a persistent host.

## Tests

```sh
pytest -q
cd frontend
npm run build
```

Tests cover tool validation, injection-shaped data, approval lifecycle, rejection, expiration, replay, simulated API failure and HTTP workflow. Live Google calls require your own OAuth credentials and are not exercised by the automated suite.

## Security

Use TLS and restrict access in live deployments. Never commit credentials. The application is designed for a single trusted operator. Shared API keys do not provide per-user authorization. See [THREAT_MODEL.md](THREAT_MODEL.md) for limitations and retention considerations.

## Screenshots and demo

See [dashboard](docs/dashboard.png) and the [two-minute recording script](docs/demo-script.md). A hosted demo video link can be added after recording.

## Known limitations

Live Google OAuth and provider access require external credentials. Mock planning uses keyword rules. The live planner depends on model quality and user-supplied context. Calendar availability is checked for the primary calendar. SQLite and shared-key authentication are intended for a single instance. Failed or interrupted external writes require reconciliation before retrying.