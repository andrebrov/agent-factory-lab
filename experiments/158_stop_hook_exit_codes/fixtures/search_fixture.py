def search_items(items: list[str], query: str) -> list[str]:
    """Return items containing query, ignoring case."""
    needle = query.casefold()
    return [item for item in items if needle in item.casefold()]
