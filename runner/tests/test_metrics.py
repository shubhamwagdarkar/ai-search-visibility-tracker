"""Tests for src/metrics.py — mention rate, share of voice, top domains."""
import pytest
from src.metrics import compute_mention_rate, compute_share_of_voice, top_domains


# ---------------------------------------------------------------------------
# compute_mention_rate
# ---------------------------------------------------------------------------


class TestComputeMentionRate:
    def test_all_responses_mention_brand(self):
        data = [["Notion"], ["Notion"], ["Notion"]]
        assert compute_mention_rate("Notion", data) == 1.0

    def test_no_responses_mention_brand(self):
        data = [["Obsidian"], ["Evernote"], ["Logseq"]]
        assert compute_mention_rate("Notion", data) == 0.0

    def test_partial_mention(self):
        data = [["Notion"], ["Obsidian"], ["Notion"], ["Evernote"], ["Notion"]]
        assert compute_mention_rate("Notion", data) == 0.6

    def test_empty_response_list_returns_zero(self):
        assert compute_mention_rate("Notion", []) == 0.0

    def test_case_insensitive_matching(self):
        # "notion" (lowercase) should match brand name "Notion"
        data = [["notion"], ["NOTION"], ["Notion"]]
        assert compute_mention_rate("Notion", data) == 1.0

    def test_multiple_entities_per_response(self):
        # Each response mentions multiple brands; only count the target
        data = [["Notion", "Obsidian"], ["Obsidian"], ["Notion", "Evernote"]]
        assert compute_mention_rate("Notion", data) == pytest.approx(2 / 3, rel=1e-3)

    def test_result_rounded_to_four_places(self):
        # 1 out of 3 = 0.3333... → 0.3333
        data = [["Notion"], ["Obsidian"], ["Evernote"]]
        rate = compute_mention_rate("Notion", data)
        assert rate == pytest.approx(0.3333, abs=1e-4)


# ---------------------------------------------------------------------------
# compute_share_of_voice
# ---------------------------------------------------------------------------


class TestComputeShareOfVoice:
    def test_brand_only_mentioned(self):
        sov = compute_share_of_voice(["Notion", "Obsidian"], ["Notion", "Notion", "Notion"])
        assert sov["Notion"] == 1.0
        assert sov["Obsidian"] == 0.0

    def test_equal_split(self):
        sov = compute_share_of_voice(
            ["Notion", "Obsidian"], ["Notion", "Obsidian", "Notion", "Obsidian"]
        )
        assert sov["Notion"] == pytest.approx(0.5)
        assert sov["Obsidian"] == pytest.approx(0.5)

    def test_no_mentions_returns_zeros(self):
        sov = compute_share_of_voice(["Notion", "Obsidian"], [])
        assert sov == {"Notion": 0.0, "Obsidian": 0.0}

    def test_all_entities_present_in_result(self):
        entities = ["Notion", "Obsidian", "Evernote", "Logseq"]
        sov = compute_share_of_voice(entities, ["Notion"])
        assert set(sov.keys()) == set(entities)

    def test_sov_values_sum_to_one(self):
        entities = ["Notion", "Obsidian", "Evernote"]
        all_mentions = ["Notion", "Notion", "Obsidian", "Evernote", "Notion"]
        sov = compute_share_of_voice(entities, all_mentions)
        assert sum(sov.values()) == pytest.approx(1.0, rel=1e-3)

    def test_case_insensitive(self):
        sov = compute_share_of_voice(["Notion"], ["notion", "NOTION"])
        assert sov["Notion"] == 1.0

    def test_entity_not_in_mentions_gets_zero(self):
        sov = compute_share_of_voice(["Notion", "Craft"], ["Notion", "Notion"])
        assert sov["Craft"] == 0.0


# ---------------------------------------------------------------------------
# top_domains
# ---------------------------------------------------------------------------


class TestTopDomains:
    def test_basic_ordering(self):
        domains = ["notion.so", "notion.so", "obsidian.md", "notion.so", "reddit.com", "obsidian.md"]
        result = top_domains(domains)
        assert result[0] == ("notion.so", 3)
        assert result[1] == ("obsidian.md", 2)
        assert result[2] == ("reddit.com", 1)

    def test_respects_n_limit(self):
        domains = ["a.com", "b.com", "c.com", "d.com", "a.com", "b.com", "a.com"]
        result = top_domains(domains, n=2)
        assert len(result) == 2

    def test_empty_list_returns_empty(self):
        assert top_domains([]) == []

    def test_single_domain(self):
        result = top_domains(["notion.so"])
        assert result == [("notion.so", 1)]

    def test_ignores_empty_strings(self):
        domains = ["notion.so", "", "obsidian.md", ""]
        result = top_domains(domains)
        domains_only = [d for d, _ in result]
        assert "" not in domains_only

    def test_all_unique_domains(self):
        domains = ["a.com", "b.com", "c.com"]
        result = top_domains(domains)
        assert len(result) == 3
        assert all(count == 1 for _, count in result)

    def test_returns_list_of_tuples(self):
        result = top_domains(["notion.so", "notion.so"])
        assert isinstance(result, list)
        assert isinstance(result[0], tuple)
        assert len(result[0]) == 2

    def test_default_n_is_ten(self):
        domains = [f"domain{i}.com" for i in range(15)]
        result = top_domains(domains)
        assert len(result) == 10
