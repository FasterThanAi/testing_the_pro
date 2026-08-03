# Rusborn Training Platform

AI corporate training platform for manufacturing. Multi-tenant SaaS —
companies upload SOPs/videos, the system trains and certifies engineers
against that content. Build plan: `Build-Bible-v2-Complete-Roadmap.md` in the
project root (one folder up from here). This is the **Phase 0** scaffold:
no auth, no features — just a working skeleton for every later phase to build on.

## Structure

```
/frontend   Next.js 14 (App Router) + TypeScript + Tailwind + shadcn/ui
/backend    FastAPI + SQLAlchemy + Alembic + Celery
/infra      (reserved for later phases — Terraform/deploy configs)
docker-compose.yml   postgres (pgvector) + redis + backend + worker + frontend
```

## Prerequisites

- Docker + Docker Compose
- Copy `.env.example` to `.env` and fill in whatever you have so far — see
  `CREDENTIALS.md` for what each variable needs and which phase requires it.
  Phase 0 only needs the file to exist; the placeholder defaults in
  `docker-compose.yml` are enough to boot locally.

## Run it

```bash
cp .env.example .env
docker-compose up --build
```

- Backend health check: http://localhost:8000/health → `{"status": "ok"}`
- Frontend: http://localhost:3000
- Celery worker logs the `ping` task on startup calls; trigger it manually
  once inside the backend container:
  ```bash
  docker exec -it rusborn_backend python -c "from app.tasks import ping; print(ping.delay().get(timeout=5))"
  ```
  Expected output: `pong`

## Migrations

```bash
docker exec -it rusborn_backend alembic upgrade head
```

The baseline migration is intentionally empty. Phase 1 adds the first real
tables (`Organization`, `User`, `AuditLog`).

## Notes for whoever picks up the next phase

- Never hard-code model names — read `SCENARIO_MODEL` / `MENTOR_MODEL` /
  `EVAL_MODEL` / `ASSESSMENT_MODEL` / `EMBEDDING_MODEL` from `app/config.py`.
- Every table from Phase 1 onward carries `tenant_id` except `Organization`.
- One phase per build session. Paste the roadmap's architecture section and
  current file tree at the top of each session so the agent extends rather
  than rewrites.
