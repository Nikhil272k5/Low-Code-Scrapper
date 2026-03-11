"""
Low-Code Opportunity Hunter — Centralised Configuration & Constants
"""
from pathlib import Path

# ─── Project Root ───────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ─── Search Keywords (Legacy Debt Signals) ──────────────────────
SEARCH_KEYWORDS = [
    "Legacy Java Developer",
    "Manual QA Engineer",
    "Mainframe Developer",
    "COBOL Developer",
    "Manual Test Engineer",
    "Legacy Systems Engineer",
    "Java EE Developer",
    "Selenium Manual QA",
]

# ─── Job Board Sources ──────────────────────────────────────────
JOB_BOARDS = ["indeed", "glassdoor"]

# ─── Thresholds ─────────────────────────────────────────────────
# If a company appears N or more times in job postings → high legacy‐debt signal
LEGACY_SIGNAL_THRESHOLD = 2

# Target lead count for the final CSV
TARGET_LEADS = 20

# Max companies to carry forward after aggregation (trim to TARGET_LEADS after scoring)
MAX_CANDIDATES = 30

# ─── Gemini AI ──────────────────────────────────────────────────
GEMINI_MODEL = "gemini-2.0-flash"

# ─── Adzuna API ─────────────────────────────────────────────────
ADZUNA_BASE_URL = "https://api.adzuna.com/v1/api/jobs"
ADZUNA_COUNTRY = "us"
ADZUNA_RESULTS_PER_PAGE = 50

# ─── Output ─────────────────────────────────────────────────────
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_CSV = OUTPUT_DIR / "leads.csv"

# ─── Mock Data ──────────────────────────────────────────────────
MOCK_DATA_DIR = PROJECT_ROOT / "scraper" / "mock_data"
INDEED_MOCK_FILE = MOCK_DATA_DIR / "indeed_mock.json"
GLASSDOOR_MOCK_FILE = MOCK_DATA_DIR / "glassdoor_mock.json"

# ─── CSV Columns (exact order) ──────────────────────────────────
CSV_COLUMNS = [
    "rank",
    "company_name",
    "domain",
    "industry",
    "estimated_size",
    "primary_contact_email",
    "linkedin_url",
    "legacy_job_count",
    "legacy_roles_hiring",
    "digital_transformation_score",
    "recommended_platform",
    "top_automation_opportunity",
    "estimated_annual_savings",
    "confidence_level",
    "value_proposition",
    "source_job_boards",
    "date_scraped",
]
