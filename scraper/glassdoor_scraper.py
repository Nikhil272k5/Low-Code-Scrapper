"""
Glassdoor Job Scraper — Uses Adzuna API (page‑2 offset) with mock‑data fallback.

Queries Adzuna's job search API with a page offset to simulate a second
source of job listings. Falls back to bundled mock JSON when unavailable.
"""

import asyncio
import json
import os
from pathlib import Path
from typing import List, Dict

import aiohttp
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.console import Console

from config.settings import (
    SEARCH_KEYWORDS,
    ADZUNA_BASE_URL,
    ADZUNA_COUNTRY,
    ADZUNA_RESULTS_PER_PAGE,
    GLASSDOOR_MOCK_FILE,
)

console = Console()


async def _fetch_with_retry(
    session: aiohttp.ClientSession,
    url: str,
    params: dict,
    retries: int = 3,
    backoff: float = 2.0,
) -> dict | None:
    """Fetch a URL with retry logic and exponential backoff."""
    for attempt in range(1, retries + 1):
        try:
            async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                if resp.status == 200:
                    return await resp.json()
                console.print(
                    f"  [yellow]⚠ Adzuna returned HTTP {resp.status} (attempt {attempt}/{retries})[/yellow]"
                )
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            console.print(
                f"  [yellow]⚠ Request error: {exc!r} (attempt {attempt}/{retries})[/yellow]"
            )
        if attempt < retries:
            await asyncio.sleep(backoff * attempt)
    return None


def _parse_adzuna_results(data: dict, source: str = "Glassdoor") -> List[Dict]:
    """Parse Adzuna API JSON into flat job dicts."""
    jobs: List[Dict] = []
    for result in data.get("results", []):
        company_name = (result.get("company", {}).get("display_name") or "").strip()
        if not company_name:
            continue
        jobs.append(
            {
                "company_name": company_name,
                "job_title": result.get("title", "").strip(),
                "job_location": result.get("location", {}).get("display_name", "United States"),
                "job_posted_date": result.get("created", ""),
                "job_url": result.get("redirect_url", ""),
                "source": source,
            }
        )
    return jobs


def _load_mock_data() -> List[Dict]:
    """Load bundled mock data as a fallback."""
    console.print("  [cyan]↳ Using bundled mock data (Glassdoor)[/cyan]")
    try:
        with open(GLASSDOOR_MOCK_FILE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as exc:
        console.print(f"  [red]✗ Failed to load mock data: {exc}[/red]")
        return []


async def scrape_glassdoor() -> List[Dict]:
    """
    Scrape Glassdoor‑style job postings via Adzuna API (page 2 offset).
    Returns a deduplicated list of job‑posting dicts.
    """
    app_id = os.getenv("ADZUNA_APP_ID", "")
    api_key = os.getenv("ADZUNA_API_KEY", "")

    if not app_id or not api_key:
        console.print("  [yellow]⚠ ADZUNA credentials not set — falling back to mock data[/yellow]")
        return _load_mock_data()

    all_jobs: List[Dict] = []
    api_available = True

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total} keywords"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Scraping Glassdoor (Adzuna)...", total=len(SEARCH_KEYWORDS))

        async with aiohttp.ClientSession() as session:
            for keyword in SEARCH_KEYWORDS:
                if not api_available:
                    break

                # Use page 2 to get a different slice of results
                url = f"{ADZUNA_BASE_URL}/{ADZUNA_COUNTRY}/search/2"
                params = {
                    "app_id": app_id,
                    "app_key": api_key,
                    "results_per_page": ADZUNA_RESULTS_PER_PAGE,
                    "what": keyword,
                    "content-type": "application/json",
                }

                data = await _fetch_with_retry(session, url, params)
                if data is None:
                    console.print("  [yellow]⚠ Adzuna API unavailable — switching to mock data[/yellow]")
                    api_available = False
                    break

                jobs = _parse_adzuna_results(data, source="Glassdoor")
                all_jobs.extend(jobs)
                progress.update(task, advance=1)

                await asyncio.sleep(0.5)

    if not api_available or len(all_jobs) == 0:
        return _load_mock_data()

    # Deduplicate by (company_name, job_title)
    seen = set()
    unique_jobs: List[Dict] = []
    for job in all_jobs:
        key = (job["company_name"].lower(), job["job_title"].lower())
        if key not in seen:
            seen.add(key)
            unique_jobs.append(job)

    console.print(f"  [green]✓ Glassdoor: {len(unique_jobs)} unique postings collected[/green]")
    return unique_jobs
