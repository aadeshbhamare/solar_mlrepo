import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

st.set_page_config(
    page_title="SolarSmart India — Level 1 & 2 Dashboard",
    page_icon="☀️",
    layout="wide",
)

ROOT = Path(__file__).resolve().parents[2]
MARKET_CSV = ROOT / "Problem_Statement" / "data" / "Solar Market and Sales Data.csv"
ROOFTOP_CSV = ROOT / "Problem_Statement" / "data" / "Rooftop Solar Generation Data.csv"
NEXT_DAY_CSV = ROOT / "Solution" / "Level2" / "Next Day Solar Inputs.csv"

FEATURE_NAMES = [
    "installed_capacity_kw",
    "previous_day_generation_kwh",
    "next_day_cloud_forecast_pct",
]


@st.cache_data
def load_csv(path_str: str):
    with Path(path_str).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def valid_generation(value):
    if value is None or str(value).strip() in ("", "-"):
        return None
    try:
        num = float(value)
    except ValueError:
        return None
    return num if math.isfinite(num) and num >= 0 else None


@st.cache_data
def clean_rooftop_data(rows):
    seen = set()
    dup_keys = []
    case_fixes = 0
    invalid_items = []
    zero_items = []
    cleaned = []

    for row in rows:
        sid = row["site_id"].strip()
        day = int(row["day_index"])
        raw_st = row["state"].strip()
        st_clean = raw_st.title()
        if raw_st != st_clean:
            case_fixes += 1

        key = (sid, day)
        if key in seen:
            dup_keys.append(key)
            continue
        seen.add(key)

        g = valid_generation(row["generation_kwh"])
        if g is None:
            invalid_items.append((sid, day, row["generation_kwh"] or "<blank>"))
        elif g == 0.0:
            zero_items.append(key)

        cleaned.append(
            {
                "site_id": sid,
                "state": st_clean,
                "city": row["city"].strip(),
                "day_index": day,
                "installed_capacity_kw": float(row["installed_capacity_kw"]),
                "generation_kwh": g,
                "next_day_cloud_forecast_pct": float(row["next_day_cloud_forecast_pct"]),
            }
        )

    cleaned.sort(key=lambda x: (x["site_id"], x["day_index"]))
    return cleaned, {
        "raw_count": len(rows),
        "unique_count": len(cleaned),
        "duplicates": dup_keys,
        "case_fixes": case_fixes,
        "invalid_items": invalid_items,
        "zero_items": zero_items,
    }


@st.cache_resource
def train_level2_model(raw_history):
    by_key = {}
    for row in raw_history:
        key = (row["site_id"], int(row["day_index"]))
        if key not in by_key:
            by_key[key] = row

    examples = []
    for (site, day), today in sorted(by_key.items()):
        tomorrow = by_key.get((site, day + 1))
        if tomorrow is None:
            continue
        known = valid_generation(today["generation_kwh"])
        target = valid_generation(tomorrow["generation_kwh"])
        if known is None or target is None:
            continue
        examples.append(
            {
                "site_id": site,
                "feature_day_index": day,
                "target_day_index": day + 1,
                "installed_capacity_kw": float(today["installed_capacity_kw"]),
                "previous_day_generation_kwh": known,
                "next_day_cloud_forecast_pct": float(today["next_day_cloud_forecast_pct"]),
                "target_generation_kwh": target,
            }
        )

    train = [r for r in examples if r["target_day_index"] <= 90]
    test = [r for r in examples if r["target_day_index"] >= 91]

    X_train = [[r[f] for f in FEATURE_NAMES] for r in train]
    y_train = [r["target_generation_kwh"] for r in train]
    X_test = [[r[f] for f in FEATURE_NAMES] for r in test]
    y_test = [r["target_generation_kwh"] for r in test]

    model = LinearRegression()
    model.fit(X_train, y_train)

    raw_pred = [float(p) for p in model.predict(X_test)]
    disp_pred = [max(0.0, p) for p in raw_pred]
    baseline_pred = [r["previous_day_generation_kwh"] for r in test]

    ranges = {
        f: (min(r[f] for r in train), max(r[f] for r in train)) for f in FEATURE_NAMES
    }

    return {
        "model": model,
        "train_count": len(train),
        "test_count": len(test),
        "model_mae": mean_absolute_error(y_test, disp_pred),
        "baseline_mae": mean_absolute_error(y_test, baseline_pred),
        "y_test": y_test,
        "disp_pred": disp_pred,
        "ranges": ranges,
    }


