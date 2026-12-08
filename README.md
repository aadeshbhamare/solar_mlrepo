# SolarSmart India — Level 1 Solution Repository

Level 1 Sales & Operations Planning and Rooftop Generation Analysis for the **SolarSmart India — National Solar Energy Innovation Hackathon**.

## Repository Structure

```text
solar_mlrepo/
├── README.md
├── .gitignore
├── docs/                                   # Official challenge & data-quality Word guides
│   ├── SolarSmart Challenge Brief.docx
│   ├── Solar Data Guide.docx
│   ├── Checking Your Solar Data.docx
│   └── How to Open and Submit Your Project.docx
├── data/                                   # Untouched raw supplied CSV datasets
│   ├── Solar Market and Sales Data.csv
│   └── Rooftop Solar Generation Data.csv
├── starter/                                # Untouched official starter files
│   ├── SolarSmart Project Starter.xlsx
│   └── SolarSmart Dashboard Starter.ipynb
├── solution_excel/                         # Recommended Level 1 Spreadsheet submission
│   └── SolarSmart Level 1 - Solution.xlsx
└── solution_python/                        # Basic Python alternative (self-contained folder)
    ├── SolarSmart Dashboard Starter.ipynb
    ├── Solar Market and Sales Data.csv
    └── Rooftop Solar Generation Data.csv
```

## Key Findings & Results

### Section A — Market & Manufacturing Planning (`Market Analysis`)
- **Regional Trends (`P01`–`P06`):** Total 6-period regional installs = `143.52 MW`; company module sales = `28.24 MW`. All four markets grew `27.5%`–`28.0%` from `P01` to `P06`, with **Maharashtra** leading (`9.75 MW` sales, `34.5%` share; `2.00 MW` P07 booked + `1.40 MW` pipeline), followed by **Gujarat** (`7.36 MW`), **Uttar Pradesh** (`6.21 MW`), and **Rajasthan** (`4.92 MW`).
- **Planning Scenario (`P07`):**
  - **Starter Baseline** (`35%` conversion, `120.0 MW/year` nameplate, `75%` utilization): `7.835 MW` expected sales vs. `7.500 MW` monthly output → **`+0.335 MW` shortfall**.
  - **Edited Scenario** (`40%` conversion, `126.0 MW/year` nameplate, `78%` utilization): `8.040 MW` expected sales vs. `8.190 MW` monthly output → **`-0.150 MW` capacity buffer**.
  - **Unit Distinction:** Product sales & monthly factory output are in **MW**, nameplate rate is in **MW/year** (`× utilization ÷ 12`), and rooftop installations/generation are in **kW** and **kWh**.

### Section B — Rooftop Generation & Data Quality (`Solar Generation`)
- **Data Quality Checks Applied (`Rooftop Solar Generation Data.csv`, `1,443` raw rows → `1,440` unique site/day rows):**
  1. Removed `3` duplicate `(site_id, day_index)` records (`GJ02` day 20, `RJ01` day 64, `MH01` day 110).
  2. Standardized `4` mixed-case state labels (`GUJARAT`, `RAJASTHAN`, `maharashtra`, `uttar pradesh`).
  3. Treated `9` invalid readings (blank, `-`, and `-8.0` kWh) as missing rather than `0`.
  4. Preserved `1` legitimate `0.00 kWh` reading (`UP03` day 45).
  5. Sorted `day_index` ascending (`1`–`120`) and kept `next_day_cloud_forecast_pct` on day `D` as the `D+1` forecast rather than measured `D+1` weather/output.
- **Selected Site (`GJ01` — Ahmedabad, Gujarat):** `3.5 kW` installed capacity, `119` valid days (`day 13` missing), `1,438.34 kWh` total valid energy, `12.09 kWh/day` average.

## How to Run & Submit

1. **Spreadsheet Path (Recommended):**
   - Open `solution_excel/SolarSmart Level 1 - Solution.xlsx`.
   - Enter your Learner ID (or Team ID, Lead Learner ID, and member roster) in the `Submission Guide` tab.
   - Save a clearly named copy (e.g., `SolarSmart Level 1 - <Learner ID>.xlsx`) and upload to TrainerCentral.
2. **Python Path (Alternative):**
   - Keep all 3 files inside `solution_python/` in the same folder.
   - Open `solution_python/SolarSmart Dashboard Starter.ipynb` in Jupyter Notebook / JupyterLab / VS Code, update `<ENTER YOUR LEARNER ID>` in Cell 0, and run **Kernel → Restart & Run All**. (Uses Python standard library `csv`/`collections` with optional `matplotlib` charts.)
   - Zip the 3 files inside `solution_python/` for upload if submitting the Python path.
