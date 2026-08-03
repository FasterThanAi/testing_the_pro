# Build Bible v2.0 · AI Corporate Training Platform for Manufacturing

**Complete Roadmap · 10 Phases · Paste-Ready Build Prompts · Function Reference · Video & Trainee Feature Specs**

> This supersedes Build Bible v1.0. It keeps every decision from v1 intact and fills the gaps that would have stopped the platform from actually working end-to-end. Build phases in order. Do not start a phase until the previous phase's acceptance test passes.

---

## 0 · What changed from v1.0, and why

v1.0 was a sound architecture with four real gaps. Each one would have surfaced mid-build as a "wait, how does this actually work?" moment.

| Gap in v1.0 | Consequence if left | Fix in v2.0 |
| --- | --- | --- |
| No employee lifecycle model. `User` existed, but nothing defined what happens when someone leaves. | Team would hard-delete users, destroying training history, analytics, and certificate verification. | **Phase 1** now specifies deactivate-not-delete, exit dates, seat release, and record retention. |
| Videos were ingested but never played back. No player, no deep-linking. | Phase 4 promises "clickable source citations (doc + page/timestamp)" — with no video player, the timestamp half is dead. | **Phase 4** now specifies signed streaming, a timestamp-seeking player, and generated captions. |
| No mechanism to assign a module to a trainee. `TrainingModule` existed; nothing connected it to a person. | The Mentor Agent cannot know "what task is assigned to this employee right now" — the personalisation the whole product is sold on. | **New Phase 5**: Modules, Learning Paths, Enrollment, Progress. |
| No content versioning. | When a client updates an SOP, old chunks stay in the vector index and the agent teaches obsolete procedure. This is a safety issue in manufacturing. | **Phase 2/3** now specify version + supersedes, and retrieval filters to current versions only. |

### Phase renumbering (v1 → v2)

| v1 Phase | v2 Phase |
| --- | --- |
| 0 Foundation | 0 Foundation |
| 1 Auth + Tenancy | 1 Auth, Tenancy + Employee Lifecycle |
| 2 Content Upload | 2 Content Upload + Versioning |
| 3 Ingestion | 3 Ingestion Pipeline |
| 4 RAG Search | 4 RAG Search + Video Playback |
| — | **5 Modules, Paths & Assignment (new)** |
| 5 Training Agents | 6 Training Agents |
| 6 Assessment + Cert | 7 Assessment + Certification |
| 7 Analytics + Cost | 8 Analytics + Cost Guardrails |
| 8 Hardening | 9 Production Hardening |
| — | **10 Voice / TTS (optional, post-pilot only)** |

**MVP stop line is now Phase 7.** Phases 0–7 give a complete, demo-able product for a paid pilot. Run the pilot. Then build 8–9 informed by what the pilot actually stressed. Phase 10 is explicitly gated on trainee feedback.

---

## 1 · Product thesis (unchanged from v1)

A multi-tenant SaaS platform that trains manufacturing and OEM engineers through AI-driven scenario simulation. A client company uploads its own SOP documents and training videos. The system transcribes, extracts, chunks and embeds that content. AI agents then use it to generate realistic factory scenarios, mentor the trainee, evaluate responses against a rubric, test, and certify.

**Buyer:** the manufacturing company (SME / OEM) — an HR lead or plant manager. Not students.

**Promise:** new hires productive in ~4 weeks instead of ~6 months; lower error and rework rates; measurable progress data for managers.

**Defensible position:** vertical (manufacturing operations), content-driven (each client brings their own SOPs), and rubric-anchored (auditable evaluation that survives procurement review).

### The core loop

```
Company uploads SOP / video
        |
        v
System processes it   (transcribe -> extract -> chunk -> embed -> version)
        |
        v
Content becomes searchable   (status: ready)
        |
        v
Admin builds modules + learning paths from that content
        |
        v
Admin assigns a path to a trainee   (enrollment)
        |
        v
Scenario Agent generates grounded task  ->  Trainee performs
        |
        v
Mentor Agent guides (with citations)  ->  Evaluation Agent scores (rubric)
        |
        v
Assessment (MCQ + scenario)  ->  Certificate + skill report
        |
        v
Manager sees analytics + ROI
```

Nothing works until content exists and is processed. That ordering drives the entire phase sequence.

---

## 2 · Target architecture

| Layer | Technology | Why |
| --- | --- | --- |
| Frontend | Next.js 14 (App Router) + TypeScript + Tailwind + shadcn/ui | SSR, fast to build, enterprise-clean UI |
| Backend | Python FastAPI | Best AI/ML ecosystem; async suits LLM and IO-bound work |
| Auth & tenancy | Clerk / Supabase Auth + org model (or self-rolled JWT) | Corporate buyers need org accounts and roles |
| Relational DB | PostgreSQL (Supabase or AWS RDS) | Integrity for users, modules, attempts, scores |
| Vector DB | pgvector (start) → Qdrant (at scale) | RAG over SOPs without running a second system early |
| Object storage | AWS S3 / Cloudflare R2 | SOP docs, videos, captions, certificates |
| Media processing | ffmpeg | Audio extraction, transcode to streamable MP4/HLS |
| Transcription | OpenAI Whisper (API or self-hosted `faster-whisper`) | Video → timestamped text |
| Doc extraction | PyMuPDF, python-docx, Tesseract (OCR fallback) | Real factory SOPs are often scanned |
| Job queue | Celery + Redis | Transcription and embedding must run off the request path |
| Agent orchestration | LangGraph | Stateful multi-agent workflow with shared session state |
| LLM | Tiered: cheap model for mentor/eval, strong model for scenario/assessment | Cost tiering protects margin |
| Hosting | Vercel (FE) + Render/Railway/AWS ECS (BE) + managed Redis | Low ops overhead early |
| Observability | Langfuse / Helicone + Sentry | Per-org LLM cost tracing; error tracking |

### Two decisions to lock before Phase 0

**1. Supabase vs. self-assembled AWS.** Supabase bundles Postgres + Auth + Storage + pgvector into one managed service, collapsing much of Phases 1–3. For a small team racing to a pilot, take Supabase. Move to raw AWS only when a client's security team demands it.

**2. Model selection.** v1.0 named specific model versions. Do not hard-code model names in business logic. Put them in config (`SCENARIO_MODEL`, `MENTOR_MODEL`, `EVAL_MODEL`, `ASSESSMENT_MODEL`, `EMBEDDING_MODEL`) so you can re-benchmark and swap without a code change. Price and capability in this category move every few months; a model choice made today should be re-checked before the pilot.

---

## 3 · Complete data model

Every table, every field that matters. `tenant_id` is on every table below except `Organization`. Every query is filtered by it.

### Identity & tenancy

**`Organization`** — one client company.
`id`, `name`, `slug`, `logo_s3_key`, `industry`, `seat_limit`, `plan`, `is_active`, `created_at`

**`User`** — one human. Admins and trainees share this table.
`id`, `tenant_id`, `email` (unique per tenant), `password_hash`, `full_name`, `gender` (`male`/`female`/`other`/`unspecified` — used for pronouns in agent prompts, never required), `role` (`ADMIN` | `TRAINEE`), `employee_code`, `department`, `job_title`, `date_of_joining`, `date_of_exit`, `status` (`active` | `inactive` | `suspended`), `created_at`, `deactivated_by`, `deactivated_reason`

> `status` is the lifecycle switch, not deletion. See §4.

### Content

**`ContentItem`** — one uploaded file.
`id`, `tenant_id`, `title`, `type` (`pdf` | `docx` | `video`), `s3_key`, `mime_type`, `size_bytes`, `duration_seconds` (video only), `page_count` (docs only), `status` (`uploaded` | `processing` | `ready` | `failed` | `archived`), `error_message`, `version` (int, default 1), `supersedes_id` (FK → previous version), `language`, `uploaded_by`, `created_at`, `processed_at`

**`ContentChunk`** — a retrievable slice of content. This is what RAG searches.
`id`, `tenant_id`, `content_id`, `chunk_index`, `text`, `embedding` (`vector(N)`), `token_count`, `page_number` (docs), `start_time_sec` / `end_time_sec` (video), `is_current` (bool — false when superseded), `created_at`

