"""
Tests for enrichment module — validates Clearbit autocomplete and CompanyProfile model.
"""

import sys
from pathlib import Path

import pytest
import asyncio

# Ensure project root is on path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from enrichment.company_enricher import enrich_company, CompanyProfile


@pytest.mark.asyncio
async def test_enrich_known_company():
    """Enriching a well-known company should return a valid CompanyProfile with a domain."""
    profile = await enrich_company(
        "Salesforce",
        legacy_job_count=3,
        legacy_roles=["Legacy Java Developer", "Manual QA Engineer"],
    )
    assert isinstance(profile, CompanyProfile)
    assert profile.company_name == "Salesforce"
    assert profile.domain, "Domain should not be empty for a known company"
    assert profile.legacy_job_count == 3
    assert len(profile.legacy_roles) == 2


@pytest.mark.asyncio
async def test_enrich_returns_linkedin_url():
    """Enrichment must always produce a LinkedIn URL."""
    profile = await enrich_company("Microsoft", legacy_job_count=1)
    assert isinstance(profile, CompanyProfile)
    assert profile.linkedin_url.startswith("https://linkedin.com/company/")


@pytest.mark.asyncio
async def test_enrich_mock_fallback():
    """Enriching a company from mock data should populate industry and size."""
    profile = await enrich_company("Fiserv", legacy_job_count=5, legacy_roles=["COBOL Developer"])
    assert isinstance(profile, CompanyProfile)
    assert profile.domain, "Domain should not be empty"
    assert profile.industry, "Industry should not be empty"
    assert profile.estimated_size, "Estimated size should not be empty"
