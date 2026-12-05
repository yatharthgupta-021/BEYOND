"""Deterministic sorting, filtering, deduplication, and top-k capping."""

from __future__ import annotations

from backend.schemas import RecommendationItem


def _id_sort_key(opportunity_id: int | str) -> tuple[int, int, str]:
    """Sort numeric IDs ascending before non-numeric string IDs."""
    if isinstance(opportunity_id, int):
        return (0, opportunity_id, "")
    try:
        return (0, int(str(opportunity_id).strip()), "")
    except ValueError:
        return (1, 0, str(opportunity_id))


def rank_recommendations(
    items: list[RecommendationItem],
    *,
    top_k: int = 10,
    min_score: float = 0.0,
) -> list[RecommendationItem]:
    """Deduplicate, filter, sort by match_score DESC then opportunity_id ASC, and cap."""
    best_by_id: dict[str, RecommendationItem] = {}

    for item in items:
        if item.match_score < min_score:
            continue
        key = str(item.opportunity_id)
        existing = best_by_id.get(key)
        if existing is None or item.match_score > existing.match_score:
            best_by_id[key] = item

    sorted_items = sorted(
        best_by_id.values(),
        key=lambda rec: (-float(rec.match_score), _id_sort_key(rec.opportunity_id)),
    )
    return sorted_items[: max(1, top_k)]