**`TranscriptSegment`** — raw Whisper output for video, kept separately from chunks.
`id`, `tenant_id`, `content_id`, `segment_index`, `start_time_sec`, `end_time_sec`, `text`, `confidence`

> Why both? Chunks are ~500 tokens for retrieval quality. Segments are a few seconds each for caption display and precise seeking. Different jobs, different granularity.

**`MediaAsset`** — derived files from one ContentItem.
`id`, `tenant_id`, `content_id`, `kind` (`audio_wav` | `transcode_720p` | `captions_vtt` | `thumbnail`), `s3_key`, `created_at`

### Training structure

**`TrainingModule`** — a unit of training.
`id`, `tenant_id`, `title`, `description`, `role_track` (e.g. `production_engineer`), `objectives_json` (list of learning objectives), `source_content_ids` (array — which uploaded content grounds this module), `rubric_id`, `estimated_minutes`, `order_index`, `is_published`, `created_by`

**`Rubric`** — the scoring contract. Never free-form.
`id`, `tenant_id`, `module_id`, `criteria_json` (`[{name, weight, max_score, descriptors: {5: "...", 3: "...", 1: "..."}}]`), `pass_threshold`, `version`, `authored_by`

**`LearningPath`** — an ordered set of modules for a role.
`id`, `tenant_id`, `name`, `role_track`, `module_order` (array of module ids), `is_published`

**`Enrollment`** — links a trainee to a path. This is the assignment record.
`id`, `tenant_id`, `user_id`, `learning_path_id`, `assigned_by`, `assigned_at`, `due_date`, `status` (`active` | `completed` | `cancelled`), `cancelled_reason`

**`ModuleProgress`** — per trainee, per module.
`id`, `tenant_id`, `user_id`, `module_id`, `enrollment_id`, `status` (`not_started` | `in_progress` | `completed` | `failed`), `best_score`, `attempt_count`, `started_at`, `completed_at`, `time_spent_seconds`

### Training runtime

**`TrainingSession`** — one sitting of one module.
`id`, `tenant_id`, `user_id`, `module_id`, `state_json` (LangGraph shared state), `status` (`active` | `paused` | `completed` | `abandoned`), `turn_count`, `started_at`, `last_active_at`, `ended_at`

**`SessionTurn`** — one scenario/response/evaluation cycle.
`id`, `session_id`, `turn_index`, `scenario_text`, `scenario_sources_json` (citations), `trainee_response`, `evaluation_json` (per-criterion scores + feedback), `score`, `responded_at`, `evaluated_at`

**`MentorMessage`** — the mentor chat log.
`id`, `session_id`, `role` (`trainee` | `mentor`), `content`, `citations_json`, `created_at`

### Assessment & credential

**`Assessment`** — the test definition for a module.
`id`, `tenant_id`, `module_id`, `question_set_json`, `time_limit_sec`, `pass_threshold`, `max_attempts`, `version`, `generated_at`

**`AssessmentAttempt`**
`id`, `tenant_id`, `user_id`, `assessment_id`, `answers_json`, `per_question_scores_json`, `total_score`, `passed`, `started_at`, `submitted_at`, `graded_at`

**`Certificate`**
`id`, `tenant_id`, `user_id`, `module_id`, `attempt_id`, `verification_id` (public, unguessable), `s3_key`, `skill_report_json`, `issued_at`, `revoked_at`, `revoked_reason`

### Operations

**`LlmUsageLog`** — every model call.
`id`, `tenant_id`, `user_id`, `agent` (`scenario`|`mentor`|`eval`|`assessment`|`rag`), `model`, `prompt_tokens`, `completion_tokens`, `estimated_cost`, `latency_ms`, `cache_hit`, `created_at`

**`AuditLog`** — every admin action.
`id`, `tenant_id`, `actor_user_id`, `action`, `target_type`, `target_id`, `metadata_json`, `ip_address`, `created_at`

**`TraineeNote`** *(small trainee feature, cheap to build)*
`id`, `tenant_id`, `user_id`, `content_id`, `timestamp_sec` or `page_number`, `note_text`, `created_at`

---

## 4 · Employee lifecycle — leavers and joiners

This is the question that started the v2 rewrite. The rule is simple and non-negotiable.

### Never delete. Never reuse.

| Event | What the system does | What it must NOT do |
| --- | --- | --- |
| Employee resigns | Set `User.status = inactive`, set `date_of_exit`, revoke/blacklist their JWT, end any active `TrainingSession` with `status = abandoned`, mark `Enrollment.status = cancelled`, free one seat against `Organization.seat_limit`. | Delete the `User` row. Reuse the row for someone else. Delete their sessions, scores, or certificates. |
| New employee joins | Create a **new** `User` row. Create a **new** `Enrollment` on the appropriate `LearningPath`. Progress starts at zero. | Rename the leaver's row. Transfer the leaver's `ModuleProgress` or scores to the new person. |
| Certificate verification after exit | Still resolves. `Certificate` rows are permanent unless explicitly revoked. | Break because the user was deleted. |
| Analytics | Historical reports include former employees with an `inactive` flag. Active-headcount metrics exclude them. | Silently drop them, which would make past cohorts look smaller than they were. |

**Why this matters commercially.** Your Phase 8 analytics dashboard is the ROI story that closes the sale. It runs on retained history. And a certificate with a unique verification ID is worthless if the underlying record can be overwritten by a different human — that is the single fastest way to destroy the credibility of the credential you are trying to sell.

**Reassigning a leaver's unfinished work.** An admin may want the new hire to pick up the same training. That is a *new enrollment on the same learning path* — not a transfer. Two people, two records, two histories.

**Email reuse.** If the company reuses `production.engineer@client.com`, enforce uniqueness on `(tenant_id, email, status='active')` only, so a new active user can hold an email a deactivated user also has. Keep `employee_code` as the stable human identifier.

---

## 5 · Video features — complete specification

### The core fact to keep straight

An uploaded training video is consumed by the system as **timestamped text**. Whisper transcribes it, the transcript is chunked and embedded, and the agents read that text. The trainee's training experience is generated scenarios and mentor chat — not video playback.

The video is surfaced to a human in exactly two places:
1. As a **clickable citation** — "this answer came from *Machine Setup SOP v2*, 04:12" — which opens the player at that second.
2. In the **video library**, where a trainee can search inside videos and jump to matching moments.

### Explicit non-goal: never alter people in videos

If an employee who appears in a training video leaves the company, **nothing needs to be replaced**. The video documents a machine and a process, not a person. Face-swapping or voice-cloning a former employee is technically possible and is a hard no:

- It creates a likeness-and-consent problem with a person who no longer has a relationship with the company.
- "We synthetically alter video of our staff" is a line that ends an enterprise security review.
- It solves a problem that does not exist.

The only real trigger for re-recording a training video is a **process change**, which is handled by content versioning (§5.4), not by staffing changes.

The one legitimate cleanup: if a presenter self-identifies on camera ("Hi, I'm Ramesh…"), that sentence sits in the transcript and could surface in a mentor answer. Fix at the text layer — edit the transcript segment and re-embed the affected chunk. Build an admin "edit transcript" affordance; it is a small feature and it also fixes Whisper's mistakes on Indian factory-floor audio, which will be frequent.

### 5.1 Upload

- **Multipart presigned S3 upload** directly from the browser. Training videos are 200 MB – 2 GB; they must never pass through the API server.
- Client-side validation: container (`mp4`, `mov`, `mkv`), max size, max duration.
- Resumable upload with progress bar and cancel.
- On completion, register the `ContentItem` and enqueue `process_content(id)`.

### 5.2 Processing

