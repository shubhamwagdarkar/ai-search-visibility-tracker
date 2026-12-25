# Architecture Decision Record: AI Search Visibility Tracker

---

## ADR-001: Separate the runner from the app

**Decision:** The Python runner is a standalone FastAPI service. The Next.js app never calls AI engines directly.

**Context:** AI engine calls are slow (5–30s per question), require server-side API keys, and need retry logic. Running them inside a Next.js API route would hit Vercel's 10-second function timeout and expose secrets to the client bundle.

**Consequences:** Requires running two processes locally (`npm run dev` + `python main.py`). The runner can be deployed independently on Render or Fly without affecting the Next.js deploy on Vercel. The runner can be replaced (e.g., swapped for a queue-based worker) without touching the frontend.

---

## ADR-002: Store raw answers; compute metrics on-demand

**Decision:** The runner stores raw `responses`, `mentions`, and `citations`. The dashboard computes mention rates, share of voice, and top domains by querying these tables at read time.

**Context:** Early design pre-computed aggregate metrics into a `run_metrics` table. This made the runner simpler but made re-scoring impossible without re-running API calls.

**Consequences:** Dashboard queries are slightly more expensive (joins across up to ~2,250 rows per run). At the scale of this tool (runs in the hundreds, not millions), this is negligible. The benefit — the ability to re-score a run after adding a new competitor or fixing an extraction bug — outweighs the cost.

---

## ADR-003: Drizzle ORM over raw SQL or Prisma

**Decision:** Use Drizzle ORM for all TypeScript database access.

**Context:** Prisma was considered. Prisma generates a bulky client and requires a Prisma-specific migration workflow. Raw SQL loses type safety. Drizzle provides typed query builders with a schema defined in TypeScript, `drizzle-kit push` for schema sync, and no code generation step — which makes it fast to iterate in a portfolio context.

**Consequences:** Less ecosystem documentation than Prisma. Drizzle's relational query API (`.findFirst({ with: ... })`) covers all use cases in this project.

---

## ADR-004: Polling over WebSockets for run progress

**Decision:** The Run screen polls `/api/runs/{id}` every 2.5 seconds instead of using a WebSocket or Server-Sent Events.

**Context:** WebSockets add infrastructure complexity (stateful connections, Vercel limitations). SSE requires a persistent HTTP connection. For run durations of 2–15 minutes with 3-second granularity, polling is simpler and sufficient.

**Consequences:** Progress updates lag by up to 2.5 seconds. Acceptable for this use case.

---

## ADR-005: PostgreSQL over SQLite or a vector store

**Decision:** PostgreSQL hosted on Neon or Supabase free tier.

**Context:** This project does not need vector search (mentions are detected by regex, not embedding similarity). SQLite would work locally but not on serverless hosting. PostgreSQL is already on the target resume and aligns with the existing stack.

**Consequences:** Requires a hosted PostgreSQL instance. Both Neon and Supabase offer free tiers with generous limits for a demo workload.

---

## ADR-006: LangSmith for tracing, not custom logging

**Decision:** Use LangSmith `@traceable` on engine query methods and the run orchestrator.

**Context:** Each full run makes up to 225 API calls (25 questions × 3 engines × 3 samples). Without tracing, debugging latency anomalies or API errors requires digging through stdout logs. LangSmith provides per-call latency, input/output capture, and cost estimation with zero infrastructure.

**Consequences:** Requires a LangSmith API key (free tier available). Tracing is optional — the runner works without `LANGCHAIN_API_KEY` set.
