# User Stories: AI Search Visibility Tracker

---

## Epic 1: Brand setup

### US-01 — Configure a brand
**As a** marketing manager,
**I want to** enter my brand name, domain, and up to 5 competitors,
**so that** the tracker knows what to look for when it scans AI answers.

**Acceptance criteria:**
- I can enter brand name and domain
- I can add up to 5 competitors, each with name and domain
- The brand is saved and appears in the brand selector across all screens
- I can load a pre-configured demo (Notion) with one click to explore the tool

### US-02 — Manage buyer questions
**As a** content strategist,
**I want to** enter 20–30 buyer questions and tag each by intent (recommendation, comparison, how-to),
**so that** I can track which intent categories drive the most AI visibility.

**Acceptance criteria:**
- I can add, edit, and remove questions
- Each question has an intent tag: recommendation, comparison, or how-to
- I can paste a list of questions and have them pre-filled
- Questions persist across runs for the same brand

---

## Epic 2: Running a visibility scan

### US-03 — Start a labeled run
**As a** content manager,
**I want to** start a run with a custom label (e.g., "baseline", "after FAQ page"),
**so that** I can compare this run against a future one after I make a content change.

**Acceptance criteria:**
- I can select a brand, enter a label, and optionally add a note
- I can choose which engines to query (OpenAI, Perplexity, Gemini)
- I can choose how many samples per question (1–5)
- The run starts and I can see that it has been accepted

### US-04 — Monitor run progress
**As a** user who started a run,
**I want to** see per-engine progress while the run is executing,
**so that** I know the run is working and roughly when it will complete.

**Acceptance criteria:**
- The screen shows a progress bar per engine
- Progress updates without a page refresh (polling)
- When the run completes, I see a "View dashboard" link

---

## Epic 3: Dashboard and metrics

### US-05 — See mention rate by engine
**As a** marketing manager,
**I want to** see what % of AI answers mention my brand on each engine,
**so that** I know where I have strong vs weak visibility.

**Acceptance criteria:**
- Mention rate shown as a % for each engine (OpenAI, Perplexity, Gemini)
- Metric is based on the selected run, not averaged across all runs
- Computed from the stored responses without re-calling any API

### US-06 — See share of voice vs competitors
**As a** competitive analyst,
**I want to** see how often my brand is mentioned relative to competitors across all AI answers,
**so that** I can benchmark our AI visibility against the market.

**Acceptance criteria:**
- Bar chart shows each brand and competitor as a % of total mentions
- Brand and all competitors are shown even if their share is 0%
- Chart updates when I switch to a different run

### US-07 — See top cited domains
**As a** content manager,
**I want to** see which websites AI engines cite most often in answers about my category,
**so that** I can prioritize getting coverage or backlinks from those sources.

**Acceptance criteria:**
- Table shows top 10 domains with citation count
- Sorted by frequency descending
- Empty state shown if the run has no citations

---

## Epic 4: Question detail

### US-08 — See answers side by side
**As a** researcher,
**I want to** select a buyer question and see the AI answers from each engine side by side,
**so that** I can understand what each engine says and where my brand appears.

**Acceptance criteria:**
- Three columns: OpenAI, Perplexity, Gemini
- Brand and competitor mentions are highlighted in yellow within each answer
- Citations listed below each answer as clickable links
- Response latency shown for each engine

---

## Epic 5: Experiment comparison

### US-09 — Compare two runs side by side
**As a** content manager who ran a baseline and then published a FAQ page,
**I want to** compare the two runs and see how mention rate changed per engine,
**so that** I can prove (or disprove) that my content change improved AI visibility.

**Acceptance criteria:**
- I can select two completed runs for the same brand
- Delta cards show before → after mention rate and the change in percentage points
- Positive delta is shown in green, negative in red
- Share-of-voice comparison bar chart shows grouped bars for both runs