1. Download from S3 to worker temp storage.
2. `ffmpeg` → extract mono 16 kHz WAV (Whisper's preferred input; also much smaller than the source).
3. `ffmpeg` → transcode a 720p H.264 streamable copy with `faststart` so the browser can seek without downloading the whole file. Store as `MediaAsset(kind='transcode_720p')`.
4. `ffmpeg` → extract a thumbnail at 10% duration.
5. Whisper → transcript **with segment timestamps**. Write `TranscriptSegment` rows.
6. Generate a **WebVTT caption file** from the segments. Store as `MediaAsset(kind='captions_vtt')`.
7. Chunk the transcript into ~500-token overlapping chunks, carrying `start_time_sec` / `end_time_sec` from the segments they span.
8. Embed and bulk-insert `ContentChunk` rows.
9. Set `ContentItem.status = ready`, `duration_seconds`, `processed_at`.

Every step wrapped in try/except with the failure reason written to `error_message` and surfaced in the admin UI. A 90-minute video that fails at step 5 must not leave the item stuck on `processing` forever — set a task timeout and a stuck-job sweeper.

### 5.3 Playback

- **Signed, short-lived streaming URLs** (5–15 min TTL). Client SOPs are proprietary; a permanent public S3 URL is a data leak and a procurement failure.
- Player supports `?t=` deep-linking — arriving from a citation seeks straight to the cited second.
- Caption track loaded from the generated VTT, on by default. **This gives you accessibility compliance for free** from transcription work you are already doing — worth saying out loud in a sales conversation.
- Transcript panel beside the player: clicking any line seeks the video; the current line highlights as it plays.
- "Search inside this video" — query the transcript, get a list of matching moments with timestamps.

### 5.4 Versioning — the safety-critical part

When a client updates an SOP or re-records a procedure video:

1. Upload the new file as a new `ContentItem` with `supersedes_id` pointing at the old one and `version = old.version + 1`.
2. On successful processing, set the old item's `status = archived` and its chunks' `is_current = false`.
3. **Retrieval filters on `is_current = true`.** The agents can no longer teach the obsolete procedure.
4. Old chunks are retained, not deleted — you need them to answer "what did we train Priya on in March?" during an audit.
5. Certificates issued against the old version record the content version they were earned under.

In manufacturing, an agent confidently teaching a superseded machine procedure is not an embarrassment — it is a safety incident. Do not skip this.

---

## 6 · Trainee features — complete specification

Everything the engineer being trained actually touches.

| Feature | What it does | Built in |
| --- | --- | --- |
| Login + profile | Email/password, name, department, role track. Sees only their own org. | Phase 1 |
| Trainee dashboard | Assigned learning path, progress bar, next action, due dates, recent scores. The landing screen. | Phase 5 |
| Module overview | Objectives, estimated time, source materials, attempt history, start/resume button. | Phase 5 |
| Training session | Scenario panel, response input, mentor chat sidebar, per-criterion evaluation feedback. The core experience. | Phase 6 |
| Resume session | Close the laptop mid-task, come back, continue from the same state. Sessions are long; this is not optional. | Phase 6 |
| Mentor chat | Ask doubts mid-task. Answers grounded in company content, with clickable citations. | Phase 6 |
| Knowledge search | Ask anything about the company's SOPs outside a session. Answers cite doc page or video timestamp. | Phase 4 |
| Video library | Browse and search all ready video content. Search inside transcripts, jump to moments. | Phase 4 |
| Notes & bookmarks | Save a note against a page or a video timestamp; review before the assessment. Cheap, high perceived value. | Phase 5 |
| Assessment | Timed test, autosave every 15s, submit, no back-navigation after submit. | Phase 7 |
| Results & skill report | Total score, per-criterion strengths and gaps, exactly which modules or timestamps to revisit. | Phase 7 |
| Certificate | Downloadable PDF with unique verification ID; public verification page. | Phase 7 |
| Learning history | Every module, attempt, score, certificate — their own record. | Phase 8 |
| Notifications | New assignment, due date approaching, result available. Email first; in-app if time allows. | Phase 8 |
| Mobile-responsive | Trainees will open this on a phone on the shop floor. Session + video + knowledge search must work at 375px. | Phase 8 |

**Design note on the session UI.** The evaluation feedback is the product. Do not render it as a single number. Show each rubric criterion, the score, the written feedback, and a link to the source material that covers the gap. A trainee who sees "Material planning: 2/5 — you did not account for lead time; see *Purchase SOP* p.7" learns. A trainee who sees "62%" does not.

---

## 7 · The 10 phases

Each phase below is self-contained: goal, the functions it delivers and why, a paste-ready prompt for your coding agent, an acceptance test you run yourself, and the failure modes that actually bite.

**How to use the prompts.** One phase per session. At the top of every session also paste §2 (architecture) and the current file tree so the agent extends what exists instead of rewriting it. Run the acceptance test yourself before moving on.

---

### Phase 0 — Foundation

**Goal:** scaffolding only. No features. The acceptance test is that everything runs.

| Function | How | Why |
| --- | --- | --- |
| Monorepo + local dev | Docker Compose: postgres + redis; `/frontend`, `/backend`, `/infra` | One-command environment; no "works on my machine" |
| API server skeleton | FastAPI, `/health`, Pydantic settings from `.env`, CORS | Config from environment from day one, not hard-coded later |
| Web app shell | Next.js 14 App Router + Tailwind + shadcn/ui | Fast, clean, enterprise-appropriate UI |
| Migrations | Alembic with an empty baseline | Versioned schema evolution; never `create_all()` in production |

```
You are building an AI-powered corporate training platform for the manufacturing
industry (multi-tenant SaaS). Set up the project foundation ONLY. Do NOT build features.

STACK: Next.js 14 (App Router, TypeScript, Tailwind, shadcn/ui) frontend;
Python FastAPI backend; PostgreSQL via SQLAlchemy + Alembic; Redis + Celery
for async jobs. Monorepo: /frontend, /backend, /infra.

DELIVER:
1. Monorepo with the folder structure above and a root README explaining how to
   run each part.
2. FastAPI app with GET /health returning 200, Pydantic BaseSettings loading from
   .env, CORS configured for the frontend origin.
3. Next.js app with a landing page, Tailwind and shadcn/ui configured.
4. SQLAlchemy engine + session dependency; Alembic initialised with an empty
   baseline migration.
5. Celery app wired to Redis with one no-op example task and a worker entrypoint.
6. docker-compose.yml running postgres (with the pgvector image) + redis for local dev.
7. .env.example listing EVERY variable: DB_URL, REDIS_URL, JWT_SECRET, S3 keys and
   bucket, LLM API key, and model config vars SCENARIO_MODEL, MENTOR_MODEL,
   EVAL_MODEL, ASSESSMENT_MODEL, EMBEDDING_MODEL.
8. Structured JSON logging on the backend from the start.

ACCEPTANCE: `docker-compose up` starts postgres+redis; backend /health returns 200;
celery worker connects and runs the example task; frontend landing page renders.
No auth, no business logic yet.
```

**Acceptance test:** all four processes start with one command; `/health` returns 200; the example Celery task appears in worker logs.

**Failure mode:** using the plain `postgres` image and discovering in Phase 3 that pgvector is not installed. Use a pgvector-enabled image now.

---

### Phase 1 — Auth, Multi-Tenancy + Employee Lifecycle

**Goal:** every user belongs to an Organization. Two roles. Full joiner/leaver handling.

| Function | How | Why |
| --- | --- | --- |
| Authentication | JWT + bcrypt; signup creates org + first admin | Corporate accounts need org identity, not individual signups |
| Multi-tenancy | `tenant_id` on every table; a query-layer filter applied automatically | Client SOPs are proprietary — isolation is the whole trust proposition |
| Roles | FastAPI dependency guards (`require_admin`, `require_trainee`) | Managers manage; trainees train |
| Employee lifecycle | Deactivate with exit date; token revocation; seat release | Preserves training history, analytics and certificate integrity |
| Bulk import | CSV of employees → User rows | HR will not hand-create 40 accounts. This is the difference between a pilot starting in a day or in a month |
| Audit log | Every admin action recorded | Required for Phase 9 compliance; retrofitting it is painful |

```
Extend the platform with authentication, multi-tenancy, and full employee lifecycle
management. Every user belongs to an Organization (a manufacturing company).
Roles: ADMIN (HR / plant manager) and TRAINEE (engineer being trained).

DELIVER:
1. Models + Alembic migration:
   - Organization(id, name, slug, logo_s3_key, industry, seat_limit, plan, is_active,
     created_at)
   - User(id, tenant_id, email, password_hash, full_name, gender, role, employee_code,
     department, job_title, date_of_joining, date_of_exit, status, created_at,
     deactivated_by, deactivated_reason)
   - AuditLog(id, tenant_id, actor_user_id, action, target_type, target_id,
     metadata_json, ip_address, created_at)
   - status is an enum: active | inactive | suspended. gender is nullable and is an
     enum: male | female | other | unspecified.
   - Unique constraint on (tenant_id, email) WHERE status = 'active' only, so a
     deactivated user does not block email reuse.
   - Every future table must carry tenant_id. Add a documented base model class.
2. JWT auth in FastAPI: POST /auth/signup (creates org + first ADMIN), POST /auth/login,
   GET /auth/me. bcrypt hashing. Access + refresh tokens. A Redis-backed token
   denylist so deactivation takes effect immediately.
3. Role-based dependency guards: require_admin, require_trainee, require_active_user.
   An inactive user's token must be rejected even if unexpired.
4. Employee lifecycle endpoints (ADMIN only):
   - POST /employees                      create a trainee
   - GET  /employees                      list, filterable by status/department
   - PATCH /employees/{id}                edit profile
   - POST /employees/{id}/deactivate      body: {date_of_exit, reason}
        -> sets status=inactive, revokes tokens, frees a seat.
        -> MUST NOT delete the row or any related records.
   - POST /employees/{id}/reactivate      for a rehire
   - POST /employees/bulk-import          CSV upload -> creates users, returns a
        per-row success/error report
   Hard delete of a User must not exist as an endpoint at all.
5. Tenant isolation middleware: every data query is scoped to the caller's org via a
   row-level filter. Write a test that proves Org A cannot read Org B.
6. Audit logging on every admin mutation (create/edit/deactivate/import).
7. Frontend: signup, login, protected dashboard shell with role-aware navigation
   (ADMIN sees Content + Employees + Analytics; TRAINEE sees My Training).
   Admin Employees page: table with status badges, add employee, edit, deactivate
   with a confirmation dialog that states records are retained, and CSV import.

ACCEPTANCE: Two orgs register independently; an admin from Org A cannot see any data
from Org B. A TRAINEE cannot reach admin routes. Deactivating an employee immediately
invalidates their existing token, keeps their row and all related records, and frees a
seat. CSV import of 20 employees creates 20 users and reports any bad rows.
```

**Acceptance test:** deactivate a logged-in trainee from an admin session in another browser — their next request must 401 without needing a token expiry.

**Failure mode:** JWTs that stay valid until expiry after deactivation. A revoked employee holding a valid token for another 24 hours is a genuine security finding. The Redis denylist is not optional.

---

### Phase 2 — Content Upload + Versioning

**Goal:** intake only. Processing is Phase 3. Upload enqueues a placeholder job.

| Function | How | Why |
| --- | --- | --- |
| Direct-to-storage upload | Presigned S3 URLs, multipart for large video | 2 GB videos must not pass through the API server |
| Content registry | `ContentItem` with a status machine | Downstream agents only ever touch `ready` content |
| Versioning | `version` + `supersedes_id` | Updated SOPs must retire the old ones — safety-critical |
| Per-org key prefix | `s3://bucket/{tenant_id}/{content_id}/...` | Isolation at the storage layer, not just the DB |

```
Build content ingestion INTAKE only — processing comes in the next phase.
Admins upload company training material: SOP documents (PDF/DOCX) and training
videos (MP4/MOV/MKV).

DELIVER:
1. Model + migration: ContentItem(id, tenant_id, title, type[pdf|docx|video], s3_key,
   mime_type, size_bytes, duration_seconds, page_count, status[uploaded|processing|
   ready|failed|archived], error_message, version, supersedes_id, language,
   uploaded_by, created_at, processed_at).
2. Endpoints (ADMIN only, all tenant-scoped):
   - POST /content/upload-url        -> presigned single or multipart URL.
        Keys are s3://{bucket}/{tenant_id}/{content_id}/source.{ext}
   - POST /content/register          -> after upload completes, create the row with
        status=uploaded and enqueue process_content(content_id)
   - GET  /content                   -> list with filters (type, status, current only)
   - GET  /content/{id}
   - DELETE /content/{id}            -> soft delete only (status=archived)
   - POST /content/{id}/new-version  -> returns an upload URL for a replacement file;
        on register, the new item gets version = old.version + 1 and
        supersedes_id = old.id. The old item is NOT archived yet — that happens only
        when the new one finishes processing successfully in Phase 3.
3. Server-side validation: allowed MIME types, max size (configurable, default 2GB
   video / 50MB docs), reject executables and mismatched extensions.
4. Frontend admin Content page:
   - drag-and-drop upload with a real progress bar and cancel
   - resumable multipart upload for video
   - content table: title, type icon, size, duration, version, status badge, uploaded by
   - "Upload new version" action on each row, showing the version lineage
   - archive action with confirmation
5. Celery task placeholder process_content(content_id) that currently just logs —
   Phase 3 fills it in.

ACCEPTANCE: An admin uploads a 500MB MP4 and a PDF; both appear with status
"uploaded"; files land in S3 under the per-org prefix; the placeholder task fires.
Uploading a new version of the PDF creates a second row linked to the first.
Org A cannot list or fetch Org B content.
```

**Acceptance test:** upload a large video on a throttled connection; the progress bar must be accurate and cancel must actually abort the multipart upload.

**Failure mode:** routing uploads through FastAPI "just for now". It will silently work on a 5 MB test PDF and fall over on the client's first real 800 MB video. Do presigned uploads from the start.

---

### Phase 3 — Ingestion Pipeline

**Goal:** the upload → process → usable core. This is the hardest phase in the build. Budget 2–3× your estimate and write tests first.

| Function | How | Why |
| --- | --- | --- |
| Document extraction | PyMuPDF (PDF), python-docx, Tesseract OCR fallback | Real factory SOPs are frequently scans, not born-digital |
| Audio extraction | ffmpeg → 16 kHz mono WAV | Whisper's preferred input; a fraction of the source size |
| Streamable transcode | ffmpeg → 720p H.264 `+faststart` | Browser seeking without downloading the whole file |
| Transcription | Whisper with segment timestamps | Video becomes searchable, citable text |
| Captions | WebVTT generated from segments | Accessibility, free, from work already done |
| Chunking | ~500 tokens, 50 overlap, carrying page or time metadata | Retrieval granularity vs. cost; enables precise citations |
| Embedding | Batched embedding calls, bulk insert | Batching is materially cheaper than per-chunk calls |
| Version retirement | On success, archive the superseded item, set its chunks `is_current=false` | Agents stop teaching obsolete procedure |
| Failure surfacing | Status → `failed` with a human-readable reason | An admin must be able to tell "bad audio" from "unsupported file" |

```
Implement the async content processing pipeline. This is the core
"content uploaded -> system processes it -> becomes usable" flow.
Fill in the Celery task process_content(content_id).

DELIVER:
1. Models + migration:
   - ContentChunk(id, tenant_id, content_id, chunk_index, text, embedding vector(N),
     token_count, page_number, start_time_sec, end_time_sec, is_current, created_at)
     with an ivfflat/hnsw index on embedding and a btree index on
     (tenant_id, is_current).
   - TranscriptSegment(id, tenant_id, content_id, segment_index, start_time_sec,
     end_time_sec, text, confidence)
   - MediaAsset(id, tenant_id, content_id, kind[audio_wav|transcode_720p|
     captions_vtt|thumbnail], s3_key, created_at)
   - Enable the pgvector extension in the migration.

2. process_content(content_id) pipeline. Set status=processing at the start.
   PDF/DOCX branch:
     a. download from S3
     b. extract text with PyMuPDF / python-docx, preserving page numbers
     c. if a page yields < N characters, run Tesseract OCR on the rendered page
   VIDEO branch:
     a. download from S3
     b. ffmpeg -> 16kHz mono WAV  -> store as MediaAsset(audio_wav)
     c. ffmpeg -> 720p H.264 mp4 with -movflags +faststart -> MediaAsset(transcode_720p)
     d. ffmpeg -> thumbnail at 10% duration -> MediaAsset(thumbnail)
     e. Whisper transcription WITH segment timestamps -> TranscriptSegment rows
     f. generate a WebVTT file from the segments -> MediaAsset(captions_vtt)
     g. record duration_seconds on the ContentItem
   ALL types:
     h. chunk the text to ~500 tokens with 50 overlap. Each chunk carries
        page_number (docs) or start_time_sec/end_time_sec spanning the segments it
        covers (video).
     i. embed in batches, bulk-insert ContentChunk rows with is_current=true
     j. if this item has supersedes_id: set the superseded item status=archived and
        UPDATE its chunks SET is_current=false
     k. set status=ready, processed_at=now

3. Reliability requirements (do not skip):
   - Celery task time limit and soft time limit; a stuck job must fail, not hang
   - Retry with exponential backoff on transient errors (network, rate limit);
     do NOT retry on unsupported-format errors
   - Idempotent: re-running on the same content_id deletes prior chunks first so a
     retry cannot double-insert
   - Clean up temp files in a finally block — a worker that fills its disk on
     video 4 takes down every job after it
   - On any failure: status=failed, error_message set to a human-readable reason

4. Endpoints + frontend:
   - GET /content/{id}/status  -> status, progress stage, chunk count, error message
   - GET /content/{id}/transcript -> segments (admin)
   - PATCH /content/{id}/transcript/{segment_id} -> edit a transcript segment and
     re-embed the affected chunks. Whisper will mis-transcribe factory terminology
     and accented speech; admins need to correct it.
   - Frontend content table auto-refreshes; badge moves uploaded -> processing ->
     ready; show chunk count when ready and the failure reason when failed.

ACCEPTANCE: Upload a 20-minute MP4 -> status goes processing -> ready; a transcript
with timestamps exists; a WebVTT file exists in S3; chunks carry start/end times.
Upload a scanned PDF -> OCR produces text. Upload a corrupt file -> status=failed
with a readable reason and no orphaned temp files. Upload version 2 of an SOP ->
version 1 becomes archived and its chunks become is_current=false.
Re-running the task on the same content does not duplicate chunks.
```

**Acceptance test:** deliberately kill the worker mid-video and restart it. The item must end up either `ready` or `failed` — never stuck on `processing`.

**Failure modes that will actually happen:** worker disk filling with temp video files; a 90-minute video blowing the task time limit; Whisper mangling machine names and Indian-accented English (hence the transcript editor); re-runs double-inserting chunks.

---

### Phase 4 — RAG Search + Video Playback

**Goal:** grounded answers from the org's `ready`, `current` content — with citations that actually go somewhere.

| Function | How | Why |
| --- | --- | --- |
| Retrieval | Embed query → vector search filtered by `tenant_id`, `status=ready`, `is_current=true` | Never leak across tenants; never cite retired procedure |
| Grounded answering | Strict prompt: answer only from context, cite sources, decline if absent | Hallucinating an SOP in a factory is a safety failure |
| Citation resolution | Each citation carries content id + page or timestamp | Makes the answer verifiable, which is what earns trust |
| Video player | Signed URL, `?t=` seek, VTT captions, transcript panel | Delivers the "timestamp" half of the citation promise |
| Search inside video | Transcript search → list of moments | High-value trainee feature, nearly free once transcripts exist |

```
Build the RAG Search Agent and the video playback layer that its citations depend on.

DELIVER:
1. Retrieval service:
   - embed the query, vector-search ContentChunk filtered by tenant_id AND parent
     ContentItem.status='ready' AND is_current=true
   - return top-k with source metadata: content_id, title, type, page_number or
     start_time_sec
   - optional filter by content_id list (used later by module-scoped agents)
2. Answer endpoint POST /knowledge/ask:
   - pass retrieved chunks + question to the configured mentor-tier model with a
     strict system prompt: "Answer ONLY from the provided context. Cite the source
     for every claim. If the answer is not in the context, say it is not in the
     company's material and do not guess."
   - return {answer, citations:[{content_id, title, type, page_number,
     start_time_sec}]}
   - log the call to LlmUsageLog
3. Video serving:
   - GET /content/{id}/stream-url  -> short-lived signed URL (default 15 min TTL) for
     the 720p transcode. Never return a permanent or public URL.
   - GET /content/{id}/captions-url -> signed URL for the VTT
   - GET /content/{id}/transcript -> segments for the transcript panel
   - GET /content/{id}/search?q=  -> matching transcript segments with timestamps
4. Frontend:
   - Knowledge chat (admins and trainees): ask a question, get an answer with
     clickable citations
   - Clicking a document citation opens the PDF at that page
   - Clicking a video citation opens the player at that second
   - Video player page: HTML5 player, captions on by default, transcript panel where
     the active line highlights and clicking a line seeks, "search inside this video"
     box, and support for a ?t=SECONDS query param
   - Video library page: thumbnail grid of ready video content with duration and title

ACCEPTANCE: Ask something answerable from an uploaded SOP -> correct answer with a
citation. Click a video citation -> the player opens at the cited second with captions.
Ask something not in any content -> the model declines instead of inventing an answer.
Org A queries never return Org B chunks. Upload version 2 of a document -> answers now
cite v2 and never v1. A stream URL copied and used after its TTL is rejected.
```

**Acceptance test:** the decline case. Ask "what is our policy on remote work?" against content that only contains machine SOPs. If the model answers instead of declining, the prompt is not strict enough — fix it before Phase 6, because the Mentor Agent inherits this behaviour.

**Failure mode:** permanent public S3 URLs for video. It is the easy path and it hands a client's proprietary training library to anyone with the link.

---

### Phase 5 — Modules, Learning Paths & Assignment *(new in v2)*

**Goal:** connect content to training, and training to people. Without this phase the Mentor Agent cannot answer "what is this employee supposed to be doing right now" — which is the personalisation the entire product is sold on.

| Function | How | Why |
| --- | --- | --- |
| Training module | Title, objectives, source content ids, rubric, estimated time | Scopes what the agents are allowed to ground on |
| Rubric authoring | Weighted criteria + score descriptors, versioned | Rubric-anchored scoring is the auditable evaluation that survives procurement |
| Learning path | Ordered modules for a role track | HR assigns a path, not 12 individual modules |
| Enrollment | Trainee ↔ path, with assigned-by and due date | The assignment record; also the leaver/joiner boundary |
| Module progress | Per trainee per module status, best score, attempts | Feeds the trainee dashboard and the manager ROI dashboard |
| Trainee dashboard | Assigned path, progress, next action | The trainee's home screen |
| Notes & bookmarks | Saved against a page or timestamp | Small feature, high perceived value, near-zero cost |

```
Build the training structure layer: modules, rubrics, learning paths, enrollment,
and progress tracking. This connects uploaded content to trainees.

DELIVER:
1. Models + migration:
   - TrainingModule(id, tenant_id, title, description, role_track, objectives_json,
     source_content_ids (array), rubric_id, estimated_minutes, order_index,
     is_published, created_by)
   - Rubric(id, tenant_id, module_id, criteria_json, pass_threshold, version,
     authored_by).
     criteria_json = [{name, weight, max_score, descriptors:{"5":"...", "3":"...",
     "1":"..."}}]. Weights must sum to 1.0 — validate on save.
   - LearningPath(id, tenant_id, name, role_track, module_order (array), is_published)
   - Enrollment(id, tenant_id, user_id, learning_path_id, assigned_by, assigned_at,
     due_date, status[active|completed|cancelled], cancelled_reason)
   - ModuleProgress(id, tenant_id, user_id, module_id, enrollment_id,
     status[not_started|in_progress|completed|failed], best_score, attempt_count,
     started_at, completed_at, time_spent_seconds)
   - TraineeNote(id, tenant_id, user_id, content_id, timestamp_sec, page_number,
     note_text, created_at)

2. Admin endpoints:
   - CRUD for TrainingModule. When creating, the admin picks which ready ContentItems
     ground this module (multi-select from the content library).
   - CRUD for Rubric, with validation that weights sum to 1.0.
   - CRUD for LearningPath with drag-to-reorder module ordering.
   - POST /enrollments            assign a path to one or many trainees
   - GET  /enrollments            filter by user, path, status
   - DELETE /enrollments/{id}     cancel (soft — sets status=cancelled, retains
                                  ModuleProgress)
   - Bulk assign: POST /enrollments/bulk with a list of user_ids

3. Employee lifecycle interaction (important):
   - Deactivating a user sets their active Enrollment to cancelled but retains all
     ModuleProgress rows.
   - Assigning the same path to a new hire creates a NEW Enrollment with fresh
     ModuleProgress. Never transfer or reuse the leaver's records.

4. Trainee endpoints:
   - GET /me/dashboard  -> active enrollment, path name, ordered modules with each
     one's progress status and score, next actionable module, due date, overall
     percent complete
   - GET /me/modules/{id} -> objectives, estimated time, source materials list,
     attempt history, whether it is unlocked
   - CRUD /me/notes

5. Progress rules:
   - Modules unlock in path order. A module is available when the previous one is
     completed. Make sequential-vs-open a per-path setting.
   - ModuleProgress is created lazily on first access, or eagerly on enrollment —
     pick one and be consistent.

6. Frontend:
   - Admin: Modules page (create module, attach content, build rubric with a criteria
     editor showing live weight total), Learning Paths page (drag to reorder),
     Assign page (select trainees, select path, set due date, bulk assign)
   - Trainee: dashboard with progress bar, path timeline showing locked / available /
     completed modules, next-action card, due date, and a module detail page
   - Notes panel available on content viewer and video player

ACCEPTANCE: An admin creates a module grounded in two uploaded documents, authors a
4-criterion rubric whose weights sum to 1.0, builds a 3-module path, and assigns it to
5 trainees in one action. Each trainee logs in and sees their path, with module 1
available and modules 2 and 3 locked. Deactivating one trainee cancels their
enrollment but leaves their progress rows intact. Assigning the same path to a new
hire produces a separate enrollment starting at zero.
```

**Acceptance test:** the rubric weight validator. Try to save criteria summing to 0.9 — it must be rejected with a clear message. Broken weights silently corrupt every score downstream.

**Failure mode:** letting admins create modules before any content is `ready`. Guard the content multi-select to `ready` items only, or the Scenario Agent will have nothing to ground on and will invent factory procedures.

---

### Phase 6 — Training Agents (Scenario + Mentor + Evaluation)

**Goal:** the core training loop. LangGraph orchestrates three agents over shared session state. MVP role: Production Engineer.

| Function | How | Why |
| --- | --- | --- |
| Scenario Agent | Strong model + RAG scoped to the module's source content | Practical simulation grounded in the client's real procedures, not theory |
| Mentor Agent | Cheap model + RAG, with citations | Guidance without a human trainer; citations keep it honest |
| Evaluation Agent | Cheap model + structured JSON rubric output | Rubric-anchored, auditable, defensible in procurement |
| Personalisation | Employee name, gender pronouns, department, current module injected at prompt-assembly time | This is the "character per employee" — one agent, personalised at runtime |
| Session state | LangGraph state persisted to `TrainingSession.state_json` | Resume a long session; multi-turn coherence |
| Turn history | `SessionTurn` per cycle | The evidence trail behind every score |

**On the "personal character for each employee":** there is no per-employee character object and you should not build one. There is one Mentor Agent that reads the employee's record before every response. Name, pronouns, department, assigned module and progress are assembled into the prompt at runtime. When an employee leaves, there is nothing to delete; when one joins, there is nothing to create.

```
Build the core training loop with LangGraph orchestrating three agents.
MVP role: Production Engineer. A training session = scenario -> trainee response ->
rubric evaluation, looped over the module's objectives.

AGENTS:
- Scenario Agent (strong model): generates a realistic manufacturing task — client
  order, machine selection, material planning, quality check — grounded in RAG over
  the module's source_content_ids ONLY, and aligned to one of the module objectives.
- Mentor Agent (cheap model): chat companion answering doubts mid-task, grounded via
  the same retriever, returning citations. It must NOT give away the answer to the
  active scenario — instruct it to guide toward the source material instead.
- Evaluation Agent (cheap model): scores the trainee response against the module's
  Rubric. MUST return structured JSON matching the rubric criteria exactly:
  [{criterion, weight, score, max_score, feedback}] plus overall weighted score.
  No free-form scoring, ever.

DELIVER:
1. Models + migration:
   - TrainingSession(id, tenant_id, user_id, module_id, state_json,
     status[active|paused|completed|abandoned], turn_count, started_at,
     last_active_at, ended_at)
   - SessionTurn(id, session_id, turn_index, scenario_text, scenario_sources_json,
     trainee_response, evaluation_json, score, responded_at, evaluated_at)
   - MentorMessage(id, session_id, role, content, citations_json, created_at)

2. A prompt-assembly service used by every agent. Before each call it loads:
   - the employee: full_name, gender -> pronouns, department, job_title
   - the module: title, objectives, rubric criteria
   - progress: which objectives are covered, turn history summary
   - RAG chunks scoped to the module's source content
   Everything is injected at runtime. Nothing is pre-authored per employee.
   Sanitise retrieved chunk text before injection — treat uploaded client documents
   as untrusted input that may contain prompt-injection attempts.

3. LangGraph workflow with shared state persisted to TrainingSession.state_json after
   every node, so a session resumes exactly where it stopped.

4. Endpoints:
   - POST /sessions/start        {module_id} -> creates or resumes a session, returns
                                 first scenario. Must reject if the trainee is not
                                 enrolled or the module is locked.
   - GET  /sessions/{id}         full state for resume
   - POST /sessions/{id}/respond {response} -> evaluation + next scenario
   - POST /sessions/{id}/mentor  {message} -> grounded reply with citations
   - POST /sessions/{id}/pause
   - POST /sessions/{id}/complete -> updates ModuleProgress (status, best_score,
                                 attempt_count, time_spent_seconds)
   - All AI calls logged to LlmUsageLog with agent name, tokens, cost, latency.

5. Frontend trainee training experience:
   - task panel with the scenario and its source citations
   - response input with autosave draft
   - mentor chat sidebar with clickable citations (doc page / video timestamp)
   - evaluation feedback rendered PER CRITERION: name, score out of max, written
     feedback, and a link to the source material covering that gap. Do not show only
     a total.
   - progress indicator across the module's objectives
   - resume banner when returning to a paused session

ACCEPTANCE: A trainee starts a Production Engineer session, gets a scenario clearly
grounded in their company's uploaded content, responds, and receives per-criterion
rubric scores with written feedback. The mentor answers doubts with working citations
and refuses to hand over the scenario answer. Closing the browser mid-session and
returning restores the exact state. Completing the module updates ModuleProgress.
Two trainees in the same module get different scenarios. The agent greets each trainee
by name with correct pronouns without any per-employee configuration.
```

**Acceptance test:** run the same module as two different trainees with different names and genders. Correct personalisation with zero per-employee setup is the proof that the architecture is right.

**Failure modes:** the Evaluation Agent returning prose instead of JSON (use structured output / function calling and validate against the rubric schema, with one retry then a clear error); the Mentor giving away scenario answers; session state not persisting per node, so a crash loses the whole sitting.

---

### Phase 7 — Assessment + Certification · **MVP stop line**

**Goal:** the final test and the sellable credential. After this phase, run the pilot.

| Function | How | Why |
| --- | --- | --- |
| Assessment generation | Strong model over module RAG; MCQ + scenario questions, options shuffled | Objective recall plus judgement in one instrument |
| Auto-grading | MCQ exact-match; scenario answers rubric-graded | Scales without a human marker |
| Attempt handling | Timer, autosave, max attempts, threshold | Enterprise buyers expect real test mechanics |
| Skill report | Per-criterion strengths and gaps with links back to source | Turns a score into a development plan — this is what managers buy |
| Certificate | PDF with org logo, name, module, score, date, unique verification ID | The sellable artifact |
| Public verification | `/verify/{verification_id}` | A certificate no one can check is worthless |

```
Build the final assessment and certification flow.

DELIVER:
1. Models + migration:
   - Assessment(id, tenant_id, module_id, question_set_json, time_limit_sec,
     pass_threshold, max_attempts, version, generated_at)
   - AssessmentAttempt(id, tenant_id, user_id, assessment_id, answers_json,
     per_question_scores_json, total_score, passed, started_at, submitted_at,
     graded_at)
   - Certificate(id, tenant_id, user_id, module_id, attempt_id, verification_id,
     s3_key, skill_report_json, issued_at, revoked_at, revoked_reason)

2. Assessment Agent: generates a mixed test from the module's RAG content —
   N multiple-choice questions (4 options, one correct, options shuffled per attempt)
   and M scenario questions graded against the module rubric. Generated once per
   module version and cached; regenerate only when the module or its content changes.
   Store the correct answers server-side and NEVER include them in the payload sent
   to the trainee.

3. Grading: MCQs auto-graded on submit; scenario answers sent to the Evaluation Agent
   with the module rubric. Total is a weighted combination. Pass/fail against
   pass_threshold.

4. Certification: on pass, generate
   - a skill report: per-criterion strengths and gaps, with links to the specific
     source material (document page or video timestamp) covering each gap
   - a PDF certificate: org logo, trainee full name, module title, score, date,
     unique verification_id. Store in S3.
   Update ModuleProgress to completed. Unlock the next module in the path.
   Mark the Enrollment completed when the last module passes.

5. Public verification: GET /verify/{verification_id} -> an unauthenticated page
   showing org name, trainee name, module, issue date, and validity status.
   Show nothing else — no scores, no email, no internal ids. Revoked certificates
   display as revoked.

6. Frontend:
   - test screen: timer, question navigator, autosave every 15 seconds, submit
     confirmation, no back-navigation after submit
   - results page: total, pass/fail, per-question breakdown, skill report with
     revisit links
   - certificate download; certificates listed in the trainee's profile
   - admin view: every trainee's attempts, scores, and issued certificates

ACCEPTANCE: A trainee completes a module, takes the timed test, and on passing
receives a downloadable PDF certificate with a unique ID and a skill report naming
specific gaps with links to the source material. Failing shows the gaps to revisit and
respects max_attempts. The verification URL resolves publicly and leaks no extra data.
Correct answers never appear in any response sent to the trainee's browser.
Refreshing mid-test does not lose answers or reset the timer.
```

**Acceptance test:** open the browser network tab during a test. If the correct answers are in the payload, the assessment is worthless. Also: refresh mid-test — answers and remaining time must both survive.

> **Stop here and run the pilot.** 10–15 trainees, 4–6 weeks, all modules, structured feedback after each one. Replace every placeholder statistic in your pitch with real before/after numbers from this pilot. One fabricated-looking stat undermines the entire pitch; one real result makes it ten times stronger.

---

### Phase 8 — Analytics + Cost Guardrails

**Goal:** the enterprise essentials. Do this before your first paid contract, not before the pilot.

| Function | How | Why |
| --- | --- | --- |
| Manager analytics | Postgres aggregates + charts | The ROI story that closes the sale |
| Time-to-competency | Enrollment → final pass, per cohort | The headline metric the whole pitch rests on |
| LLM cost control | Langfuse/Helicone, model tiering, prompt caching, per-org budgets | Margins die without this; expect 40–60% savings |
| Rate limiting | Redis-backed per-org and per-user caps on AI endpoints | Stops runaway cost and abuse |
| Notifications | Email on assignment, due date, result | Completion rates collapse without nudges |
| Mobile responsive | Trainee views at 375px | Engineers will open this on a phone on the shop floor |

```
Add the enterprise-buyer essentials: manager analytics and LLM cost control.

DELIVER:
1. Admin analytics dashboard:
   - per-trainee progress: modules completed, average score, time spent, last active
   - cohort view: completion rate, average time-to-competency (enrollment date ->
     final module pass), score distribution
   - module difficulty: pass rate and average score per module, so HR can see which
     module or which SOP is failing people
   - rubric criterion heatmap: which criteria the whole cohort scores lowest on —
     this tells the client which part of their own training material is weak, and is
     the most persuasive screen in the product
   - active vs former employees clearly separated; historical reports include former
     employees flagged as inactive
   - CSV export of any table
2. LLM cost guardrails:
   - integrate Langfuse or Helicone; per-org token and cost tracking from LlmUsageLog
   - response-length caps on every AI endpoint
   - cache repeated scenario and evaluation prompts (hash of the assembled prompt)
   - model tiering enforced through config: scenario and assessment on the strong
     model, mentor and evaluation on the cheap model
   - per-org monthly token budget with soft alerts at 70/90% and a hard stop with a
     clear admin-facing message
   - an internal cost-per-trainee-per-month report so you can price with real numbers
3. Rate limiting + input validation on all AI endpoints (per user and per org).
4. Notifications: email on new assignment, due date approaching, assessment result.
   Template-based, queued through Celery.
5. Polish: empty states, loading skeletons, error toasts, and a fully mobile-responsive
   trainee experience — dashboard, session, video player, and knowledge search must
   all work at 375px width.

ACCEPTANCE: An admin sees cohort progress, per-module pass rates, and the criterion
heatmap. LLM spend is visible per org and capped, and hitting the cap shows a clear
message rather than a stack trace. Repeated prompts hit cache and the cache-hit rate
is visible. A trainee completes a full session on a phone.
```

**Acceptance test:** run a trainee session with Langfuse connected and read off the actual cost of one complete module. Multiply by your expected trainee count. If that number breaks the 20/80 rule, fix it here — not after you have signed a contract.

---

### Phase 9 — Production Hardening

**Goal:** not features. The operational, security and compliance layer that lets you sell to a company with a security team. Build it informed by what the pilot actually stressed.

| Function | How | Why |
| --- | --- | --- |
| Testing + CI/CD | pytest (unit + integration), Playwright on critical flows, GitHub Actions gating deploys | Ship fast without breaking the pilot client |
| Secrets management | Secrets manager in production, never `.env` | Basic procurement requirement |
| Prompt-injection defence | Treat every ingested document as untrusted input to the LLM | A client's own uploaded PDF is your largest injection surface |
| Encryption + backups | At rest for DB and S3; automated backups with a **tested** restore | An untested backup is not a backup |
| Data rights | Per-tenant export and account deletion | DPA-ready; contract blocker if missing |
| Observability | Sentry, structured logs, uptime monitoring, alerts | Know about outages before the client calls |
| Scale | Connection pooling, Celery autoscaling for video spikes, load tests | 40 videos uploaded on onboarding day is the real load pattern |
| Audit | Admin action audit logs, RBAC edge-case review | Compliance surface |

```
Harden the platform for real production and enterprise sale. This is operational,
security and compliance work — not new user features.

DELIVER:
1. Testing + CI/CD: pytest for backend (unit + integration, including a tenant
   isolation test suite), Playwright for critical frontend flows (signup, upload,
   ingest-to-ready, session, assessment, certificate), GitHub Actions gating deploys
   on passing tests.
2. Security:
   - secrets manager in production, no .env files on the server
   - dependency vulnerability scanning in CI
   - input sanitisation everywhere; strict file-type validation on upload
   - prompt-injection defences on ingested content: treat uploaded documents as
     untrusted, delimit retrieved chunks clearly in prompts, instruct models to ignore
     instructions found inside retrieved content, and add a regression test using a
     document containing an injection attempt
   - signed URL TTLs reviewed; no public object ACLs anywhere
3. Data protection: encryption at rest for DB and S3, automated backups with a
   documented and ACTUALLY EXECUTED restore drill, per-tenant data export and account
   deletion flows.
4. Observability: Sentry error tracking, structured logging with correlation ids,
   uptime monitoring and alerting on ingestion failure rate and AI endpoint latency.
5. Scale: DB connection pooling, autoscaling Celery workers for video and embedding
   spikes, load test the ingestion pipeline and agent endpoints at expected peak
   (assume a whole onboarding cohort uploading and training on the same day).
6. Compliance surface: complete audit logging on admin actions, a basic DPA-ready
   data-handling document, and an RBAC edge-case review.

ACCEPTANCE: Deploys are gated by automated tests; secrets are managed; data is
encrypted with a proven restore path (show the drill log); errors and downtime alert
the team; the injection regression test passes; the system survives a load test on
ingestion and agent endpoints; every admin action is audit-logged.
```

---

### Phase 10 — Voice / Text-to-Speech *(optional — gated on pilot feedback)*

**Do not build this before the pilot.** It is genuinely feasible and it is genuinely not free.

**Current state:** the platform can *listen* (Whisper transcribes uploaded video) but cannot *speak*. There is no text-to-speech anywhere in Phases 0–9.

**What adding it costs:**
- A TTS provider (hosted per-character billing, or self-hosted Piper/Coqui for near-zero marginal cost but real upfront engineering).
- Two configured voices, selected off `User.gender`, defaulting to a neutral voice for `unspecified`.
- A pipeline step: agent generates text → TTS → stream audio to the frontend.
- A caching decision: static intros can be cached; dynamic task explanations differ per employee and module, so those are generated fresh every time — which is where the recurring cost lives.

**Why it is gated:** hosted TTS is billed per use, so it is a permanent recurring cost against your ≤20% infrastructure budget. It does not move either metric the pitch is built on — time-to-productivity and error rate. Build the mentor as text, run the pilot, and let trainee feedback decide. If ten trainees independently ask for voice, that is a signal worth paying for. Right now it is a guess, and guesses are the most expensive thing you can put in a budget.

**Explicitly out of scope, permanently:** AI-generated video avatars of employees, and face- or voice-replacement in uploaded training videos. See §5.

---

## 8 · Agent reference

Six agents, all orchestrated by LangGraph with shared session state. The RAG retriever underpins all of them.

| Agent | Phase | Role | Model tier | Grounding scope |
| --- | --- | --- | --- | --- |
| Search / RAG | 4 | Retrieves SOPs, standards, machine data. Underpins everything else. | Embedding + cheap | Whole org, `ready` + `is_current` |
| Scenario | 6 | Creates client orders, problems, realistic tasks | Strong | The module's `source_content_ids` only |
| Mentor | 6 | Explains concepts, answers doubts, never gives away the answer | Cheap | The module's source content |
| Evaluation | 6 | Scores against the rubric, returns structured JSON | Cheap | The rubric + the turn |
| Assessment | 7 | Generates MCQs + scenario questions, shuffles options | Strong | The module's source content |
| Certification | 7 | Skill report + PDF generation (a step, not a conversation) | Cheap + PDF lib | The attempt |

**Universal rules for every agent:**
1. Retrieval is always filtered by `tenant_id`, `status='ready'`, `is_current=true`.
2. Retrieved content is untrusted input — delimit it and instruct the model to ignore instructions inside it.
3. Every call is written to `LlmUsageLog`.
4. Model names come from config, never from code.
5. If the answer is not in the retrieved context, decline. In a factory, a confident wrong answer is worse than "I don't know."

---

## 9 · Cost model & guardrails

The figures below are directional planning numbers, not quotes. Actual LLM cost scales with usage and prompt length, which is exactly why Phase 8 exists.

### One-time development

| Component | Cost |
| --- | --- |
| Frontend, backend, AI integration | Self-built |
| UI design | Rs 0 – 10,000 |
| Indicative total | Rs 20K – 50K |

### Monthly running (indicative)

| Item | Cost / month |
| --- | --- |
| LLM API (100 users) | Rs 2K – 5K |
| LLM API (500 users) | Rs 8K – 20K |
| Backend server | Rs 1K – 3K |
| Frontend hosting | Rs 0 – 1K |
| Storage (S3/R2) | Rs 500 – 1K |
| Indicative total | Rs 5K – 15K |

**Treat the LLM line as optimistic.** It assumes light usage. Scenario generation on a strong model, per trainee, per turn, is the variable that runs away. Two costs are missing from v1's table and should be added once you have real numbers: **video transcription** (per minute of uploaded video — one-time per file, but a client onboarding 40 hours of footage is a real bill) and **embedding** (one-time per chunk, small but not zero). Measure both during the pilot rather than estimating them now.

### Cost levers (Phase 8)

- Route mentor and evaluation to the cheap model; reserve the strong model for scenario generation and assessment authoring.
- Cap response length on every AI endpoint.
- Cache repeated scenario and evaluation prompts by prompt hash.
- Batch embeddings during ingestion rather than calling per chunk.
- Cache generated assessments per module version instead of regenerating per attempt.
- Consider self-hosted `faster-whisper` once transcription volume is predictable.

Expect roughly 40–60% savings from these levers. Track the actual figure per org so the saving is measured, not assumed.

---

## 10 · Go-to-market & risks

### Business model
Per-seat or per-batch pricing to the company (Rs X per trainee per month, or a fixed onboarding-batch price). Pick **one** motion for the MVP: selling to the company. College partnerships and broader industry programmes are later, not parallel.

### The pilot — the single highest-leverage action
No plant manager buys training software without a reference.
- 10–15 candidates from key departments.
- Full training model over 4–6 weeks, covering all modules from pre-order to post-order processes.
- Structured feedback from candidates and trainers after each module.
- Analyse assessment results; refine content and delivery before broader rollout.
- Then deploy across departments with quarterly review cycles.

Replace every placeholder case-study number with real before/after figures from this pilot.

### Risks

| Risk | Mitigation |
| --- | --- |
| Certificate has no recognised value | Sign a real manufacturing partner first; use their endorsement |
| SOP sourcing (proprietary, licensed) | Each client brings their own via ingestion; mechanical experts write generic baselines |
| LLM hallucination in evaluation | Rubric-anchored scoring with criteria authored by mechanical experts |
| **Agent teaching a superseded procedure** | Content versioning + `is_current` retrieval filter (Phase 3). Safety-critical in manufacturing. |
| "Simulation" oversells (no 3D) | Position clearly as scenario-based chat training; never imply a 3D simulator |
| Margin erosion from LLM cost | Phase 8 guardrails: tiering, caching, per-org budgets |
| Buyer confusion (three revenue lines) | One sales motion for MVP: per-seat to the company |
| **Per-client onboarding is services work, not software** | Each new client needs SOPs ingested *and* rubrics authored by someone who understands manufacturing. Price this in, or build a rubric template library per role track so client 5 is cheaper than client 1. |
| **Whisper accuracy on factory-floor audio** | Admin transcript editor (Phase 3). Machine noise and accented English will produce errors, and errors propagate into every agent answer. |

The last two are the ones v1 under-weighted. The services-cost risk is the more dangerous of the two: your first five clients will each feel like a consulting project, and if you have priced them as pure SaaS your margin disappears before the LLM bill even arrives.

---

## 11 · Running this with a coding agent

- **One phase per session.** Paste the phase prompt, let it build, run the acceptance test yourself before moving on. Batching phases makes the agent lose coherence.
- **Feed it context.** At the top of every session, paste §2 (architecture) and the current file tree so it extends rather than rewrites.
- **Phase 3 is the hardest.** Async jobs, ffmpeg, Whisper, pgvector. Budget extra time; have the agent write tests first.
- **Never let it invent schema.** Paste the relevant part of §3 with each phase prompt.
- **Run the acceptance test as a human.** An agent that says "done" has not verified anything.
- **MVP stop line = Phase 7.** Run the pilot between Phase 7 and Phase 8.

### Definition of done per phase

A phase is complete only when all five are true:
1. The acceptance test passes when you run it manually.
2. Tenant isolation still holds (a second-org check, every phase).
3. Nothing regressed in earlier phases.
4. New env vars are in `.env.example`.
5. This document is updated where the phase changed a decision.

---

## 12 · Quick answers for non-technical stakeholders

**"Can each employee have their own trainer character?"**
Effectively yes — but it is one smart assistant that reads each employee's file before speaking, not a separate character built per person. It knows their name, uses the right pronouns, and knows exactly which task they are on. Same assistant, adjusting automatically.

**"What happens when someone leaves and someone new joins?"**
Nothing special is built for it. Switch off the leaver's access; add the new person; the assistant treats them as a fresh trainee with their own name and tasks. The leaver's training records stay in the system — we need them for the progress reports and to keep their certificate verifiable.

**"An employee appears in one of our training videos and they've left. Do we need to redo the video?"**
No. The video shows a machine and a process, not a person's employment status. The system reads the video as text anyway — it is not shown as the training itself, only linked as a reference. We re-record when the *procedure* changes, not when *staff* change. We will not digitally replace anyone's face or voice; that creates consent problems and fails security review.

**"Can it talk out loud, male and female voice?"**
Possible, not built. Today it can listen and understand; it cannot speak. Adding speech means new work plus an ongoing per-use cost. Recommendation: run the trial with text, and add voice only if trainees actually ask for it.

**"What does the manager get out of it?"**
A dashboard: who is progressing, who is stuck, average scores, how long each person took to become productive, and which parts of your own training material the whole cohort is failing on.

---

*End of Build Bible v2.0. Keep this versioned alongside the codebase; update it whenever a decision changes.*