market_raw = load_csv(str(MARKET_CSV))
rooftop_raw = load_csv(str(ROOFTOP_CSV))
next_day_raw = load_csv(str(NEXT_DAY_CSV))
rooftop_clean, qa_info = clean_rooftop_data(rooftop_raw)
l2 = train_level2_model(rooftop_raw)

st.title("☀️ SolarSmart India — Level 1 & Level 2 Planning & Prediction Dashboard")
st.caption(
    "Author: **Aadesh Bhamare** (@aadeshbhamare) | Individual Submission | Learner Unique ID: `19894000011599300`"
)

tab1, tab2, tab3 = st.tabs(
    [
        "📊 Level 1: Market & Factory Planning (MW)",
        "🏠 Level 1: Rooftop Generation & QA (kWh)",
        "🤖 Level 2: Next-Day kWh Prediction (Linear Regression)",
    ]
)

with tab1:
    st.subheader("Section A — Regional Module Sales & P07 Factory Capacity Scenario")
    c1, c2, c3 = st.columns(3)
    conv = c1.slider("Pipeline Conversion (%)", 0, 100, 40, 1) / 100.0
    nameplate = c2.number_input("Proposed Nameplate (MW/year)", min_value=12.0, max_value=500.0, value=126.0, step=6.0)
    util = c3.slider("Factory Utilization (%)", 10, 100, 78, 1) / 100.0

    by_state = defaultdict(lambda: {"inst": 0.0, "sales": 0.0, "bkd": 0.0, "pip": 0.0})
    for r in market_raw:
        s = r["state"].strip().title()
        by_state[s]["inst"] += float(r["regional_new_rooftop_capacity_mw"])
        by_state[s]["sales"] += float(r["company_module_sales_mw"])
        if r["period_id"].strip().upper() == "P06":
            by_state[s]["bkd"] += float(r["confirmed_orders_next_month_mw"] or 0.0)
            by_state[s]["pip"] += float(r["qualified_pipeline_next_month_mw"] or 0.0)

    table_rows = []
    for s in ["Gujarat", "Rajasthan", "Maharashtra", "Uttar Pradesh"]:
        d = by_state[s]
        exp = d["bkd"] + conv * d["pip"]
        table_rows.append(
            {
                "State": s,
                "6-Period Installs (MW)": round(d["inst"], 2),
                "6-Period Sales (MW)": round(d["sales"], 2),
                "P07 Booked Orders (MW)": round(d["bkd"], 2),
                "P07 Pipeline (MW)": round(d["pip"], 2),
                "Expected P07 Sales (MW)": round(exp, 3),
            }
        )
    df_mkt = pd.DataFrame(table_rows)
    total_exp_sales = df_mkt["Expected P07 Sales (MW)"].sum()
    avail_output = nameplate * util / 12.0
    gap = total_exp_sales - avail_output

    m1, m2, m3 = st.columns(3)
    m1.metric("Expected P07 Sales", f"{total_exp_sales:.3f} MW")
    m2.metric("Monthly Factory Output", f"{avail_output:.3f} MW")
    m3.metric(
        "Potential Gap (Sales - Output)",
        f"{gap:+.3f} MW",
        delta="Shortfall" if gap > 0 else "Capacity Buffer",
        delta_color="inverse",
    )

    st.dataframe(df_mkt, width="stretch", hide_index=True)
    st.info(
        "Units reminder: Regional installs, module sales, and monthly output are in **MW**; nameplate capacity is **MW/year** (`÷ 12`). "
        "This planning scenario is NOT an ML forecast, and rooftop kWh does NOT predict module sales."
    )

