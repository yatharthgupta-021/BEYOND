"""CSV-backed OpportunityRepository with mtime+size caching and resilient parsing."""

from __future__ import annotations

import csv
import json
import logging
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from backend.logging_conf import get_logger, log_event

logger = get_logger("repository.csv")

REQUIRED_COLUMNS = {"id", "title", "type", "description", "skills", "eligibility", "deadline"}
_DEADLINE_FORMATS = (
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%Y/%m/%d",
    "%m/%d/%Y",
    "%b %d, %Y",
    "%B %d, %Y",
)


def parse_skills_cell(raw: Any) -> list[str]:
    """Parse skills from semicolon, pipe, comma, or JSON array string."""
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]

    text = str(raw).strip()
    if not text:
        return []

    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(item).strip() for item in parsed if str(item).strip()]
        except json.JSONDecodeError:
            pass

    for sep in (";", "|", ","):
        if sep in text:
            return [part.strip() for part in text.split(sep) if part.strip()]

    return [text]


def coerce_id(raw: Any, warn_once_set: set[str]) -> int | str:
    """Coerce opportunity ID to int where possible, else keep raw string."""
    text = str(raw).strip()
    try:
        return int(text)
    except (ValueError, TypeError):
        if text not in warn_once_set:
            warn_once_set.add(text)
            log_event(
                logger,
                logging.WARNING,
                "csv_non_int_id",
                extra={"raw_id": text},
            )
        return text


