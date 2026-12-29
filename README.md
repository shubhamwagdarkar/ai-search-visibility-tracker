# AI Search Visibility Tracker

Track how your brand appears in AI search engines — ChatGPT, Perplexity, and Gemini — compared to competitors, and measure whether your content changes are working.

## The problem

Brands optimized for Google for 20 years. Now buyers are asking AI assistants which tool to use — and brands have no visibility into whether they appear in those answers, where they rank, or which sources the engines cite. This tool measures it.

## Screenshot

![Dashboard showing the Dec 29, 2026 baseline: mention rate by engine, share of voice and top cited domains](docs/screenshots/dashboard-baseline.png)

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

## Baseline results (Dec 29, 2026)

Demo brand **Notion** against 5 note-taking competitors, 25 buyer questions, 3 engines and 3 samples per question: **225 answers, all successful**. Raw numbers: [`docs/results/baseline-2026-12-29.json`](docs/results/baseline-2026-12-29.json).

| Engine | Answers mentioning Notion |
| --- | --- |
| Gemini (gemini-3.5-flash + Google Search) | 89.3% |
| OpenAI (gpt-5.4-mini + web search) | 72.0% |
| Perplexity (Agent API, fast) | 60.0% |

| Brand | Share of voice |
| --- | --- |
| Obsidian | 36.5% |
| Notion | 35.9% |
| Evernote | 14.0% |
| Logseq | 7.3% |
| Craft | 4.3% |
| Roam Research | 1.9% |

**What stood out**

- **The engines disagree.** The same 25 questions put Notion in 89% of Gemini answers but only 60% of Perplexity answers, so "AI visibility" has to be measured per engine.
- **Obsidian is named first more often than Notion** (98 answers vs 80), even though their overall share of voice is nearly equal.
- **The biggest competitor was not on the list.** Microsoft OneNote appears in 38% of answers and Apple Notes in 28%; neither was tracked. The competitor list should come from what the engines actually say, not from assumptions.
- **Notion's own site is almost never cited** (4 of 225 answers). The engines lean on review and listicle sites: zapier.com, pcmag.com and a long tail of small SEO sites. Perplexity cites about 10 sources per answer; OpenAI about 2 and Gemini about 1.
- **Answers vary between runs.** For 16 of the 75 question-and-engine pairs, Notion appeared in some samples but not others, which is why every question runs 3 times.
- **Weakest questions for Notion:** daily journaling (1 of 9 answers), markdown support (2 of 9) and offline use (3 of 9).

These are one day's results for one demo brand, not a benchmark.

## Before-and-after experiment

Next: change content aimed at one weak area (such as markdown support), re-run the same questions under a new label, and publish the comparison here.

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

Results (metrics JSON, every raw answer as CSV, and a summary table) land in `./results`. Add `--brand "Your Brand"` to run a brand you created on the Setup page.

To start runs from the dashboard instead, keep the database and runner up in the background with `docker compose up -d db runner`, then use the Run page. `docker compose stop` shuts them down. Postgres keeps every run in a local Docker volume and listens on `127.0.0.1:5432`, so the dashboard can show them: set `DATABASE_URL=postgresql://tracker:tracker@localhost:5432/ai_visibility` in `.env` and run `npm run dev`.

## Brand aliases and re-scoring

AI answers often use another name for a brand ("Notion AI", "notion.so"). Aliases count those as mentions of the brand. Aliases match case-sensitively, so an alias that is also an ordinary word (say "Acme") is not counted in lower case ("the acme of design"). The brand name itself still matches in any case. Re-scoring uses the stored answers, so it makes no API calls.

```bash
# Preview: per-alias match counts with example snippets, and mention rates before -> after
docker compose run --rm --build --entrypoint python experiment runner/scripts/aliases.py \
  --brand "Notion" --alias "Notion=Notion AI,notion.so"

# Save the aliases, re-score every run for the brand, and use them in future runs
docker compose run --rm --entrypoint python experiment runner/scripts/aliases.py \
  --brand "Notion" --alias "Notion=Notion AI,notion.so" --apply
```

Competitors take aliases the same way (`--alias "Obsidian=Obsidian.md"`). After pulling this change, run `npm run db:push` once before `npm run dev` so the database has the new `aliases` columns, and rebuild the background runner with `docker compose up -d --build runner`.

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
