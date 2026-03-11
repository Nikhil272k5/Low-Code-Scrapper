#!/usr/bin/env python3
"""
Low-Code Opportunity Hunter — Main Entry Point

Usage:
    python run_agent.py

This script validates environment configuration, then runs the full
lead-generation pipeline: Scrape → Enrich → Analyze → Export.
"""

import asyncio
import sys
from pathlib import Path

import nest_asyncio

nest_asyncio.apply()

# Ensure the project root is on sys.path so imports work correctly
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

console = Console()


def _validate_env():
    """Check that .env exists and essential keys are set."""
    env_path = PROJECT_ROOT / ".env"

    if not env_path.exists():
        console.print(
            Panel(
                "[bold red]ERROR: .env file not found![/bold red]\n\n"
                "Please create a .env file in the project root with your API keys.\n"
                "You can copy the template:  [cyan]cp .env.example .env[/cyan]\n\n"
                "Required keys:\n"
                "  • GEMINI_API_KEY  — get one free at https://aistudio.google.com/app/apikey\n"
                "  • ADZUNA_APP_ID   — get one free at https://developer.adzuna.com/\n"
                "  • ADZUNA_API_KEY  — same Adzuna developer account\n\n"
                "Optional keys:\n"
                "  • HUNTER_API_KEY  — https://hunter.io/api-key (25 free req/month)\n"
                "  • CLEARBIT_API_KEY — https://clearbit.com/",
                title="⚙️  Setup Required",
                border_style="red",
            )
        )
        sys.exit(1)

    load_dotenv(env_path)

    import os

    gemini_key = os.getenv("GEMINI_API_KEY", "")
    if not gemini_key:
        console.print(
            Panel(
                "[bold red]ERROR: GEMINI_API_KEY is not set in .env![/bold red]\n\n"
                "Get a free key at: [link]https://aistudio.google.com/app/apikey[/link]\n"
                "Then add it to your .env file:\n"
                "  GEMINI_API_KEY=your_key_here",
                title="🔑 Missing API Key",
                border_style="red",
            )
        )
        sys.exit(1)

    console.print("  [green]✓ Environment validated[/green]")


def main():
    """Main entry point."""
    console.print(
        Panel(
            "[bold green]🚀 Low-Code Opportunity Hunter[/bold green]\n"
            "[dim]Automated lead generation for low-code consulting[/dim]",
            border_style="green",
        )
    )
    console.print("[dim]This will take 3-7 minutes. Scraping → Enriching → Analyzing → Exporting[/dim]\n")

    # Validate environment
    _validate_env()

    # Import and run pipeline
    from pipeline.orchestrator import run_pipeline

    asyncio.run(run_pipeline())

    console.print(
        "\n[bold green]✅ Done! Check output/leads.csv for your 20 high-intent leads.[/bold green]"
    )


if __name__ == "__main__":
    main()
