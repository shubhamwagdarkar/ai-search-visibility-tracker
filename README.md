# AI Search Visibility Tracker

Track how your brand appears in AI search engines — ChatGPT, Perplexity, and Gemini — compared to competitors, and measure whether your content changes are working.

## The problem

Brands optimized for Google for 20 years. Now buyers are asking AI assistants which tool to use — and brands have no visibility into whether they appear in those answers, where they rank, or which sources the engines cite. This tool measures it.

## Screenshot

> _Screenshot coming after the first real run: mention rate by engine, share of voice chart, top cited domains._

## How it works

```
Next.js app (TypeScript)
       │
       ├─► Drizzle ORM ──► PostgreSQL ◄── Python runner (FastAPI)
       │                                        │
       └─► POST /runs/{id}/execute              ├─ OpenAI Responses API + web_search
                                                ├─ Perplexity Agent API
                                                └─ Gemini + Google Search grounding
```

The app never calls AI engines directly. It creates a run record and hands it to the Python runner. The runner queries each engine × N samples per question, extracts brand/competitor mentions and cited URLs, and writes everything to Postgres. The dashboard reads from the same database and computes metrics on-demand, so any run can be re-scored without calling the APIs again.

## Before-and-after experiment

Results pending. The first real experiment (a baseline run, then a run after a content change) will be published here with its dates, sample sizes and raw numbers.

## What was hard

- **Answer variance**: the same question asked 3 times often produces meaningfully different answers (different brands mentioned, different sources cited). Single-sample measurements are unreliable — averaging across 3 samples gives a stable signal.
- **Citation format differs by engine**: Perplexity returns a clean `citations[]` array; OpenAI uses message annotations; Gemini uses `grounding_metadata.grounding_chunks`. Each engine needed a custom extraction adapter.
- **v2 would add**: scheduled runs (daily snapshots), Google AI Overviews monitoring via screenshot analysis, alert when mention rate drops below threshold.

## Stack

| Part | Technology |
|------|-----------|
| App | Next.js 15, TypeScript, Tailwind, Recharts |
| Database ORM | Drizzle ORM |
| Database | PostgreSQL (Neon or Supabase) |
| Runner | Python 3.12, FastAPI |
| AI tracing | LangSmith |
| Hosting | Vercel (app), Render/Fly (runner) |

## Run locally

**Prerequisites:** Node 20+, Python 3.12+, PostgreSQL

```bash
# 1. Clone
git clone https://github.com/shubhamwagdarkar/ai-search-visibility-tracker
cd ai-search-visibility-tracker

# 2. Next.js setup
npm install
cp .env.example .env
# edit .env with your DATABASE_URL

# 3. Push database schema
npm run db:push

# 4. Seed demo data (Notion brand + 5 competitors + 25 questions)
npm run seed

# 5. Python runner setup
cd runner
cp .env.example .env
# edit runner/.env with API keys
pip install -r requirements.txt

# 6. Start runner (in one terminal)
python main.py

# 7. Start Next.js app (in another terminal)
cd ..
npm run dev
```

Open [http://localhost:3000](http://localhost:3000)

After each run, the runner terminal prints a line per engine with how many calls succeeded and failed. A run where every call fails is marked `error` instead of `done`; check API keys, credit and model names.

## Run an experiment locally with Docker

Keys stay on your machine: they are read from `runner/.env`, which git ignores.

```bash
cp runner/.env.example runner/.env      # then put your three API keys in it
docker compose run --rm experiment --label smoke-test --samples 1
docker compose run --rm experiment --label baseline --samples 3
```

Results (metrics JSON, every raw answer as CSV, and a summary table) land in `./results`. Postgres keeps every run in a local Docker volume and listens on `127.0.0.1:5432`, so the dashboard can show them: set `DATABASE_URL=postgresql://tracker:tracker@localhost:5432/ai_visibility` in `.env` and run `npm run dev`.

## Run an experiment on GitHub Actions

No local setup needed. Add `OPENAI_API_KEY`, `PERPLEXITY_API_KEY` and `GEMINI_API_KEY` as repository secrets (Settings → Secrets and variables → Actions), then start the **Visibility run** workflow from the Actions tab, or:

```bash
gh workflow run visibility-run.yml -f label=baseline -f samples=3
```

Each run seeds a database, queries every engine and publishes mention rate, share of voice and top cited domains on the run page, plus a downloadable artifact with the metrics JSON and every raw answer as CSV. Add a `DATABASE_URL` secret pointing at a persistent Postgres (such as Neon) to keep runs for the dashboard's experiment comparison. The same script runs locally: `python runner/scripts/headless_run.py --label baseline`.

## Security

- API keys live only in `runner/.env`, which git ignores. Never commit a real `.env`.
- Set `APP_PASSWORD` before deploying the app: every page and API route then needs a login, so strangers cannot start runs that spend your API credit.
- Set the same `RUNNER_TOKEN` in both `.env` files and `REQUIRE_RUNNER_TOKEN=true` on a deployed runner, so it only accepts runs from your app.
- The runner listens on 127.0.0.1 by default; hosting platforms set `RUNNER_HOST=0.0.0.0` and `PORT`.
- CI type-checks, runs the tests and fails on high-severity advisories in production dependencies.

## PM artifacts

This project ships with four product artifacts:

- [PRD.md](PRD.md) — product requirements
- [ADR.md](ADR.md) — architecture decision record
- [USER_STORIES.md](USER_STORIES.md) — user stories and acceptance criteria
- [USER_JOURNEYS.md](USER_JOURNEYS.md) — end-to-end user journeys

## API keys needed

| Service | Env var | Where |
|---------|---------|-------|
| OpenAI | `OPENAI_API_KEY` | platform.openai.com |
| Perplexity | `PERPLEXITY_API_KEY` | perplexity.ai/settings/api |
| Gemini | `GEMINI_API_KEY` | aistudio.google.com |
| LangSmith (optional) | `LANGCHAIN_API_KEY` | smith.langchain.com |
