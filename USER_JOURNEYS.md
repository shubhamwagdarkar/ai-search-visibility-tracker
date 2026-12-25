# User Journeys: AI Search Visibility Tracker

---

## Journey 1: First-time setup and baseline run

**User:** A content strategist at a B2B SaaS company who just heard that prospects are asking ChatGPT "what's the best [category] tool?"

1. Opens the app → lands on Setup screen
2. Clicks "Load demo (Notion)" to explore — sees 5 competitors and 25 questions pre-filled
3. Decides to set up their own brand — enters brand name and domain
4. Adds 4 competitors (knows them by domain)
5. Pastes a list of 20 buyer questions they brainstormed; tags each by intent
6. Clicks "Save Brand & Continue" → redirected to Run screen
7. Enters label "baseline", selects all 3 engines, leaves samples at 3
8. Clicks "Start Run" → watches progress bars advance over the next few minutes
9. Sees "Run complete. View dashboard →"
10. Opens dashboard — sees mention rates: 44% (OpenAI), 61% (Perplexity), 38% (Gemini)
11. Sees share of voice chart — their brand is #2 in the category
12. Opens top cited domains — notices their blog is not in the top 10; a competitor's is

**Outcome:** Has a data-backed baseline. Decides to publish a detailed FAQ page targeting the buyer questions they seeded.

---

## Journey 2: Before/after experiment

**User:** Same strategist, two weeks after publishing a FAQ page

1. Opens Run screen → enters label "after FAQ page", selects all 3 engines
2. Runs queries — takes about 8 minutes for 25 questions × 3 engines × 3 samples
3. Opens Experiments screen
4. Selects brand, Run A = "baseline", Run B = "after FAQ page"
5. Clicks "Compare"
6. Sees delta cards:
   - OpenAI: 44% → 61% (+17pp) ✅
   - Perplexity: 61% → 68% (+7pp) ✅
   - Gemini: 38% → 55% (+17pp) ✅
7. Sees share-of-voice chart — their brand has moved from #2 to #1
8. Takes a screenshot of the experiment view
9. Shares the results in their team Slack with the message: "FAQ page moved our AI mention rate from 44% to 61% on ChatGPT"

**Outcome:** Has a clear before/after story to justify the content investment to leadership.

---

## Journey 3: Investigating a specific question

**User:** A growth manager who noticed Perplexity's mention rate is much higher than OpenAI's and wants to understand why

1. Opens Dashboard → switches to the most recent run
2. Notices OpenAI mention rate is 38% vs Perplexity's 71%
3. Wonders: "Is OpenAI just not recommending our brand for comparison questions?"
4. Navigates to the brand setup → sees questions are tagged by intent
5. Clicks on a comparison question ("Notion vs Obsidian: which is better?") → opens Question detail
6. Sees the three engine answers side by side
7. Notices that OpenAI's answer focuses on Obsidian's features and doesn't mention their brand at all; mentions are highlighted in yellow where they exist
8. Sees that Perplexity cites their brand's comparison page directly
9. Insight: OpenAI is not surfacing pages from their domain in comparison searches; Perplexity is

**Outcome:** Decides to publish a dedicated comparison landing page optimized for the comparison queries and re-run after publishing.

---

## Journey 4: Competitive intelligence

**User:** A product marketer who wants to understand which third-party sources are driving competitor visibility

1. Opens Dashboard → scrolls to "Top Cited Domains" table
2. Sees the top 10 domains the engines cite in answers about their category
3. Notices a popular review site they haven't focused on is in position #2
4. Checks their competitors — notices the competitor has a detailed page on that review site; their brand doesn't
5. Opens their company's review site listing → realizes the page is thin compared to competitors

**Outcome:** Adds "update [review site] listing" to the content roadmap as a quick win.
