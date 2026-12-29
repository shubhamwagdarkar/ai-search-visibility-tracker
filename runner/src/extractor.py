import re
from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass
class MentionResult:
    entity: str
    first_position: int
    snippet: str


@dataclass
class CitationResult:
    url: str
    domain: str
    rank: int


def extract_mentions(answer_text: str, entities: list[str]) -> list[MentionResult]:
    """
    Extract entity mentions from an AI answer.

    Uses word-boundary regex so "Notion" in "notionable" does not match.
    Returns one MentionResult per entity that appears at least once.
    """
    if not answer_text or not entities:
        return []

    results: list[MentionResult] = []
    for entity in entities:
        pattern = re.compile(r"\b" + re.escape(entity) + r"\b", re.IGNORECASE)
        match = pattern.search(answer_text)
        if match:
            start = max(0, match.start() - 80)
            end = min(len(answer_text), match.end() + 80)
            snippet = answer_text[start:end].strip()
            results.append(
                MentionResult(
                    entity=entity,
                    first_position=match.start(),
                    snippet=snippet,
                )
            )
    return results


def extract_citations(urls: list[str]) -> list[CitationResult]:
    """
    Convert a raw list of citation URLs into CitationResult objects.

    Strips leading 'www.' from domains. Rank is 1-based position in the list.
    """
    if not urls:
        return []

    results: list[CitationResult] = []
    for rank, url in enumerate(urls, start=1):
        try:
            parsed = urlparse(url)
            netloc = parsed.netloc or url
            domain = netloc.removeprefix("www.")
        except Exception:
            domain = url
        results.append(CitationResult(url=url, domain=domain, rank=rank))
    return results