def coerce_deadline(raw: Any, warn_once_set: set[str]) -> str:
    """Normalize deadline to YYYY-MM-DD or '' when empty/unparseable."""
    if raw is None:
        return ""
    text = str(raw).strip()
    if not text or text.lower() in {"nan", "none", "null", "na", "n/a", "tbd"}:
        return ""

    # Strip ISO timestamp suffix if provided
    if "T" in text and len(text) >= 10:
        candidate = text.split("T", 1)[0].strip()
        try:
            return datetime.strptime(candidate, "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            pass

    for fmt in _DEADLINE_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue

    if text not in warn_once_set:
        warn_once_set.add(text)
        log_event(
            logger,
            logging.WARNING,
            "csv_unparseable_deadline",
            extra={"raw_deadline": text},
        )
    return ""


class CsvOpportunityRepository:
    """Thread-safe CSV opportunity repository with automatic mtime+size cache invalidation."""

    def __init__(self, csv_path: Path) -> None:
        self._path = csv_path
        self._lock = threading.RLock()
        self._items: list[dict[str, Any]] = []
        self._by_id: dict[str, dict[str, Any]] = {}
        self._last_sig: tuple[int, int] | None = None
        self._missing_warned: bool = False
        self._warned_ids: set[str] = set()
        self._warned_deadlines: set[str] = set()

    @property
    def path(self) -> Path:
        return self._path

    def exists(self) -> bool:
        return self._path.is_file()

    def _ensure_fresh(self) -> None:
        with self._lock:
            if not self._path.is_file():
                if not self._missing_warned:
                    self._missing_warned = True
                    log_event(
                        logger,
                        logging.WARNING,
                        "csv_dataset_missing",
                        extra={"path": str(self._path)},
                    )
                self._items = []
                self._by_id = {}
                self._last_sig = None
                return

            self._missing_warned = False
            stat = self._path.stat()
            sig = (stat.st_mtime_ns, stat.st_size)
            if sig != self._last_sig:
                self._load_locked(sig)

    def reload(self) -> None:
        """Force reload from disk."""
        with self._lock:
            if not self._path.is_file():
                self._items = []
                self._by_id = {}
                self._last_sig = None
                return
            stat = self._path.stat()
            sig = (stat.st_mtime_ns, stat.st_size)
            self._load_locked(sig)

    def _load_locked(self, sig: tuple[int, int]) -> None:
        items: list[dict[str, Any]] = []
        by_id: dict[str, dict[str, Any]] = {}
        skipped = 0

        try:
            with self._path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    log_event(
                        logger,
                        logging.WARNING,
                        "csv_empty_or_no_header",
                        extra={"path": str(self._path)},
                    )
                    self._items = []
                    self._by_id = {}
                    self._last_sig = sig
                    return

                # Normalize header names case-insensitively
                norm_map = {
                    name: name.strip().lower()
                    for name in reader.fieldnames
                    if name is not None
                }
                present_cols = set(norm_map.values())
                missing_cols = REQUIRED_COLUMNS - present_cols
                if missing_cols:
                    log_event(
                        logger,
                        logging.WARNING,
                        "csv_missing_columns",
                        extra={"missing": sorted(missing_cols), "path": str(self._path)},
                    )

                for line_no, raw_row in enumerate(reader, start=2):
                    # Skip completely blank rows
                    if not raw_row or all(
                        (v is None or not str(v).strip())
                        for k, v in raw_row.items()
                        if k is not None
                    ):
                        continue

                    normalized: dict[str, Any] = {}
                    for raw_key, raw_val in raw_row.items():
                        if raw_key is None:
                            # Extra unnamed columns (restkey=None) are ignored
                            continue
                        key = norm_map.get(raw_key, raw_key.strip().lower())
                        normalized[key] = raw_val.strip() if isinstance(raw_val, str) else raw_val

                    raw_id = normalized.get("id", "")
                    title = str(normalized.get("title") or "").strip()
                    opp_type = str(normalized.get("type") or "").strip()

                    if not str(raw_id).strip() or not title:
                        skipped += 1
                        log_event(
                            logger,
                            logging.WARNING,
                            "csv_malformed_row_skipped",
                            extra={"line": line_no, "reason": "missing id or title"},
                        )
                        continue

                    opp_id = coerce_id(raw_id, self._warned_ids)
                    record: dict[str, Any] = {
                        "id": opp_id,
                        "title": title,
                        "type": opp_type or "Opportunity",
                        "description": str(normalized.get("description") or "").strip(),
                        "skills": parse_skills_cell(normalized.get("skills")),
                        "eligibility": str(normalized.get("eligibility") or "").strip(),
                        "deadline": coerce_deadline(
                            normalized.get("deadline"), self._warned_deadlines
                        ),
                    }
                    # Preserve optional structured columns when present without fabricating missing ones
                    for opt_key in (
                        "preferred_skills",
                        "domain",
                        "education",
                        "education_requirements",
                        "academic_year",
                        "min_cgpa",
                        "min_experience",
                        "experience_required",
                        "graduation_year",
                        "location",
                        "work_mode",
                        "salary",
                        "stipend",
                        "application_url",
                        "source",
                        "company",
                        "organisation",
                    ):
                        raw_opt = normalized.get(opt_key)
                        if raw_opt is not None and str(raw_opt).strip():
                            record[opt_key] = (
                                parse_skills_cell(raw_opt)
                                if opt_key == "preferred_skills"
                                else str(raw_opt).strip()
                            )
                    items.append(record)
                    by_id[str(opp_id)] = record

        except Exception as exc:
            log_event(
                logger,
                logging.WARNING,
                "csv_read_failed",
                extra={"path": str(self._path), "error": f"{type(exc).__name__}: {exc}"},
            )
            self._items = []
            self._by_id = {}
            self._last_sig = sig
            return

        self._items = items
        self._by_id = by_id
        self._last_sig = sig
        log_event(
            logger,
            logging.INFO,
            "csv_loaded",
            extra={"count": len(items), "skipped": skipped, "path": str(self._path)},
        )

    def list_all(self) -> list[dict[str, Any]]:
        self._ensure_fresh()
        with self._lock:
            return [dict(item) for item in self._items]

    def get(self, opportunity_id: int | str) -> dict[str, Any] | None:
        self._ensure_fresh()
        with self._lock:
            found = self._by_id.get(str(opportunity_id).strip())
            return dict(found) if found is not None else None

    def count(self) -> int:
        self._ensure_fresh()
        with self._lock:
            return len(self._items)
