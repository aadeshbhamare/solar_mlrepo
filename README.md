# SolarSmart India — Level 1 & Level 2 Solution Repository

End-to-end **Level 1** (Sales & Operations Planning + Rooftop Generation QA/EDA) and **Level 2** (Next-Day Rooftop Energy ML Prediction + Interactive Power BI–Style Dashboard) for the **SolarSmart India — National Solar Energy Innovation Hackathon**.

**Author:** **Aadesh Bhamare** ([@aadeshbhamare](https://github.com/aadeshbhamare))  
**Entry Type:** Individual | **Learner Unique ID:** `19894000011599300`  
**Live Dashboard:** [https://solar1analysis.streamlit.app/](https://solar1analysis.streamlit.app/)  
**Repository:** [https://github.com/aadeshbhamare/solar_mlrepo](https://github.com/aadeshbhamare/solar_mlrepo)

---

## Fast Overview: Raw Data vs. Cleaned Data vs. Remaining Data

### Level 1 & Level 2 Data Pipeline Audit
| Dataset | Raw File (`data/raw/`) | Raw Rows | Duplicates Removed | Casing Fixes | Missing / Invalid Handled (Kept Unavailable) | True `0.0` Preserved | Cleaned File (`data/cleaned/`) | Remaining Clean / Valid Rows |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :---: |
| **Market & Sales (Level 1)** | `data/raw/Solar Market and Sales Data.csv` | `24` | `0` | `0` | `0` *(P01–P05 next-month columns intentionally blank)* | — | `data/cleaned/Solar_Market_and_Sales_Cleaned.csv` | **`24` rows** (`4` states × `6` periods) |
| **Rooftop Generation (Level 1 & 2)** | `data/raw/Rooftop Solar Generation Data.csv` | `1,443` | **`3`** (`GJ02 D20`, `RJ01 D64`, `MH01 D110`) | **`4`** (`GUJARAT`, `RAJASTHAN`, `maharashtra`, `uttar pradesh`) | **`9`** (`4` blank, `3` `-`, `2` `-8.0` kWh — never zeroed/imputed) | **`1`** (`UP03 D45`) | `data/cleaned/Rooftop_Solar_Generation_Cleaned.csv` | **`1,440` unique rows** (`1,431` valid kWh + `9` unavailable) |
| **Level 2 Consecutive Pairs (`D → D+1`)** | Derived from cleaned `Rooftop_Solar_Generation_Cleaned.csv` | `1,428` possible pairs | — | — | **`18` pairs excluded** (day `D` or `D+1` invalid) | Included in pairs | `data/cleaned/Level2_Train_Pairs.csv` & `Level2_Test_Holdout_Pairs.csv` | **`1,410` valid pairs** (`1,056` train `D+1<=90` / `354` test `D+1>=91`) |
| **Level 2 Inference Requests** | `data/raw/Next Day Solar Inputs.csv` | `12` | `0` | `0` | `0` invalid (`1` out-of-training-range caution: `RJ02` cloud `91.3% > 88.0%`) | — | `model_predictions/Day121_Next_Day_Predictions.csv` | **`12` Day-121 predictions** (`12` sites) |

Full row-by-row audit trail (with exact raw CSV line numbers): [`data/cleaned/Data_Quality_Change_Log.csv`](data/cleaned/Data_Quality_Change_Log.csv) (`17` logged items).

---

## Fast Overview: Results & Deliverables

### Level 1 — Market Planning & Rooftop EDA (`eda/` & `outputs/level1/`)
- **Regional Market Trends (`P01`–`P06`):** `143.52 MW` new regional installs and `28.24 MW` company module sales (`+27.5%` to `+28.0%` growth across all 4 states). **Maharashtra** leads (`9.75 MW`, `34.5%` share), followed by **Gujarat** (`7.36 MW`), **Uttar Pradesh** (`6.21 MW`), and **Rajasthan** (`4.92 MW`).
- **P07 Planning Scenario:**
  - *Starter defaults* (`35%` conversion, `120 MW/yr` nameplate, `75%` utilization): `7.835 MW` sales vs. `7.500 MW` monthly output → **`+0.335 MW` shortfall**.
  - *Edited scenario* (`40%` conversion, `126 MW/yr` nameplate, `78%` utilization): `8.040 MW` sales vs. `8.190 MW` monthly output → **`-0.150 MW` buffer**.
- **Selected Rooftop Site (`GJ01`, Ahmedabad, `3.5 kW`):** `119` valid days out of `120` (`day 13` missing, not zero), `1,438.34 kWh` total, `12.09 kWh/day` average.

### Level 2 — Next-Day Energy ML Prediction (`model_predictions/` & `outputs/level2/`)
- **Features (`FEATURE_NAMES`):** `installed_capacity_kw`, `previous_day_generation_kwh`, `next_day_cloud_forecast_pct` (predicting day `D+1` kWh from day `D`).
- **Chronological Evaluation (`target_day_index 91–120`, `354` rows):**
  - `LinearRegression` Holdout MAE: **`2.6543 kWh`**
  - Persistence Baseline (`tomorrow = today`) MAE: **`4.0537 kWh`** (`1.3994 kWh` / **`34.5%` lower MAE**)
- **Day-121 Predictions:** Validated positive capacity, `>= 0` prior generation, `0–100%` cloud cover, non-negative display clamping `max(0, raw)`, and training-range checks (flagging `RJ02` at `91.3%` cloud > `88.0%` training max; e.g., `GJ01` → `10.11 kWh`).

---

## Repository Structure

```text
solar_mlrepo/
├── README.md
├── .gitignore
├── data/
│   ├── raw/                                # Untouched supplied CSV datasets
│   │   ├── Solar Market and Sales Data.csv
│   │   ├── Rooftop Solar Generation Data.csv
│   │   └── Next Day Solar Inputs.csv
│   └── cleaned/                            # Cleaned CSVs, L2 train/test splits & QA change log
│       ├── Solar_Market_and_Sales_Cleaned.csv
│       ├── Rooftop_Solar_Generation_Cleaned.csv
│       ├── Level2_Train_Pairs.csv
│       ├── Level2_Test_Holdout_Pairs.csv
│       └── Data_Quality_Change_Log.csv
├── eda/                                    # Level 1 Market Planning & Rooftop EDA
│   ├── SolarSmart Level 1 - 19894000011599300.xlsx
│   ├── SolarSmart Dashboard Starter.ipynb
│   ├── Solar Market and Sales Data.csv
│   └── Rooftop Solar Generation Data.csv
├── model_predictions/                      # Level 2 Next-Day kWh LinearRegression & predictions
│   ├── SolarSmart Next Day Prediction Starter.ipynb
│   ├── Day121_Next_Day_Predictions.csv
│   ├── Rooftop Solar Generation Data.csv
│   ├── Next Day Solar Inputs.csv
│   ├── requirements.txt
│   └── Project Notes.docx
├── outputs/
│   ├── level1/                             # Level 1 HTML report & rendered screenshots
│   │   ├── SolarSmart Dashboard Starter.html
│   │   ├── output_full_report_screenshot.png
│   │   ├── output_clean_results_screenshot.png
│   │   ├── output_chart_1_market_and_factory_scenario.png
│   │   └── output_chart_2_rooftop_gj01_generation.png
│   └── level2/                             # Level 2 HTML report, screenshots & submission ZIP
│       ├── SolarSmart Next Day Prediction Starter.html
│       ├── SolarSmart_Level2_19894000011599300.zip
│       ├── output_full_report_screenshot.png
│       ├── output_clean_results_screenshot.png
│       ├── output_chart_1_model_vs_baseline.png
│       └── output_chart_2_day121_predictions.png
├── dashboard/                              # Optional Power BI-style Streamlit + Plotly app
│   ├── app.py
│   └── requirements.txt
├── docs/                                   # Official hackathon & data-quality Word guides
│   ├── SolarSmart Challenge Brief.docx
│   ├── Solar Data Guide.docx
│   ├── Checking Your Solar Data.docx
│   └── How to Open and Submit Your Project.docx
└── starters/                               # Untouched official starter files & requirements
    ├── SolarSmart Project Starter.xlsx
    ├── SolarSmart Dashboard Starter.ipynb
    ├── SolarSmart Next Day Prediction Starter.ipynb
    └── requirements.txt
```

---

## How to Run & Submit
1. **Level 1 Upload (Excel):** `eda/SolarSmart Level 1 - 19894000011599300.xlsx`
2. **Level 2 Upload (ZIP):** `outputs/level2/SolarSmart_Level2_19894000011599300.zip`
3. **Interactive Power BI–Style Dashboard:**
   - **Live App:** [https://solar1analysis.streamlit.app/](https://solar1analysis.streamlit.app/) *(Main file path: `dashboard/app.py`)*
   - **Run Locally:**
   ```powershell
   streamlit run dashboard/app.py
   ```
