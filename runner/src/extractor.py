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


Entity = "str | tuple[str, list[str]]"


def _name_and_aliases(entity) -> tuple[str, list[str]]:
    if isinstance(entity, str):
        return entity, []
    name, aliases = entity
    return name, [a for a in (aliases or []) if a and a.strip() and a.strip().lower() != name.lower()]


def find_alias_hits(answer_text: str, alias: str):
    """Case-sensitive, word-bounded matches for one alias ("Resolve" matches, "resolve" does not)."""
    return list(re.finditer(r"(?<![\w.])" + re.escape(alias.strip()) + r"(?![\w])", answer_text))


def extract_mentions(answer_text: str, entities: list) -> list[MentionResult]:
    """
    Extract entity mentions from an AI answer.

    Each entity is a name, or (name, aliases). The name matches case-insensitively with word
    boundaries, so "Notion" in "notionable" does not match. Aliases match case-sensitively, so a
    brand alias that is also an ordinary word ("Resolve") is not counted when it appears in lower
    case ("resolve an incident"). A mention is recorded under the canonical name.
    Returns one MentionResult per entity that appears at least once.
    """
    if not answer_text or not entities:
        return []

    results: list[MentionResult] = []
    for entity in entities:
        name, aliases = _name_and_aliases(entity)
        matches = list(re.compile(r"\b" + re.escape(name) + r"\b", re.IGNORECASE).finditer(answer_text))
        for alias in aliases:
            matches.extend(find_alias_hits(answer_text, alias))
        if not matches:
            continue
        match = min(matches, key=lambda m: m.start())
        start = max(0, match.start() - 80)
        end = min(len(answer_text), match.end() + 80)
        results.append(
            MentionResult(entity=name, first_position=match.start(), snippet=answer_text[start:end].strip())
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
