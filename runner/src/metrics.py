from collections import Counter


def compute_mention_rate(brand_name: str, entity_names_per_response: list[list[str]]) -> float:
    """
    Fraction of responses where brand_name is mentioned.

    Args:
        brand_name: The brand to check for.
        entity_names_per_response: Each inner list is the set of entity names
            mentioned in one response.

    Returns:
        A float in [0.0, 1.0], rounded to 4 decimal places.
    """
    if not entity_names_per_response:
        return 0.0
    brand_lower = brand_name.lower()
    mentioned = sum(
        1
        for entities in entity_names_per_response
        if any(e.lower() == brand_lower for e in entities)
    )
    return round(mentioned / len(entity_names_per_response), 4)


def compute_share_of_voice(entities: list[str], all_entity_names: list[str]) -> dict[str, float]:
    """
    Share-of-voice for each entity.

    Args:
        entities: Canonical entity names to compute SOV for.
        all_entity_names: Flat list of all entity names mentioned across all responses
            (may contain duplicates).

    Returns:
        Dict mapping each entity to its share (0.0–1.0).
    """
    total = len(all_entity_names)
    if total == 0:
        return {e: 0.0 for e in entities}

    counter = Counter(e.lower() for e in all_entity_names)
    return {e: round(counter.get(e.lower(), 0) / total, 4) for e in entities}


def top_domains(domain_list: list[str], n: int = 10) -> list[tuple[str, int]]:
    """
    Return the top n (domain, count) pairs sorted by frequency descending.

    Args:
        domain_list: Flat list of domain strings (may include empty strings).
        n: Maximum number of results to return.

    Returns:
        List of (domain, count) tuples.
    """
    if not domain_list:
        return []
    counter = Counter(d for d in domain_list if d)
    return counter.most_common(n)
