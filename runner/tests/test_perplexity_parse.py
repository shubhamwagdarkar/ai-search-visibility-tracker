from src.engines.perplexity_engine import parse_agent_response


def test_reads_output_text_and_search_result_urls():
    data = {
        "output_text": "Notion is popular [1].",
        "output": [
            {"type": "search_results", "results": [
                {"id": 1, "url": "https://www.notion.so/blog"},
                {"id": 2, "link": "https://zapier.com/best-note-apps"},
                {"id": 3, "url": "https://www.notion.so/blog"},
            ]},
            {"type": "message", "content": [{"type": "output_text", "text": "ignored"}]},
        ],
    }
    answer, urls = parse_agent_response(data)
    assert answer == "Notion is popular [1]."
    assert urls == ["https://www.notion.so/blog", "https://zapier.com/best-note-apps"]


def test_falls_back_to_message_text():
    data = {"output": [{"type": "message", "content": [{"type": "output_text", "text": "Try Obsidian."}]}]}
    answer, urls = parse_agent_response(data)
    assert answer == "Try Obsidian."
    assert urls == []
