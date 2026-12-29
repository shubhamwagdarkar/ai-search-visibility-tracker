# Product Requirements Document: AI Search Visibility Tracker

**Version:** 1.0
**Status:** Shipped

---

## Problem statement

Brands have invested heavily in SEO to influence Google rankings. AI search engines — ChatGPT, Perplexity, Gemini — are now answering product discovery questions directly. Brands have no tooling to measure how often they appear in AI answers, what position they appear at, or which sources the engines cite. Without measurement, there is no optimization loop.

## Target users

**Primary:** Marketing and content teams at B2B SaaS companies (5–500 employees) who want to track brand visibility in AI-generated answers.

**Secondary:** SEO and growth consultants who run visibility audits for clients.

## Goals

| Goal | Metric | v1 target |
|------|--------|-----------|
| Measure AI mention rate | % questions where brand appears | Queryable per engine |
| Compare vs competitors | Share of voice | Visible in dashboard |
| Attribute citation sources | Top domains cited | Top 10 table |
| Enable before/after experiments | Mention rate delta | Side-by-side view |

## Non-goals (v1)

- User accounts and billing
- Scheduled / automated recurring runs
- Google AI Overviews (no stable API)
- Content optimization suggestions
- Alerting / Slack/email notifications

## Scope

### Inputs
- One tracked brand (name + domain)
- Up to 5 competitors
- 20–30 buyer questions, tagged by intent (recommendation, comparison, how-to)

### Engines
- OpenAI (`gpt-5.4-mini` via the Responses API) — `web_search` tool
- Perplexity (Agent API, `effort: fast`) — `web_search` tool, search results returned with the answer
- Gemini (`gemini-2.0-flash`) — Google Search grounding

### Sampling
Each question runs 3× per engine (answers vary between runs; averaging gives a stable rate).

### Extracted data
- Whether each brand or competitor is mentioned in an answer
- Character position of first mention
- 160-character snippet around first mention
- Cited URLs and their domains, in rank order

### Computed metrics
- **Mention rate** — % of responses where the brand is mentioned, per engine
- **Share of voice** — brand mention count / total (brand + all competitors) mentions
- **Top cited domains** — most frequently cited domains across all responses

### Experiment labeling
Runs are labeled (e.g., "baseline", "after FAQ page"). Any two completed runs for the same brand can be compared side by side.

## Screens

| Screen | Purpose |
|--------|---------|
| Setup | Configure brand, competitors, and buyer questions |
| Run | Pick engines + sample count, start, watch progress |
| Dashboard | Mention rate cards, share-of-voice chart, top domains |
| Question detail | Side-by-side answers across engines, mentions highlighted |
| Experiment compare | Two labeled runs side by side, with delta cards |

## Data model

Seven PostgreSQL tables: `brands`, `competitors`, `prompts`, `runs`, `responses`, `mentions`, `citations`. Every dashboard metric is computed from `mentions` and `citations` on-demand, so a run can be re-scored without re-querying the APIs.

## Success criteria

- A marketing manager can set up a brand, run a baseline, and see mention rates within one hour of setup
- Experiment comparison shows before/after delta clearly enough to inform a "did this content change work?" decision
- The runner handles API errors per-question without failing the whole run

## Risks

| Risk | Mitigation |
|------|-----------|
| API rate limits | Per-engine try/except; failed samples logged, run continues |
| Answer variance | 3 samples per question; rate computed across all samples |
| API cost | Caller sets spend limits in provider dashboards; estimated $3–8 per full run |
| Engine API changes | Each engine is an isolated adapter; one breaking doesn't affect others |
