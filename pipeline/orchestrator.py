"""
Pipeline Orchestrator — Master async pipeline for the Low-Code Opportunity Hunter.

Coordinates: Scrape → Aggregate → Enrich → Analyze → Pitch → Score → Export.
"""

import asyncio
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.table import Table

from config.settings import (
    LEGACY_SIGNAL_THRESHOLD,
    TARGET_LEADS,
    MAX_CANDIDATES,
    OUTPUT_DIR,
    OUTPUT_CSV,
    CSV_COLUMNS,
)
from scraper.indeed_scraper import scrape_indeed
from scraper.glassdoor_scraper import scrape_glassdoor
from enrichment.company_enricher import enrich_company
from analysis.gemini_analyzer import GeminiAnalyzer

console = Console()


# ─── Helpers ────────────────────────────────────────────────────


def _aggregate_companies(all_jobs: list[dict]) -> list[dict]:
    """
    Group job postings by company_name. Return a list of company dicts
    sorted by legacy_job_count descending, filtered by threshold.
    """
    company_map: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"roles": set(), "sources": set(), "count": 0}
    )

    for job in all_jobs:
        name = job["company_name"].strip()
        key = name.lower()
        entry = company_map[key]
        entry["display_name"] = name
        entry["roles"].add(job.get("job_title", ""))
        entry["sources"].add(job.get("source", "Indeed"))
        entry["count"] += 1

    # Filter and sort
    companies = []
    for _key, data in company_map.items():
        if data["count"] >= LEGACY_SIGNAL_THRESHOLD:
            companies.append(
                {
                    "company_name": data["display_name"],
                    "legacy_job_count": data["count"],
                    "legacy_roles": sorted(data["roles"]),
                    "sources": sorted(data["sources"]),
                }
            )

    companies.sort(key=lambda c: c["legacy_job_count"], reverse=True)
    return companies[:MAX_CANDIDATES]


async def _enrich_batch(companies: list[dict], batch_size: int = 5) -> list[dict]:
    """Enrich companies in batches of `batch_size` to avoid rate limits."""
    enriched: list[dict] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total} companies"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Enriching companies...", total=len(companies))

        for i in range(0, len(companies), batch_size):
            batch = companies[i : i + batch_size]
            coros = [
                enrich_company(
                    c["company_name"],
                    legacy_job_count=c["legacy_job_count"],
                    legacy_roles=c["legacy_roles"],
                )
                for c in batch
            ]
            profiles = await asyncio.gather(*coros, return_exceptions=True)

            for comp, profile in zip(batch, profiles):
                if isinstance(profile, Exception):
                    console.print(f"  [yellow]⚠ Enrichment failed for {comp['company_name']}: {profile}[/yellow]")
                    continue
                if not profile.domain:
                    console.print(f"  [yellow]⚠ Skipping {comp['company_name']} — no domain found[/yellow]")
                    continue
                enriched.append(
                    {
                        **profile.model_dump(),
                        "sources": comp["sources"],
                    }
                )
                progress.update(task, advance=1)

            # Small delay between batches
            await asyncio.sleep(0.3)

        # Ensure progress bar shows completed
        progress.update(task, completed=len(companies))

    return enriched


async def _analyze_all(analyzer: GeminiAnalyzer, enriched: list[dict]) -> list[dict]:
    """Run Gemini analysis on each enriched company."""
    analyzed: list[dict] = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total} companies"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Analyzing with Gemini...", total=len(enriched))

        for company in enriched:
            analysis = await analyzer.analyze_company(company)
            company["analysis"] = analysis
            analyzed.append(company)
            progress.update(task, advance=1)

    return analyzed


async def _generate_pitches(analyzer: GeminiAnalyzer, analyzed: list[dict]) -> list[dict]:
    """Generate pitch outlines for each analyzed company."""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total} pitches"),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Generating pitches...", total=len(analyzed))

        for company in analyzed:
            pitch = await analyzer.generate_pitch_outline(company, company["analysis"])
            company["pitch"] = pitch
            progress.update(task, advance=1)

    return analyzed


def _score_and_rank(analyzed: list[dict]) -> list[dict]:
    """Score leads and return top TARGET_LEADS."""
    for company in analyzed:
        analysis = company.get("analysis", {})
        legacy_count = company.get("legacy_job_count", 0)
        dt_score = analysis.get("digital_transformation_score", 5)
        company["final_score"] = (legacy_count * 0.4) + (dt_score * 0.6)

    analyzed.sort(key=lambda c: c["final_score"], reverse=True)
    return analyzed[:TARGET_LEADS]


