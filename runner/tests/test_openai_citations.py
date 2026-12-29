from types import SimpleNamespace as NS

from src.engines.openai_engine import extract_citations


def test_collects_url_citations_from_message_parts():
    response = NS(output=[
        NS(type="web_search_call"),
        NS(type="message", content=[NS(annotations=[
            NS(type="url_citation", url="https://www.notion.so/a"),
            NS(type="url_citation", url="https://obsidian.md"),
            NS(type="url_citation", url="https://www.notion.so/a"),
            NS(type="file_citation"),
        ])]),
    ])
    assert extract_citations(response) == ["https://www.notion.so/a", "https://obsidian.md"]


def test_no_output_gives_no_citations():
    assert extract_citations(NS(output=None)) == []
