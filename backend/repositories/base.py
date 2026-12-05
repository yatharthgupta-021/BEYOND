"""Repository protocol for opportunity storage backends."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class OpportunityRepository(Protocol):
    """Abstract opportunity store interface (CSV now, SQLite later)."""

    def list_all(self) -> list[dict[str, Any]]:
        """Return all valid opportunity records."""
        ...

    def get(self, opportunity_id: int | str) -> dict[str, Any] | None:
        """Return a single opportunity by ID, or None if not found."""
        ...

    def count(self) -> int:
        """Return the number of loaded opportunities."""
        ...

    def reload(self) -> None:
        """Force reload from the backing store."""
        ...
