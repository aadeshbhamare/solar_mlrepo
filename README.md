# SolarSmart India — Level 1 & Level 2 Solution Repository

Level 1 Sales & Operations Planning + Rooftop Generation Analysis and Level 2 Next-Day Solar Generation ML Prediction for the **SolarSmart India — National Solar Energy Innovation Hackathon**.

**Author:** **Aadesh Bhamare** ([@aadeshbhamare](https://github.com/aadeshbhamare))  
**Entry Type:** Individual  
**Learner Unique ID:** `19894000011599300`  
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
├── Problem_Statement_Level2/               # Supplied Level 2 starter, CSVs & requirements
│   ├── SolarSmart Next Day Prediction Starter.ipynb
│   ├── Rooftop Solar Generation Data.csv
│   ├── Next Day Solar Inputs.csv
│   └── requirements.txt
├── Solution/                               # Completed Level 1, Level 2 & Streamlit solutions
│   ├── Excel/
│   │   └── SolarSmart Level 1 - 19894000011599300.xlsx
│   ├── Python/
│   │   ├── SolarSmart Dashboard Starter.ipynb
│   │   ├── Solar Market and Sales Data.csv
│   │   └── Rooftop Solar Generation Data.csv
│   ├── Level2/
│   │   ├── SolarSmart Next Day Prediction Starter.ipynb
│   │   ├── Rooftop Solar Generation Data.csv
│   │   ├── Next Day Solar Inputs.csv
│   │   ├── requirements.txt
│   │   └── Project Notes.docx
│   └── Streamlit/
│       ├── app.py
│       └── requirements.txt
├── LEVEL1/                                 # Level 1 HTML export & output screenshots
│   ├── SolarSmart Dashboard Starter.html
│   ├── output_full_report_screenshot.png
│   ├── output_clean_results_screenshot.png
│   ├── output_chart_1_market_and_factory_scenario.png
│   └── output_chart_2_rooftop_gj01_generation.png
└── LEVEL2/                                 # Level 2 HTML, screenshots & submission ZIP
    ├── SolarSmart Next Day Prediction Starter.html
    ├── SolarSmart_Level2_19894000011599300.zip
    ├── output_full_report_screenshot.png
    ├── output_clean_results_screenshot.png
    ├── output_chart_1_model_vs_baseline.png
    └── output_chart_2_day121_predictions.png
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
1. **Level 1 — Excel (Recommended):** Upload `Solution/Excel/SolarSmart Level 1 - 19894000011599300.xlsx` (`Submission Guide` records `Entry type = Individual` and `LearnerID = 19894000011599300`) to the Level 1 activity in TrainerCentral.
2. **Level 1 — Python (Alternative):** Keep all 3 files inside `Solution/Python/` in one folder, open `Solution/Python/SolarSmart Dashboard Starter.ipynb`, and run **Restart & Run All**.
3. **Level 2 — Next-Day ML Prediction:**
   - Open `Solution/Level2/SolarSmart Next Day Prediction Starter.ipynb` (trains **one** `LinearRegression` on `1,056` pairs for target days `<= 90`, achieving **MAE = 2.65 kWh** on `354` holdout rows vs. **4.05 kWh** persistence baseline, and predicts Day 121 across all 12 sites with input validation and out-of-range cautions such as `RJ02` at `91.3%` cloud forecast).
   - Ready-to-upload ZIP for the Level 2 TrainerCentral activity: `LEVEL2/SolarSmart_Level2_19894000011599300.zip`.
4. **Interactive Power BI–Style Streamlit Dashboard (Optional Portfolio App):**
   - `Solution/Streamlit/app.py` (4 interactive tabs with Plotly charts, sidebar slicers, KPI ribbon, Rooftop QA & EDA, and Day-Ahead ML Simulator):
   ```powershell
   streamlit run Solution/Streamlit/app.py
   ```

---

### Author & Attribution
- **Created & Maintained by:** Aadesh Bhamare ([@aadeshbhamare](https://github.com/aadeshbhamare))
- **Submission Type:** Individual (`Learner Unique ID: 19894000011599300`)
- **Track:** SolarSmart India — National Solar Energy Innovation Hackathon (Level 1 & Level 2)

