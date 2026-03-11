"""
Gemini Analyzer — Company analysis and pitch generation via Google Gemini API.

Uses Jinja2 templates for prompt construction and Gemini 1.5 Flash for AI analysis.
Includes rate limiting, retry logic, JSON fence stripping, and mock fallback.
"""

import asyncio
import json
import os
import re
import random
import time
from pathlib import Path
from typing import Optional

import google.generativeai as genai
from jinja2 import Environment, FileSystemLoader
from rich.console import Console
from rich.spinner import Spinner
from rich.live import Live

from config.settings import GEMINI_MODEL, PROJECT_ROOT

console = Console()

# ─── Prompts directory ──────────────────────────────────────────
PROMPTS_DIR = PROJECT_ROOT / "analysis" / "prompts"

# ─── Valid platforms ────────────────────────────────────────────
VALID_PLATFORMS = ["Appian", "Microsoft Power Platform", "OutSystems", "Mendix"]


def _strip_json_fences(text: str) -> str:
    """Remove markdown code fences (```json ... ```) from Gemini output."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*\n?", "", text)
    text = re.sub(r"\n?```\s*$", "", text)
    return text.strip()


def _default_analysis(company_name: str) -> dict:
    """Return safe default analysis values when Gemini is unavailable."""
    platform = random.choice(VALID_PLATFORMS)
    return {
        "legacy_pain_points": [
            "High maintenance costs for legacy Java/COBOL systems",
            "Slow release cycles due to manual QA processes",
            "Difficulty hiring and retaining legacy technology talent",
        ],
        "digital_transformation_score": random.randint(6, 9),
        "recommended_platform": platform,
        "automation_opportunities": [
            "Automated regression testing replacing manual QA",
            "Self-service reporting dashboards replacing manual report generation",
            "Workflow automation for legacy data processing pipelines",
        ],
        "estimated_cost_savings": f"${random.randint(3, 8) * 100},000 - ${random.randint(8, 15) * 100},000/year",
        "confidence_level": "Medium",
    }


def _default_pitch(company_name: str, analysis: dict) -> str:
    """Return a default pitch outline when Gemini is unavailable."""
    platform = analysis.get("recommended_platform", "Microsoft Power Platform")
    savings = analysis.get("estimated_cost_savings", "$500,000 - $1,000,000/year")
    pain_points = analysis.get("legacy_pain_points", [])
    pain_str = "; ".join(pain_points) if pain_points else "legacy system maintenance costs"

    return (
        f"SLIDE 1 — HOOK: {company_name} is spending millions maintaining legacy systems "
        f"that modern low-code platforms could replace in months, not years.\n\n"
        f"SLIDE 2 — THE PROBLEM:\n"
        f"• {pain_points[0] if len(pain_points) > 0 else 'Rising legacy maintenance costs'}\n"
        f"• {pain_points[1] if len(pain_points) > 1 else 'Manual QA bottlenecks slowing releases'}\n"
        f"• {pain_points[2] if len(pain_points) > 2 else 'Talent shortage for legacy technologies'}\n\n"
        f"SLIDE 3 — THE COST OF INACTION: Every quarter of delay adds $100K+ in technical debt "
        f"and risks losing market share to digitally transformed competitors.\n\n"
        f"SLIDE 4 — OUR SOLUTION: {platform} enables rapid application modernization "
        f"with visual development, automated testing, and seamless legacy integration.\n\n"
        f"SLIDE 5 — PROOF: A Fortune 500 company in {company_name}'s industry modernized "
        f"their claims processing system using {platform}, reducing processing time by 60%.\n\n"
        f"SLIDE 6 — ROI: Projected savings of {savings} within 12 months through "
        f"automated workflows, reduced QA overhead, and faster time-to-market.\n\n"
        f"SLIDE 7 — NEXT STEP: Schedule a 30-minute discovery call to map {company_name}'s "
        f"top 3 legacy processes to {platform} solutions — no commitment required."
    )


class GeminiAnalyzer:
    """Analyzes companies for digital transformation readiness using Google Gemini."""

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY", "")
        self.api_available = bool(api_key)

        if self.api_available:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel(GEMINI_MODEL)
        else:
            self.model = None
            console.print("  [yellow]⚠ GEMINI_API_KEY not set — analysis will use mock data[/yellow]")

        self.jinja_env = Environment(loader=FileSystemLoader(str(PROMPTS_DIR)))
        self._last_call_time: float = 0.0

    async def _rate_limit(self):
        """Enforce ≥1 second between Gemini API calls."""
        elapsed = time.time() - self._last_call_time
        if elapsed < 1.0:
            await asyncio.sleep(1.0 - elapsed)
        self._last_call_time = time.time()

    def _call_gemini(self, prompt: str) -> Optional[str]:
        """Synchronous Gemini API call (will be run in executor)."""
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as exc:
            console.print(f"  [yellow]⚠ Gemini API error: {exc}[/yellow]")
            return None

    async def analyze_company(self, company_profile: dict) -> dict:
        """
        Analyze a company's legacy tech situation using Gemini.

        Returns a dict with: legacy_pain_points, digital_transformation_score,
        recommended_platform, automation_opportunities, estimated_cost_savings,
        confidence_level.
        """
        company_name = company_profile.get("company_name", "Unknown")

        if not self.api_available:
            return _default_analysis(company_name)

        # Render Jinja2 template
        template = self.jinja_env.get_template("analyze_company.j2")
        prompt = template.render(
            company_name=company_name,
            industry=company_profile.get("industry", "Technology"),
            estimated_size=company_profile.get("estimated_size", "Unknown"),
            legacy_roles=company_profile.get("legacy_roles", []),
            legacy_job_count=company_profile.get("legacy_job_count", 0),
        )

        # Call Gemini with rate limiting
        await self._rate_limit()
        loop = asyncio.get_event_loop()
        raw = await loop.run_in_executor(None, self._call_gemini, prompt)

        if raw is None:
            return _default_analysis(company_name)

        # Parse JSON — attempt 1
        clean = _strip_json_fences(raw)
        try:
            result = json.loads(clean)
            return self._validate_analysis(result, company_name)
        except json.JSONDecodeError:
            pass

        # Retry once
        console.print(f"  [yellow]⚠ JSON parse failed for {company_name}, retrying...[/yellow]")
        await self._rate_limit()
        raw = await loop.run_in_executor(None, self._call_gemini, prompt)
        if raw:
            clean = _strip_json_fences(raw)
            try:
                result = json.loads(clean)
                return self._validate_analysis(result, company_name)
            except json.JSONDecodeError:
                pass

        console.print(f"  [yellow]⚠ Using default analysis for {company_name}[/yellow]")
        return _default_analysis(company_name)

    def _validate_analysis(self, result: dict, company_name: str) -> dict:
        """Ensure all required keys exist and values are valid."""
        defaults = _default_analysis(company_name)

        # Validate digital_transformation_score
        score = result.get("digital_transformation_score", defaults["digital_transformation_score"])
        if not isinstance(score, int) or score < 1 or score > 10:
            try:
                score = int(score)
                score = max(1, min(10, score))
            except (ValueError, TypeError):
                score = defaults["digital_transformation_score"]
        result["digital_transformation_score"] = score

        # Validate recommended_platform
        platform = result.get("recommended_platform", "")
        if platform not in VALID_PLATFORMS:
            result["recommended_platform"] = defaults["recommended_platform"]

        # Validate confidence_level
        conf = result.get("confidence_level", "")
        if conf not in ("High", "Medium", "Low"):
            result["confidence_level"] = defaults["confidence_level"]

        # Ensure lists exist
        for key in ("legacy_pain_points", "automation_opportunities"):
            if not isinstance(result.get(key), list) or len(result[key]) == 0:
                result[key] = defaults[key]

        # Ensure cost savings string
        if not result.get("estimated_cost_savings"):
            result["estimated_cost_savings"] = defaults["estimated_cost_savings"]

        return result

    async def generate_pitch_outline(self, company_profile: dict, analysis: dict) -> str:
        """
        Generate a personalized pitch deck outline using Gemini.

        Returns the pitch as a plain text string.
        """
        company_name = company_profile.get("company_name", "Unknown")

        if not self.api_available:
            return _default_pitch(company_name, analysis)

        # Render Jinja2 template
        template = self.jinja_env.get_template("generate_pitch.j2")
        prompt = template.render(
            company_name=company_name,
            industry=company_profile.get("industry", "Technology"),
            pain_points=analysis.get("legacy_pain_points", []),
            recommended_platform=analysis.get("recommended_platform", "Microsoft Power Platform"),
            automation_opportunities=analysis.get("automation_opportunities", []),
            estimated_cost_savings=analysis.get("estimated_cost_savings", "$500,000 - $1,000,000/year"),
        )

        # Call Gemini
        await self._rate_limit()
        loop = asyncio.get_event_loop()
        raw = await loop.run_in_executor(None, self._call_gemini, prompt)

        if raw and len(raw.strip()) > 50:
            return raw.strip()

        return _default_pitch(company_name, analysis)
