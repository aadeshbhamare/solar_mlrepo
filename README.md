# SolarSmart India — Level 1 Solution Repository

Level 1 Sales & Operations Planning and Rooftop Generation Analysis for the **SolarSmart India — National Solar Energy Innovation Hackathon**.

**Author:** **Aadesh Bhamare** ([@aadeshbhamare](https://github.com/aadeshbhamare))  
**Repository:** [https://github.com/aadeshbhamare/solar_mlrepo](https://github.com/aadeshbhamare/solar_mlrepo)

## Repository Structure

```text
solar_mlrepo/
├── README.md
├── .gitignore
├── Problem_Statement/                      # All supplied problem guides, raw data & starters
│   ├── docs/
│   │   ├── SolarSmart Challenge Brief.docx
│   │   ├── Solar Data Guide.docx
│   │   ├── Checking Your Solar Data.docx
│   │   └── How to Open and Submit Your Project.docx
│   ├── data/
│   │   ├── Solar Market and Sales Data.csv
│   │   └── Rooftop Solar Generation Data.csv
│   └── starter/
│       ├── SolarSmart Project Starter.xlsx
│       └── SolarSmart Dashboard Starter.ipynb
├── Solution/                               # Completed Level 1 solutions
│   ├── Excel/
│   │   └── SolarSmart Level 1 - 19894000011599300.xlsx
│   └── Python/
│       ├── SolarSmart Dashboard Starter.ipynb
│       ├── Solar Market and Sales Data.csv
│       └── Rooftop Solar Generation Data.csv
└── LEVEL1/                                 # HTML export & rendered output screenshots
    ├── SolarSmart Dashboard Starter.html
    ├── output_full_report_screenshot.png
    ├── output_clean_results_screenshot.png
    ├── output_chart_1_market_and_factory_scenario.png
    └── output_chart_2_rooftop_gj01_generation.png
```

## Scope Clarification (Level 1 vs. Level 2)
- **Data Cleaning & Missing Values (Required in Level 1):**
  - Remove duplicate `(site_id, day_index)` keys (`GJ02` day 20, `RJ01` day 64, `MH01` day 110).
  - Standardize inconsistent state casing (`GUJARAT`, `RAJASTHAN`, `maharashtra`, `uttar pradesh`).
  - Leave missing/invalid readings (blank, `-`, `-8.0` kWh) **unavailable** rather than imputing/replacing them with made-up values or zero, while preserving legitimate `0.0` kWh (`UP03` day 45).
- **Descriptive Summary / Light EDA & Planning Scenario (Required in Level 1):**
  - Compare regional P01–P06 trends, evaluate the P07 sales-vs.-factory-output scenario using editable conversion/nameplate/utilization assumptions, summarize a selected rooftop site (`GJ01`) with a table/chart, and write a 3–6 line decision/limitations note.
- **ML Model Predictions (NOT in Level 1 — Level 2 only):**
  - The brief explicitly states: *"Machine Learning is introduced in Level 2, not required here"* and *"A planning scenario is NOT a Machine Learning forecast, and rooftop generation does NOT predict module sales."* Next-day kWh prediction is added separately in **Level 2**.

## How to Run & Submit
1. **Excel (Recommended):** Open `Solution/Excel/SolarSmart Level 1 - 19894000011599300.xlsx` (already pre-filled with Individual entry & Learner ID `19894000011599300` on `Submission Guide`) and upload directly to TrainerCentral.
2. **Python (Alternative):** Keep all 3 files inside `Solution/Python/` in one folder, open `SolarSmart Dashboard Starter.ipynb` (pre-filled with Individual entry & Learner ID `19894000011599300`), run **Restart & Run All**, and zip those 3 files for upload.

---

### Author & Attribution
- **Created & Maintained by:** Aadesh Bhamare ([@aadeshbhamare](https://github.com/aadeshbhamare))
- **Entry Type:** Individual
- **Learner ID (TrainerCentral Unique ID):** `19894000011599300`
- **Track:** SolarSmart India — National Solar Energy Innovation Hackathon (Level 1)

