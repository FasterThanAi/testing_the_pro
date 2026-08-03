# Credentials & API keys checklist

Everything you need to gather by hand across the 10 phases, in the order
you'll actually need them. Variable names match `.env.example`. Nothing here
is required to run Phase 0 — the defaults in `docker-compose.yml` are enough
to boot locally.

## Needed to start Phase 1 (auth + database)

| What | Env var(s) | Where to get it | Notes |
| --- | --- | --- | --- |
| Postgres connection | `DB_URL` | Self-hosted (docker-compose, already set) or a managed provider (Supabase, AWS RDS) | Build Bible recommends **Supabase** for the pilot — it bundles Postgres + Auth + Storage + pgvector into one dashboard. Create a project, copy the connection string. |
| JWT signing secret | `JWT_SECRET` | Generate yourself: `openssl rand -hex 32` | Not an external credential — just don't reuse it anywhere else. |
| (Optional) Managed auth | `CLERK_SECRET_KEY` / `CLERK_PUBLISHABLE_KEY` **or** `SUPABASE_URL` / `SUPABASE_SERVICE_ROLE_KEY` / `SUPABASE_ANON_KEY` | clerk.com or supabase.com dashboard | Only if you choose managed auth instead of the self-rolled JWT the roadmap defaults to. Pick one path, not both. |

## Needed to start Phase 2 (content upload)

| What | Env var(s) | Where to get it | Notes |
| --- | --- | --- | --- |
| Object storage bucket | `S3_BUCKET`, `S3_REGION`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` | AWS S3 console (IAM user with S3 read/write scoped to one bucket) or Cloudflare R2 dashboard | R2 is cheaper for egress-heavy video streaming. If using R2, also set `S3_ENDPOINT_URL` and `S3_PROVIDER=r2`. Scope the IAM policy to just this bucket — don't use root/admin keys. |

## Needed to start Phase 3 (ingestion — transcription)

| What | Env var(s) | Where to get it | Notes |
| --- | --- | --- | --- |
| Whisper transcription | `OPENAI_API_KEY_WHISPER` (or reuse `OPENAI_API_KEY`) | platform.openai.com → API keys | Only if `WHISPER_MODE=api`. If you self-host `faster-whisper` instead, no key is needed but you need a worker with enough CPU/GPU — budget that infra cost instead. |
| ffmpeg, Tesseract OCR | none — installed in the backend Docker image already | n/a | No credential; just confirm your deploy target has them (already handled in `backend/Dockerfile`). |

## Needed to start Phase 4 (RAG + LLM answers)

| What | Env var(s) | Where to get it | Notes |
| --- | --- | --- | --- |
| LLM provider key | `ANTHROPIC_API_KEY` and/or `OPENAI_API_KEY` | console.anthropic.com or platform.openai.com | The roadmap says: put model names in config, not code. Decide your provider(s) now. |
| Model names | `SCENARIO_MODEL`, `MENTOR_MODEL`, `EVAL_MODEL`, `ASSESSMENT_MODEL`, `EMBEDDING_MODEL` | Your provider's model list | Not a secret — just a config decision. Re-check pricing/capability before the pilot; this category moves fast. |

## Needed before Phase 8 (analytics, cost control, notifications)

| What | Env var(s) | Where to get it | Notes |
| --- | --- | --- | --- |
| LLM observability | `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST` (or `HELICONE_API_KEY`) | langfuse.com or helicone.ai | Pick one. Needed for per-org cost tracing and the cache-hit dashboard. |
| Transactional email | `EMAIL_PROVIDER`, `EMAIL_API_KEY`, `EMAIL_FROM_ADDRESS` | SendGrid, Postmark, AWS SES, or Resend | For assignment/due-date/result notifications. A verified sending domain (SPF/DKIM) is part of setup, not just the API key. |

## Needed before Phase 9 (production hardening)

| What | Env var(s) | Where to get it | Notes |
| --- | --- | --- | --- |
| Error tracking | `SENTRY_DSN` | sentry.io project settings | |
| Secrets manager | (no single env var — replaces the `.env` file itself) | AWS Secrets Manager, HashiCorp Vault, or your host's built-in secrets store | `.env` files are fine for local dev only; production must not read secrets from a file on disk. |
| Deploy/hosting tokens | e.g. `VERCEL_TOKEN` (frontend), `RENDER_API_KEY` / `RAILWAY_TOKEN` (backend) | Vercel / Render / Railway / AWS dashboards | Only needed for CI/CD wiring, not local dev. |
| CI secrets | GitHub repo → Settings → Secrets and variables → Actions | GitHub | Store all of the above there for the GitHub Actions pipeline, not in the repo. |
| SSL / domain | Your domain registrar + host's managed TLS (Vercel/Render handle this automatically) | — | Needed once you have a real domain for the pilot. |

## Explicitly NOT credentials you need

- **Voice/TTS (Phase 10):** gated on pilot feedback — don't provision a TTS provider key until trainees ask for it.
- **Docker, Node, Python, PostgreSQL, Redis, ffmpeg, Tesseract:** all local/open-source tooling, no account needed.

## Practical order to actually go acquire these

1. Postgres (Supabase project) + generate `JWT_SECRET` — unblocks Phase 1.
2. S3 bucket or R2 + IAM keys — unblocks Phase 2.
3. Anthropic and/or OpenAI API key + decide model names — unblocks Phase 4 (and Whisper key if using the API route, for Phase 3).
4. Everything else (Langfuse, email provider, Sentry, secrets manager, hosting tokens) can wait until Phase 8/9 — no need to gather them now.