def _export_to_csv(leads: list[dict]) -> Path:
    """Export leads to CSV with all 17 required columns."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()

    rows = []
    for rank, lead in enumerate(leads, start=1):
        analysis = lead.get("analysis", {})
        auto_opps = analysis.get("automation_opportunities", [])
        rows.append(
            {
                "rank": rank,
                "company_name": lead.get("company_name", ""),
                "domain": lead.get("domain", ""),
                "industry": lead.get("industry", ""),
                "estimated_size": lead.get("estimated_size", ""),
                "primary_contact_email": lead.get("primary_contact_email", ""),
                "linkedin_url": lead.get("linkedin_url", ""),
                "legacy_job_count": lead.get("legacy_job_count", 0),
                "legacy_roles_hiring": ", ".join(lead.get("legacy_roles", [])),
                "digital_transformation_score": analysis.get("digital_transformation_score", 5),
                "recommended_platform": analysis.get("recommended_platform", ""),
                "top_automation_opportunity": auto_opps[0] if auto_opps else "",
                "estimated_annual_savings": analysis.get("estimated_cost_savings", ""),
                "confidence_level": analysis.get("confidence_level", "Medium"),
                "value_proposition": lead.get("pitch", ""),
                "source_job_boards": ", ".join(lead.get("sources", ["Indeed"])),
                "date_scraped": today,
            }
        )

    df = pd.DataFrame(rows, columns=CSV_COLUMNS)
    df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
    return OUTPUT_CSV


def _print_summary(leads: list[dict]):
    """Print a rich summary table of the top leads."""
    table = Table(title="🎯 Top 20 High-Intent Leads", show_lines=True)
    table.add_column("#", style="bold cyan", width=3)
    table.add_column("Company", style="bold white", min_width=20)
    table.add_column("Industry", style="dim")
    table.add_column("Legacy Jobs", justify="center", style="red")
    table.add_column("DT Score", justify="center", style="green")
    table.add_column("Platform", style="yellow")
    table.add_column("Savings", style="magenta")

    for i, lead in enumerate(leads, start=1):
        analysis = lead.get("analysis", {})
        table.add_row(
            str(i),
            lead.get("company_name", ""),
            lead.get("industry", ""),
            str(lead.get("legacy_job_count", 0)),
            str(analysis.get("digital_transformation_score", "")),
            analysis.get("recommended_platform", ""),
            analysis.get("estimated_cost_savings", ""),
        )

    console.print()
    console.print(table)


# ─── Main Pipeline ──────────────────────────────────────────────


async def run_pipeline():
    """Execute the full lead-generation pipeline."""

    # STEP 1: Scrape Indeed
    console.print("\n[bold cyan][Step 1/7] Scraping Indeed...[/bold cyan]")
    indeed_jobs = await scrape_indeed()
    console.print(f"  [green]✓ {len(indeed_jobs)} postings from Indeed[/green]")

    # STEP 2: Scrape Glassdoor
    console.print("\n[bold cyan][Step 2/7] Scraping Glassdoor...[/bold cyan]")
    glassdoor_jobs = await scrape_glassdoor()
    console.print(f"  [green]✓ {len(glassdoor_jobs)} postings from Glassdoor[/green]")

    # STEP 3: Aggregate by company
    console.print("\n[bold cyan][Step 3/7] Aggregating companies...[/bold cyan]")
    all_jobs = indeed_jobs + glassdoor_jobs
    companies = _aggregate_companies(all_jobs)
    console.print(f"  [green]✓ {len(companies)} unique companies with legacy signals (threshold ≥ {LEGACY_SIGNAL_THRESHOLD})[/green]")

    if not companies:
        console.print("[red]✗ No companies found above threshold. Check search keywords or mock data.[/red]")
        return

    # STEP 4: Enrich companies
    console.print("\n[bold cyan][Step 4/7] Enriching companies...[/bold cyan]")
    enriched = await _enrich_batch(companies)
    console.print(f"  [green]✓ {len(enriched)} companies enriched[/green]")

    if not enriched:
        console.print("[red]✗ No companies could be enriched. Check API keys.[/red]")
        return

    # STEP 5: Analyze with Gemini
    console.print("\n[bold cyan][Step 5/7] Analyzing with Gemini...[/bold cyan]")
    analyzer = GeminiAnalyzer()
    analyzed = await _analyze_all(analyzer, enriched)
    console.print(f"  [green]✓ {len(analyzed)} companies analyzed[/green]")

    # STEP 6: Generate pitches
    console.print("\n[bold cyan][Step 6/7] Generating pitches...[/bold cyan]")
    with_pitches = await _generate_pitches(analyzer, analyzed)
    console.print(f"  [green]✓ {len(with_pitches)} pitch outlines generated[/green]")

    # STEP 7: Score, rank & export
    console.print("\n[bold cyan][Step 7/7] Exporting CSV...[/bold cyan]")
    leads = _score_and_rank(with_pitches)
    csv_path = _export_to_csv(leads)
    console.print(f"  [green]✓ {len(leads)} leads exported to {csv_path}[/green]")

    # Print summary table
    _print_summary(leads)
