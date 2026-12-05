"""Diagnostic probe printing OpportunityHub backend environment and path resolution."""

from __future__ import annotations

import platform
import sys

from backend.config import load_settings
from backend.dependencies import ai_engine_status, get_effective_ai_mode
from backend.repositories.csv_repository import CsvOpportunityRepository


def main() -> None:
    settings = load_settings()
    data_path = settings.resolved_data_path
    repo = CsvOpportunityRepository(data_path)
    exists = data_path.is_file()
    count = repo.count() if exists else 0
    ai_available, ai_reason = ai_engine_status()

    lines = [
        "=== OpportunityHub Backend Data Probe ===",
        f"python_version      : {platform.python_version()} ({sys.executable})",
        f"app_version         : {settings.app_version}",
        f"app_env             : {settings.app_env}",
        f"repo_root           : {settings.repo_root}",
        f"configured_data_path: {settings.data_path}",
        f"resolved_data_path  : {data_path}",
        f"dataset_exists      : {exists}",
        f"dataset_count       : {count}",
        f"configured_ai_mode  : {settings.ai_engine_mode}",
        f"effective_ai_mode   : {get_effective_ai_mode(settings)}",
        f"ai_engine_available : {ai_available}",
        f"ai_engine_reason    : {ai_reason}",
        f"embeddings_enabled  : {settings.embeddings_enabled}",
        f"cors_origins        : {', '.join(settings.cors_origins)}",
        "=========================================",
    ]
    print("\n".join(lines))


if __name__ == "__main__":
    main()
