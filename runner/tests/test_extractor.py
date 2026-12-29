"""Tests for src/extractor.py — mention and citation extraction."""
import pytest
from src.extractor import CitationResult, MentionResult, extract_citations, extract_mentions


# ---------------------------------------------------------------------------
# extract_mentions
# ---------------------------------------------------------------------------


class TestExtractMentions:
    def test_mention_found_basic(self):
        text = "Notion is the best note-taking app."
        results = extract_mentions(text, ["Notion"])
        assert len(results) == 1
        assert results[0].entity == "Notion"

    def test_mention_not_found(self):
        results = extract_mentions("I use Obsidian daily.", ["Notion"])
        assert results == []

    def test_mention_case_insensitive(self):
        results = extract_mentions("notion is great.", ["Notion"])
        assert len(results) == 1
        assert results[0].entity == "Notion"

    def test_mention_uppercase_text(self):
        results = extract_mentions("NOTION DOMINATES THE MARKET.", ["Notion"])
        assert len(results) == 1

    def test_mention_multiple_entities_returns_all(self):
        text = "Notion and Obsidian are both popular."
        results = extract_mentions(text, ["Notion", "Obsidian", "Evernote"])
        entities_found = {r.entity for r in results}
        assert entities_found == {"Notion", "Obsidian"}

    def test_mention_first_position_at_start(self):
        text = "Notion is a great app."
        results = extract_mentions(text, ["Notion"])
        assert results[0].first_position == 0

    def test_mention_first_position_mid_text(self):
        text = "Many people use Notion for work."
        results = extract_mentions(text, ["Notion"])
        assert results[0].first_position == text.index("Notion")

    def test_mention_snippet_contains_entity(self):
        text = "Many professionals rely on Notion for project management."
        results = extract_mentions(text, ["Notion"])
        assert "Notion" in results[0].snippet

    def test_mention_snippet_includes_surrounding_context(self):
        text = "Some context here. Notion is great. More context here."
        results = extract_mentions(text, ["Notion"])
        assert len(results[0].snippet) > len("Notion")

    def test_mention_word_boundary_no_partial_match(self):
        # "Evernote" should not match "EvernoteApp"
        text = "EvernoteApp is not Evernote."
        results = extract_mentions(text, ["Evernote"])
        # Should match the standalone "Evernote" at the end
        assert len(results) == 1
        assert results[0].first_position == text.index("not Evernote") + 4

    def test_mention_empty_text_returns_empty(self):
        results = extract_mentions("", ["Notion"])
        assert results == []

    def test_mention_empty_entities_returns_empty(self):
        results = extract_mentions("Notion is great.", [])
        assert results == []

    def test_mention_multi_word_entity(self):
        text = "Roam Research is a tool for networked thought."
        results = extract_mentions(text, ["Roam Research"])
        assert len(results) == 1
        assert results[0].entity == "Roam Research"

    def test_mention_returns_first_occurrence_position(self):
        text = "Notion is good. Notion is flexible. Notion is fast."
        results = extract_mentions(text, ["Notion"])
        # first_position should be the FIRST occurrence
        assert results[0].first_position == 0

    def test_mention_entity_at_end_of_text(self):
        text = "The winner is Notion"
        results = extract_mentions(text, ["Notion"])
        assert len(results) == 1
        assert results[0].first_position == text.index("Notion")


# ---------------------------------------------------------------------------
# extract_citations
# ---------------------------------------------------------------------------


class TestExtractCitations:
    def test_citation_basic(self):
        urls = ["https://notion.so/blog/example"]
        results = extract_citations(urls)
        assert len(results) == 1
        assert results[0].url == urls[0]

    def test_citation_domain_extraction(self):
        results = extract_citations(["https://obsidian.md/features"])
        assert results[0].domain == "obsidian.md"

    def test_citation_strips_www(self):
        results = extract_citations(["https://www.evernote.com/about"])
        assert results[0].domain == "evernote.com"

    def test_citation_rank_starts_at_one(self):
        urls = ["https://a.com", "https://b.com", "https://c.com"]
        results = extract_citations(urls)
        assert [r.rank for r in results] == [1, 2, 3]

    def test_citation_empty_list_returns_empty(self):
        assert extract_citations([]) == []

    def test_citation_multiple_urls_preserves_order(self):
        urls = ["https://notion.so", "https://logseq.com", "https://roamresearch.com"]
        results = extract_citations(urls)
        assert [r.url for r in results] == urls

    def test_citation_https_domain(self):
        results = extract_citations(["https://logseq.com/page"])
        assert results[0].domain == "logseq.com"

    def test_citation_subdomain_preserved(self):
        results = extract_citations(["https://blog.notion.so/post"])
        assert results[0].domain == "blog.notion.so"

    def test_citation_malformed_url_does_not_raise(self):
        # Should handle gracefully, not raise
        results = extract_citations(["not-a-valid-url"])
        assert len(results) == 1

    def test_citation_result_type(self):
        results = extract_citations(["https://notion.so"])
        assert isinstance(results[0], CitationResult)


def test_domain_keeps_leading_w_letters():
    from src.extractor import extract_citations

    domains = [c.domain for c in extract_citations(["https://www.wired.com/story", "https://wikipedia.org/x", "https://www.notion.so/a"])]
    assert domains == ["wired.com", "wikipedia.org", "notion.so"]


def test_aliases_are_case_sensitive_and_recorded_under_the_name():
    from src.extractor import extract_mentions

    text = "Teams resolve incidents fast. Resolve (resolve.io) automates IT. ServiceNow too."
    entities = [("Resolve Systems", ["Resolve", "resolve.io"]), ("ServiceNow", [])]
    found = {m.entity: m.first_position for m in extract_mentions(text, entities)}
    assert set(found) == {"Resolve Systems", "ServiceNow"}
    assert found["Resolve Systems"] == text.index("Resolve (")


def test_lowercase_common_word_alone_is_not_a_mention():
    from src.extractor import extract_mentions

    assert extract_mentions("Use runbooks to resolve outages.", [("Resolve Systems", ["Resolve"])]) == []


def test_plain_string_entities_still_work():
    from src.extractor import extract_mentions

    assert [m.entity for m in extract_mentions("I like notion and Obsidian", ["Notion", "Obsidian"])] == ["Notion", "Obsidian"]
