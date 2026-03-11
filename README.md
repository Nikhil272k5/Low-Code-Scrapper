# Low-Code Opportunity Hunter 🎯

An automated AI-powered lead generation agent that identifies companies struggling with **Legacy Debt** (old Java stacks, COBOL mainframes, manual QA processes), enriches their data, analyzes them for Digital Transformation readiness using **Google Gemini AI**, and generates personalized **Value Proposition pitch outlines** — all exported into a final CSV of **20 high-intent leads**.

## What This Does

1. **Scrapes** job boards (via Adzuna API) for companies hiring legacy technology roles (Java EE, COBOL, Mainframe, Manual QA).
2. **Enriches** each company with domain, industry, size, and contact info (via Clearbit + Hunter.io).
3. **Analyzes** each company's digital transformation readiness and generates a personalized consulting pitch (via Google Gemini 1.5 Flash).

---

## Prerequisites

- **Python 3.10** or higher
- **pip** (Python package manager)
- **API Keys** (see Step 2 below)

---

## Step-by-Step Setup

### Step 1: Clone / Download the Project

```bash
cd low_code_hunter
```

### Step 2: Get Your API Keys

| Service | Purpose | Get Key |
|---------|---------|---------|
| **Gemini API** (required) | AI analysis & pitch generation | [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) |
| **Adzuna API** (recommended) | Job board search | [developer.adzuna.com](https://developer.adzuna.com/) |
| **Clearbit Autocomplete** | Company enrichment | Free — no key needed |
| **Hunter.io** (optional) | Email & company details | [hunter.io/api-key](https://hunter.io/api-key) |

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure API Keys

```bash
# Copy the template
cp .env.example .env

# Edit .env with your actual keys
# At minimum, set GEMINI_API_KEY
```

Your `.env` file should look like:

```env
GEMINI_API_KEY=your_gemini_api_key_here
ADZUNA_APP_ID=your_app_id
ADZUNA_API_KEY=your_adzuna_key
HUNTER_API_KEY=your_hunter_key    # optional
```

### Step 5: Run the Agent

```bash
python run_agent.py
```

You'll see a rich CLI output:

```
🚀 Low-Code Opportunity Hunter
Automated lead generation for low-code consulting

[Step 1/7] Scraping Indeed...         ████████████ 8 keywords scraped
[Step 2/7] Scraping Glassdoor...      ████████████ 8 keywords scraped
[Step 3/7] Aggregating companies...   ✓ 15 unique companies with legacy signals
[Step 4/7] Enriching companies...     ████████████ 15/15 companies enriched
[Step 5/7] Analyzing with Gemini...   ████████████ 15/15 companies analyzed
[Step 6/7] Generating pitches...      ████████████ 15/15 pitch outlines generated
[Step 7/7] Exporting CSV...           ✓ 20 leads exported to output/leads.csv

✅ Done! Check output/leads.csv for your 20 high-intent leads.
```

### Step 6: Get Your Results

Open `output/leads.csv` in Excel, Google Sheets, or any CSV viewer. The file contains 20 rows with 17 columns including:

- Company name, domain, industry, size
- Legacy job count and roles being hired
- Digital transformation score (1-10)
- Recommended low-code platform
- Estimated annual cost savings
- Full personalized pitch outline

---

## Running Tests

```bash
python -m pytest tests/ -v
```

This runs 3 test suites:
- **test_scraper.py** — Validates mock data loading and field completeness
- **test_enrichment.py** — Tests company enrichment returns valid profiles
- **test_analysis.py** — Tests Gemini JSON parsing with mocked responses

---

## Troubleshooting

| Error | Solution |
|-------|----------|
| `.env file not found` | Copy `.env.example` to `.env` and add your keys |
| `GEMINI_API_KEY is not set` | Get a free key from [aistudio.google.com](https://aistudio.google.com/app/apikey) |
| `Adzuna API unavailable` | The system will auto-fallback to bundled mock data |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` |
| `Empty CSV / 0 leads` | Check your internet connection; mock fallback should still produce data |
| `Excel shows garbled text` | The CSV uses UTF-8-BOM encoding — open with "UTF-8" encoding selected |

---

## How to Demo This (2-Minute Script)

1. **Open terminal** in the `low_code_hunter` directory
2. **Run**: `python run_agent.py`
3. **Narrate** as each pipeline step completes (scraping, enriching, analyzing)
4. **Open** `output/leads.csv` in Excel/Google Sheets
5. **Highlight**:
   - The `digital_transformation_score` column (AI-generated urgency scores)
   - The `value_proposition` column (personalized pitch outlines per company)
   - The `estimated_annual_savings` column (ROI projections)
6. **Key message**: "This agent automates the entire lead research process — from finding companies with legacy debt to generating custom consulting pitches — in under 5 minutes."

---

## Project Structure

```
low_code_hunter/
├── .env.example              # API key template
├── .env                      # Your API keys (gitignored)
├── requirements.txt          # Python dependencies
├── README.md                 # This file
├── run_agent.py              # Single entry point
├── config/
│   └── settings.py           # Constants & configuration
├── scraper/
│   ├── indeed_scraper.py     # Adzuna-based job scraper (Indeed source)
│   ├── glassdoor_scraper.py  # Adzuna-based job scraper (Glassdoor source)
│   └── mock_data/
│       ├── indeed_mock.json  # 30 realistic fallback entries
│       └── glassdoor_mock.json
├── enrichment/
│   └── company_enricher.py   # Clearbit + Hunter.io enrichment
├── analysis/
│   ├── gemini_analyzer.py    # Gemini AI analysis & pitch generation
│   └── prompts/
│       ├── analyze_company.j2  # Company analysis prompt template
│       └── generate_pitch.j2  # Pitch outline prompt template
├── pipeline/
│   └── orchestrator.py       # Master 7-step async pipeline
├── output/
│   └── leads.csv             # Auto-generated final deliverable
└── tests/
    ├── test_scraper.py
    ├── test_enrichment.py
    └── test_analysis.py
```

---

## License

This project is for educational and demonstration purposes.
