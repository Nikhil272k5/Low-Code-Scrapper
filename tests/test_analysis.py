"""
Tests for analysis module — validates Gemini analyzer JSON parsing with mocked responses.
"""

import sys
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

# Ensure project root is on path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Patch env before importing analyzer
import os
os.environ.setdefault("GEMINI_API_KEY", "test_key_for_testing")

from analysis.gemini_analyzer import GeminiAnalyzer, _strip_json_fences, _default_analysis

REQUIRED_ANALYSIS_KEYS = {
    "legacy_pain_points",
    "digital_transformation_score",
    "recommended_platform",
    "automation_opportunities",
    "estimated_cost_savings",
    "confidence_level",
}

SAMPLE_COMPANY = {
    "company_name": "TestCorp",
    "industry": "Financial Technology",
    "estimated_size": "1001-5000 employees",
    "legacy_roles": ["Legacy Java Developer", "COBOL Developer"],
    "legacy_job_count": 4,
}

MOCK_GEMINI_RESPONSE = json.dumps(
    {
        "legacy_pain_points": [
            "High cost of maintaining legacy Java monolith",
            "Manual regression testing bottleneck",
            "Inability to rapidly launch new fintech products",
        ],
        "digital_transformation_score": 8,
        "recommended_platform": "OutSystems",
        "automation_opportunities": [
            "Automated compliance reporting",
            "Self-service client onboarding portal",
            "Automated regression testing suite",
        ],
        "estimated_cost_savings": "$600,000 - $1,200,000/year",
        "confidence_level": "High",
    }
)


def test_strip_json_fences_plain():
    """Plain JSON should pass through unchanged."""
    raw = '{"key": "value"}'
    assert _strip_json_fences(raw) == raw


def test_strip_json_fences_with_backticks():
    """JSON wrapped in ```json ... ``` should be cleaned."""
    raw = '```json\n{"key": "value"}\n```'
    assert _strip_json_fences(raw) == '{"key": "value"}'


def test_default_analysis_has_all_keys():
    """Default/mock analysis must contain all required keys."""
    result = _default_analysis("TestCorp")
    for key in REQUIRED_ANALYSIS_KEYS:
        assert key in result, f"Missing key: {key}"
    assert 1 <= result["digital_transformation_score"] <= 10
    assert result["recommended_platform"] in ("Appian", "Microsoft Power Platform", "OutSystems", "Mendix")
    assert result["confidence_level"] in ("High", "Medium", "Low")


@pytest.mark.asyncio
async def test_analyze_company_with_mocked_gemini():
    """Analyze should parse a valid mocked Gemini JSON response correctly."""
    analyzer = GeminiAnalyzer()

    # Mock the internal _call_gemini to return our sample response
    with patch.object(analyzer, "_call_gemini", return_value=MOCK_GEMINI_RESPONSE):
        analyzer.api_available = True
        result = await analyzer.analyze_company(SAMPLE_COMPANY)

    for key in REQUIRED_ANALYSIS_KEYS:
        assert key in result, f"Missing key: {key}"

    assert result["digital_transformation_score"] == 8
    assert result["recommended_platform"] == "OutSystems"
    assert result["confidence_level"] == "High"
    assert len(result["legacy_pain_points"]) == 3
    assert len(result["automation_opportunities"]) == 3


@pytest.mark.asyncio
async def test_analyze_company_handles_bad_json():
    """Analyze should fall back to defaults when Gemini returns invalid JSON."""
    analyzer = GeminiAnalyzer()

    with patch.object(analyzer, "_call_gemini", return_value="this is not valid json at all"):
        analyzer.api_available = True
        result = await analyzer.analyze_company(SAMPLE_COMPANY)

    # Should get default values
    for key in REQUIRED_ANALYSIS_KEYS:
        assert key in result, f"Missing key: {key}"
    assert 1 <= result["digital_transformation_score"] <= 10
