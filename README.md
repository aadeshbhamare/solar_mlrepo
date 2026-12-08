# SolarSmart India — Level 1 & Level 2 Solution Repository

Sales & Operations Planning, Rooftop Generation Analysis (**Level 1**), and Next-Day Rooftop Energy Prediction (**Level 2**) for the **SolarSmart India — National Solar Energy Innovation Hackathon**.

**Author:** **Aadesh Bhamare** ([@aadeshbhamare](https://github.com/aadeshbhamare))  
**Entry Type:** Individual  
**Learner Unique ID:** `19894000011599300`  
**Repository:** [https://github.com/aadeshbhamare/solar_mlrepo](https://github.com/aadeshbhamare/solar_mlrepo)

## Repository Structure

```text
solar_mlrepo/
├── README.md
├── .gitignore
├── Problem_Statement/                                  # Official problem files, raw data & starters
│   ├── docs/                                           # Level 1 Word guides
│   ├── data/                                           # Level 1 raw CSV datasets
│   ├── starter/                                        # Level 1 untouched starters
│   └── Level2/                                         # Level 2 raw CSVs, requirements & starter
│       ├── Next Day Solar Inputs.csv
│       ├── Rooftop Solar Generation Data.csv
│       ├── requirements.txt
│       └── SolarSmart Next Day Prediction Starter.ipynb
├── Solution/
│   ├── Excel/
│   │   └── SolarSmart Level 1 - 19894000011599300.xlsx # Ready-to-upload Level 1 Excel workbook
│   ├── Python/                                         # Level 1 Python alternative
│   │   ├── SolarSmart Dashboard Starter.ipynb
│   │   ├── Solar Market and Sales Data.csv
│   │   └── Rooftop Solar Generation Data.csv
│   ├── Level2/                                         # Level 2 ML solution & submission ZIP
│   │   ├── SolarSmart Next Day Prediction Starter.ipynb
│   │   ├── Rooftop Solar Generation Data.csv
│   │   ├── Next Day Solar Inputs.csv
│   │   ├── requirements.txt
│   │   ├── Project Notes.docx
│   │   └── SolarSmart Level 2 - 19894000011599300.zip
│   └── Streamlit/                                      # Interactive Level 1 & 2 Streamlit app
│       ├── app.py
│       └── requirements.txt
├── LEVEL1/                                             # Level 1 HTML export & screenshots
└── LEVEL2/                                             # Level 2 HTML export & screenshots
    ├── SolarSmart Next Day Prediction Starter.html
    ├── output_full_report_screenshot.png
    ├── output_clean_results_screenshot.png
    ├── output_chart_1_mae_and_actual_vs_pred.png
    └── output_chart_2_day121_predictions.png
```

## Key Results Summary

### Level 1 — Market & Rooftop Analysis
- **Regional Trends (`P01`–`P06`):** Total 6-period new installs = `143.52 MW`; company sales = `28.24 MW`. All four markets grew `27.5%`–`28.0%`, led by **Maharashtra** (`9.75 MW`, `34.5%` share).
- **P07 Scenario:** Starter defaults (`35% / 120 MW/yr / 75%`) → `7.835 MW` sales vs. `7.500 MW` output (`+0.335 MW` shortfall). Edited scenario (`40% / 126 MW/yr / 78%`) → `8.040 MW` sales vs. `8.190 MW` output (`-0.150 MW` buffer).
- **Rooftop QA & Site `GJ01`:** Removed `3` duplicates (`GJ02` d20, `RJ01` d64, `MH01` d110), standardized `4` state case typos, excluded `9` invalid/missing readings (retaining `UP03` d45 `0.00 kWh`). `GJ01` (`3.5 kW`) delivered `1,438.34 kWh` across `119` valid days (`12.09 kWh/day` avg).

### Level 2 — Next-Day kWh Prediction (`LinearRegression`)
- **Dataset & Chronological Split:** `1,410` valid `(site, D) → (site, D+1)` pairs (`1,056` training pairs with `target_day_index <= 90`; `354` holdout pairs with `target_day_index >= 91`).
- **Trained Model (`sklearn.linear_model.LinearRegression`):**
  - `installed_capacity_kw`: `+2.0343` (train range `[3.00, 15.00]`)
  - `previous_day_generation_kwh`: `+0.2886` (train range `[0.00, 61.68]`)
  - `next_day_cloud_forecast_pct`: `-0.1757` (train range `[0.00, 88.00]`)
  - Intercept: `8.0587 kWh`
- **Holdout Evaluation (Days `91–120`, `n = 354`):**
  - **Linear Regression MAE:** **`2.654 kWh`** (clipped `>= 0 kWh`)
  - **Persistence Baseline MAE (`tomorrow = today`):** **`4.054 kWh`** (`+1.399 kWh` / `34.5%` lower error vs. baseline)
- **Day-121 Predictions (`Next Day Solar Inputs.csv`):**
  - Highlighted site **`GJ01`**: `10.11 kWh` (given `3.5 kW`, Day-120 `11.35 kWh`, cloud forecast `47.5%`).
  - Range validation flagged **`RJ02`** (`next_day_cloud_forecast_pct = 91.3%` outside training `[0.00%, 88.00%]`, predicted `11.75 kWh`).

## How to Run & Submit
1. **Level 1 Upload:** Submit `Solution/Excel/SolarSmart Level 1 - 19894000011599300.xlsx` to the Level 1 activity in TrainerCentral.
2. **Level 2 Upload:** Submit `Solution/Level2/SolarSmart Level 2 - 19894000011599300.zip` (contains the completed `.ipynb`, both CSVs, `requirements.txt`, `Project Notes.docx`, and `output_clean_results_screenshot.png`) to the Level 2 activity in TrainerCentral.
3. **Interactive Streamlit Dashboard (Optional Demo):**
   ```powershell
   cd Solution/Streamlit
   streamlit run app.py
   ```
