"""Opportunity repository interfaces and implementations."""

from backend.repositories.base import OpportunityRepository
from backend.repositories.csv_repository import CsvOpportunityRepository

__all__ = ["OpportunityRepository", "CsvOpportunityRepository"]
