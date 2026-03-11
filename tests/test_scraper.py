"""
Tests for scraper modules — validates mock data loading and field completeness.
"""

import json
import sys
from pathlib import Path

import pytest

# Ensure project root is on path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import INDEED_MOCK_FILE, GLASSDOOR_MOCK_FILE

REQUIRED_FIELDS = {"company_name", "job_title", "job_location", "job_posted_date", "job_url", "source"}


def test_indeed_mock_data_exists():
    """The Indeed mock JSON file must exist."""
    assert INDEED_MOCK_FILE.exists(), f"Missing: {INDEED_MOCK_FILE}"


def test_indeed_mock_has_enough_entries():
    """Indeed mock data must contain at least 10 job postings."""
    with open(INDEED_MOCK_FILE, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    assert isinstance(data, list)
    assert len(data) >= 10, f"Expected ≥10 entries, got {len(data)}"


def test_indeed_mock_fields_complete():
    """Every Indeed mock entry must have all required fields with non-empty values."""
    with open(INDEED_MOCK_FILE, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    for i, entry in enumerate(data):
        for field in REQUIRED_FIELDS:
            assert field in entry, f"Entry {i} missing field '{field}'"
            assert entry[field], f"Entry {i} has empty field '{field}'"


def test_glassdoor_mock_data_exists():
    """The Glassdoor mock JSON file must exist."""
    assert GLASSDOOR_MOCK_FILE.exists(), f"Missing: {GLASSDOOR_MOCK_FILE}"


def test_glassdoor_mock_has_enough_entries():
    """Glassdoor mock data must contain at least 10 job postings."""
    with open(GLASSDOOR_MOCK_FILE, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    assert isinstance(data, list)
    assert len(data) >= 10, f"Expected ≥10 entries, got {len(data)}"


def test_glassdoor_mock_fields_complete():
    """Every Glassdoor mock entry must have all required fields with non-empty values."""
    with open(GLASSDOOR_MOCK_FILE, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    for i, entry in enumerate(data):
        for field in REQUIRED_FIELDS:
            assert field in entry, f"Entry {i} missing field '{field}'"
            assert entry[field], f"Entry {i} has empty field '{field}'"