with tab2:
    st.subheader("Section B — Data Quality Audit & Site Generation History")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Unique Site/Day Rows", f"{qa_info['unique_count']} / {qa_info['raw_count']}")
    q2.metric("Duplicates Removed", len(qa_info["duplicates"]))
    q3.metric("Invalid/Missing Readings", len(qa_info["invalid_items"]))
    q4.metric("True 0.0 kWh Preserved", len(qa_info["zero_items"]))

    sites = sorted({r["site_id"] for r in rooftop_clean})
    sel_site = st.selectbox("Select Rooftop Site", sites, index=sites.index("GJ01"))
    site_rows = [r for r in rooftop_clean if r["site_id"] == sel_site]
    valid_vals = [r["generation_kwh"] for r in site_rows if r["generation_kwh"] is not None]

    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Location", f"{site_rows[0]['city']}, {site_rows[0]['state']}")
    s2.metric("Installed Capacity", f"{site_rows[0]['installed_capacity_kw']:.1f} kW")
    s3.metric("Valid Generation Days", f"{len(valid_vals)} / {len(site_rows)}")
    s4.metric("Total / Avg Valid", f"{sum(valid_vals):.2f} kWh ({sum(valid_vals)/len(valid_vals):.2f}/d)")

    fig_g, ax_g = plt.subplots(figsize=(10, 3.4))
    ax_g.plot(
        [r["day_index"] for r in site_rows],
        [r["generation_kwh"] if r["generation_kwh"] is not None else float("nan") for r in site_rows],
        marker="o",
        markersize=3,
        color="#087F78",
    )
    ax_g.set_title(f"{sel_site} Historical Daily Generation (Missing Days Left Unplotted, Not Zero)")
    ax_g.set_xlabel("Day Index")
    ax_g.set_ylabel("Generation (kWh/day)")
    ax_g.grid(alpha=0.3)
    st.pyplot(fig_g)

with tab3:
    st.subheader("Next-Day Rooftop Generation Predictor (Single LinearRegression Model)")
    k1, k2, k3 = st.columns(3)
    k1.metric("Train / Holdout Split", f"{l2['train_count']} / {l2['test_count']} pairs")
    k2.metric("LinearRegression Holdout MAE", f"{l2['model_mae']:.2f} kWh")
    k3.metric(
        "Persistence Baseline MAE",
        f"{l2['baseline_mae']:.2f} kWh",
        delta=f"{l2['model_mae'] - l2['baseline_mae']:.2f} kWh",
        delta_color="inverse",
    )

    st.markdown("#### Interactive Day-Ahead Predictor")
    preset_sites = [r["site_id"] for r in next_day_raw]
    chosen = st.selectbox("Load Day-120 Request Preset", preset_sites, index=0)
    preset = next(r for r in next_day_raw if r["site_id"] == chosen)

    in1, in2, in3 = st.columns(3)
    cap_in = in1.number_input("Installed Capacity (kW)", min_value=0.1, max_value=100.0, value=float(preset["installed_capacity_kw"]), step=0.5)
    prev_in = in2.number_input("Previous-Day Generation (kWh)", min_value=0.0, max_value=500.0, value=float(preset["previous_day_generation_kwh"]), step=0.5)
    cloud_in = in3.slider("Next-Day Cloud Forecast (%)", 0.0, 100.0, float(preset["next_day_cloud_forecast_pct"]), 0.5)

    raw_est = float(l2["model"].predict([[cap_in, prev_in, cloud_in]])[0])
    disp_est = max(0.0, raw_est)
    st.success(f"**Predicted Next-Day Energy (`{chosen}`, Day 121): {disp_est:.2f} kWh** *(raw model value: {raw_est:.2f} kWh; clamped at >= 0 kWh)*")

    warns = []
    for fname, val in zip(FEATURE_NAMES, [cap_in, prev_in, cloud_in]):
        lo, hi = l2["ranges"][fname]
        if val < lo or val > hi:
            warns.append(f"`{fname}={val:.1f}` is outside training range `[{lo:.1f}, {hi:.1f}]`")
    if warns:
        st.warning("Out-of-range caution: " + "; ".join(warns))

    st.markdown("#### All 12 Sites — Day 121 Predictions (`Next Day Solar Inputs.csv`)")
    pred_rows = []
    for r in next_day_raw:
        feats = [float(r[f]) for f in FEATURE_NAMES]
        rp = float(l2["model"].predict([feats])[0])
        dp = max(0.0, rp)
        w = [
            f"{f}={v:.1f} outside [{l2['ranges'][f][0]:.1f}, {l2['ranges'][f][1]:.1f}]"
            for f, v in zip(FEATURE_NAMES, feats)
            if v < l2["ranges"][f][0] or v > l2["ranges"][f][1]
        ]
        pred_rows.append(
            {
                "Site ID": r["site_id"],
                "Target Day": int(r["last_observed_day_index"]) + 1,
                "Installed (kW)": float(r["installed_capacity_kw"]),
                "Day 120 (kWh)": float(r["previous_day_generation_kwh"]),
                "Cloud Forecast (%)": float(r["next_day_cloud_forecast_pct"]),
                "Predicted Day 121 (kWh)": round(dp, 2),
                "Validation Status": "; ".join(w) if w else "OK",
            }
        )
    st.dataframe(pd.DataFrame(pred_rows), width="stretch", hide_index=True)
