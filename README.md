# JobAutomater

JobAutomater is an AI-assisted job search product. It collects openings from the sources you configure, scores them against your CV, drafts tailored application documents, and **never submits until you approve**.

## What it does

1. **Collect** — RSS, REST APIs, IMAP (including LinkedIn job alerts), career pages, Playwright site scrapes, and Telegram.
2. **Normalize & match** — Deduplicate listings and score fit against your indexed CV (skills, experience, location, salary, culture).
3. **Generate** — Produce a tailored CV and cover letter grounded in your uploaded content.
4. **Approve & apply** — Review traces, approve, then submit (ATS APIs or Playwright). Auto-submit without approval is blocked.
5. **Follow-up** — Classify recruiter email, track pipeline stages, and show analytics.

## Stack

| Layer | Path | Tech |
|-------|------|------|
| API | `api/` | Hono, Drizzle ORM, BullMQ, PostgreSQL |
| Web | `web/` | Next.js 16, shadcn/ui (`new-york` / `neutral`) |
| Workers | `workers/` | Celery, LangGraph, Playwright |
| Infra | `docker-compose.yml` | Postgres (pgvector), Redis, MinIO |

Queue payloads between API and workers are defined in `contracts/queue-payloads.schema.json`.

## Run locally

**Prerequisites:** Node 20+, Python 3.12+, Docker. Either run everything with one script (`./dev.sh` or `./scripts/dev-all.sh`) or run each long-lived process in its own terminal from the repo root.

If `docker` says permission denied, your user is not in the `docker` group. Use `sudo docker compose ...` for the commands below, or add yourself with `sudo usermod -aG docker "$USER"` and log in again.

Postgres, Redis, and MinIO must be the containers from this compose file. Stop any other process already listening on `5432`, `6379`, `9000`, or `9001` before `docker compose up`.

### All-in-one (optional)

After `cp .env.example .env`, install `api/` and `web/` deps, and create `workers/.venv` with `pip install -e ".[voice]"` (see steps 2–4 below):

```bash
./dev.sh
# If docker needs sudo: COMPOSE_CMD="sudo docker compose" ./dev.sh
```

Ctrl+C stops API, Web, Celery, and voice gateway; Docker containers keep running (`docker compose down` to stop them). Flags: `--no-migrate`, `--no-voice`, `--attach-docker`, `--help`.

### 1. Environment and containers

```bash
cp .env.example .env
docker compose up -d
docker compose ps
```

| Service | Address |
|---------|---------|
| Postgres | `postgresql://jobautomater:jobautomater@127.0.0.1:5432/jobautomater` |
| Redis | `redis://127.0.0.1:6379` |
| MinIO API | `http://127.0.0.1:9000` (`minioadmin` / `minioadmin`) |
| MinIO console | `http://127.0.0.1:9001` |

The object store image is `pgsty/silo` (MinIO-compatible). `minio/minio` is no longer on Docker Hub.

Prefer `127.0.0.1` over `localhost` on Windows. If a local Postgres already owns port 5432, set `POSTGRES_PORT` in `.env` (used by `docker-compose.yml`) and point `DATABASE_URL` at the same host port. On Windows, Hyper-V often reserves 5433–5532 — use `15432` instead.

Stop the containers with `docker compose down`. That keeps the data volumes. `docker compose down -v` deletes them.

### 2. API

Default `http://localhost:4001`.

```bash
cd api
npm install
npm run db:migrate
npm run dev
```

Check: `curl http://127.0.0.1:4001/health`

### 3. Web

Default `http://localhost:3000`.

```bash
cd web
npm install
npm run dev
```

### 4. Workers

Celery needs Redis from step 1. Install the `voice` extra in the same virtualenv so the gateway can share it.

```bash
cd workers
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[voice]"
celery -A celery_app worker -l info
```

On Windows the worker uses `--pool=solo`. After adding Playwright sources, run `python -m playwright install chromium` once. The `dev` extra (`pip install -e ".[dev]"`) is only needed to run pytest.

Check: `celery -A celery_app inspect ping`

### 5. Voice gateway

Default `http://127.0.0.1:8765`, WebSocket `ws://127.0.0.1:8765/ws`. Uses the workers virtualenv. The Piper voice is `workers/voices/en_US-lessac-low.onnx`. Set `GOOGLE_API_KEY`, `QROK_API_KEY` or `GROQ_API_KEY`, `OPENROUTER_API_KEY`, or `OPENAI_API_KEY` in `.env` before expecting live interview replies. The first spoken turn downloads the `tiny.en` Whisper model.

```bash
cd workers
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m voice_gateway
```

Check: `curl http://127.0.0.1:8765/health`

## Configuration

Copy `.env.example` to `.env`. Required for local run: `DATABASE_URL`, `JWT_SECRET` (≥32 chars), Redis, and MinIO/S3 keys. Optional:

- OAuth: `OAUTH_GOOGLE_*`, `OAUTH_GITHUB_*`, `OAUTH_LINKEDIN_*`. For **Connect Gmail**, enable the Gmail API on that Google Cloud project and add `{API_PUBLIC_URL}/api/v1/auth/gmail/callback` as a redirect URI.
- LLM: `GOOGLE_API_KEY`, `QROK_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY` (server-side only). Free providers are tried first; OpenAI is the paid fallback.
- Apply: `GREENHOUSE_JOB_BOARD_API_KEY`, `LEVER_API_KEY`; keep `SUBMIT_DRY_RUN=true` until you intend live submits
- `SENTRY_DSN` for API error reporting

Never put secrets in `NEXT_PUBLIC_*` variables.

## Repository layout

```
api/          HTTP API, auth, jobs, applications, analytics
web/          Dashboard, settings, document review, landing
workers/      Collectors, LangGraph agents, Celery tasks
contracts/    Shared queue JSON schemas
docs/         Product specs and runbooks
.github/      CI and issue templates
```

## Tests & CI

```bash
cd api && npm run typecheck && npm test
cd web && npm run typecheck
cd workers && python -m pytest -q
```

GitHub Actions runs those three jobs on `main` (see `.github/workflows/ci.yml`).

## Product docs

| Doc | Path |
|-----|------|
| Requirements | `docs/PRD.md` |
| Technical design | `docs/TRD.md` |
| App flow | `docs/AppFlow.md` |
| Database | `docs/Backend_Schema.md` |
| UI | `docs/UIUX_Design.md` |
| Ops | `docs/runbooks/` |

## Coding agents (Cursor)

Local only (gitignored): `agents/` and `.cursor/rules|skills/` for agent entry, skills, and hard gates. Not in the remote repo for now.
