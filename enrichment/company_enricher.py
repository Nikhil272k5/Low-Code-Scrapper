"""
Company Enricher — Clearbit Autocomplete + Hunter.io with mock fallback.

Enriches raw company names with domain, industry, size, email, and logo data.
Uses free Clearbit Autocomplete API and optional Hunter.io Domain Search.
Falls back to realistic mock enrichment when APIs are unavailable.
"""

import asyncio
import os
import re
from typing import Optional

import aiohttp
from pydantic import BaseModel, Field
from rich.console import Console

console = Console()


# ─── Pydantic Model ────────────────────────────────────────────
class CompanyProfile(BaseModel):
    company_name: str
    domain: str = ""
    industry: str = "Technology"
    estimated_size: str = "51-200 employees"
    primary_contact_email: str = ""
    logo_url: str = ""
    linkedin_url: str = ""
    legacy_job_count: int = 0
    legacy_roles: list[str] = Field(default_factory=list)


# ─── Mock enrichment data ──────────────────────────────────────
_MOCK_ENRICHMENT = {
    "anthem inc": {"domain": "antheminc.com", "industry": "Healthcare", "estimated_size": "10001+ employees"},
    "cigna": {"domain": "cigna.com", "industry": "Healthcare / Insurance", "estimated_size": "10001+ employees"},
    "fiserv": {"domain": "fiserv.com", "industry": "Financial Technology", "estimated_size": "10001+ employees"},
    "jack henry & associates": {"domain": "jackhenry.com", "industry": "Financial Technology", "estimated_size": "5001-10000 employees"},
    "mantech international": {"domain": "mantech.com", "industry": "Defense / IT Services", "estimated_size": "5001-10000 employees"},
    "leidos": {"domain": "leidos.com", "industry": "Defense / IT Services", "estimated_size": "10001+ employees"},
    "booz allen hamilton": {"domain": "boozallen.com", "industry": "Government Consulting", "estimated_size": "10001+ employees"},
    "unisys": {"domain": "unisys.com", "industry": "IT Services", "estimated_size": "5001-10000 employees"},
    "dxc technology": {"domain": "dxc.com", "industry": "IT Services", "estimated_size": "10001+ employees"},
    "conduent": {"domain": "conduent.com", "industry": "Business Process Services", "estimated_size": "10001+ employees"},
    "xerox": {"domain": "xerox.com", "industry": "Technology / Printing", "estimated_size": "10001+ employees"},
    "adp": {"domain": "adp.com", "industry": "Human Capital Management", "estimated_size": "10001+ employees"},
    "broadridge financial": {"domain": "broadridge.com", "industry": "Financial Technology", "estimated_size": "5001-10000 employees"},
    "metlife": {"domain": "metlife.com", "industry": "Insurance / Financial Services", "estimated_size": "10001+ employees"},
    "prudential financial": {"domain": "prudential.com", "industry": "Insurance / Financial Services", "estimated_size": "10001+ employees"},
    "saic": {"domain": "saic.com", "industry": "Defense / IT Services", "estimated_size": "10001+ employees"},
    "raytheon technologies": {"domain": "rtx.com", "industry": "Aerospace / Defense", "estimated_size": "10001+ employees"},
    "northrop grumman": {"domain": "northropgrumman.com", "industry": "Aerospace / Defense", "estimated_size": "10001+ employees"},
    "general dynamics it": {"domain": "gdit.com", "industry": "Defense / IT Services", "estimated_size": "10001+ employees"},
    "caci international": {"domain": "caci.com", "industry": "Defense / IT Services", "estimated_size": "5001-10000 employees"},
    "cgi group": {"domain": "cgi.com", "industry": "IT Consulting / Services", "estimated_size": "10001+ employees"},
    "infosys bpo": {"domain": "infosysbpo.com", "industry": "IT Services / BPO", "estimated_size": "10001+ employees"},
}


def _slugify(name: str) -> str:
    """Convert a company name to a URL‑safe slug."""
    slug = name.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


async def _clearbit_autocomplete(session: aiohttp.ClientSession, company_name: str) -> Optional[dict]:
    """Query Clearbit Autocomplete (free, no key needed)."""
    url = "https://autocomplete.clearbit.com/v1/companies/suggest"
    params = {"query": company_name}
    try:
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status == 200:
                data = await resp.json()
                if data and len(data) > 0:
                    return data[0]  # Best match
    except Exception:
        pass
    return None


async def _hunter_domain_search(session: aiohttp.ClientSession, domain: str) -> Optional[dict]:
    """Query Hunter.io Domain Search for company details."""
    api_key = os.getenv("HUNTER_API_KEY", "")
    if not api_key:
        return None
    url = "https://api.hunter.io/v2/domain-search"
    params = {"domain": domain, "api_key": api_key}
    try:
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status == 200:
                return (await resp.json()).get("data", {})
    except Exception:
        pass
    return None


def _mock_enrich(company_name: str) -> dict:
    """Return mock enrichment data for known companies."""
    key = company_name.lower().strip()
    if key in _MOCK_ENRICHMENT:
        return _MOCK_ENRICHMENT[key]
    # Generic fallback for unknown companies
    domain = _slugify(company_name) + ".com"
    return {"domain": domain, "industry": "Technology", "estimated_size": "201-500 employees"}


async def enrich_company(
    company_name: str,
    legacy_job_count: int = 0,
    legacy_roles: Optional[list[str]] = None,
) -> CompanyProfile:
    """
    Enrich a single company with domain, industry, size, email, and logo.

    Tries Clearbit Autocomplete → Hunter.io → Mock fallback.
    """
    legacy_roles = legacy_roles or []
    slug = _slugify(company_name)

    profile = CompanyProfile(
        company_name=company_name,
        legacy_job_count=legacy_job_count,
        legacy_roles=legacy_roles,
        linkedin_url=f"https://linkedin.com/company/{slug}",
    )

    try:
        async with aiohttp.ClientSession() as session:
            # Step 1: Clearbit Autocomplete
            cb = await _clearbit_autocomplete(session, company_name)
            if cb:
                profile.domain = cb.get("domain", "")
                profile.logo_url = cb.get("logo", "")
                if not profile.domain:
                    profile.domain = _mock_enrich(company_name).get("domain", "")
            else:
                mock = _mock_enrich(company_name)
                profile.domain = mock["domain"]

            # Step 2: Hunter.io Domain Search
            if profile.domain:
                hunter = await _hunter_domain_search(session, profile.domain)
                if hunter:
                    emails = hunter.get("emails", [])
                    if emails:
                        profile.primary_contact_email = emails[0].get("value", "")
                    org = hunter.get("organization", "")
                    if org:
                        profile.industry = org if isinstance(org, str) else "Technology"

            # Step 3: Fill gaps from mock data
            mock = _mock_enrich(company_name)
            if not profile.industry or profile.industry == "Technology":
                profile.industry = mock.get("industry", "Technology")
            if not profile.estimated_size or profile.estimated_size == "51-200 employees":
                profile.estimated_size = mock.get("estimated_size", "51-200 employees")
            if not profile.primary_contact_email:
                profile.primary_contact_email = f"info@{profile.domain}" if profile.domain else ""

    except Exception as exc:
        console.print(f"  [yellow]⚠ Enrichment error for {company_name}: {exc}[/yellow]")
        mock = _mock_enrich(company_name)
        profile.domain = mock["domain"]
        profile.industry = mock["industry"]
        profile.estimated_size = mock["estimated_size"]
        profile.primary_contact_email = f"info@{mock['domain']}"

    return profile
