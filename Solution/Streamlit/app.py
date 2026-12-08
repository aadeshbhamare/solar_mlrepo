"""SolarSmart India — Interactive Level 1 & Level 2 Planning & Prediction Dashboard."""

import csv
import math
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

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_L1_DIR = REPO_ROOT / "Problem_Statement" / "data"
DATA_L2_DIR = REPO_ROOT / "Problem_Statement" / "Level2"
FEATURE_NAMES = [
    "installed_capacity_kw",
    "previous_day_generation_kwh",
    "next_day_cloud_forecast_pct",
]


def _valid_generation(value):
    if value is None or str(value).strip() in ("", "-"):
        return None
    try:
        result = float(value)
    except ValueError:
        return None
    return result if math.isfinite(result) and result >= 0 else None


@st.cache_data
def load_datasets():
    market_df = pd.read_csv(DATA_L1_DIR / "Solar Market and Sales Data.csv")
    market_df["state"] = market_df["state"].astype(str).str.strip().str.title()

    with (DATA_L2_DIR / "Rooftop Solar Generation Data.csv").open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        raw_rooftop = list(csv.DictReader(f))

    with (DATA_L2_DIR / "Next Day Solar Inputs.csv").open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        next_day_inputs = list(csv.DictReader(f))

    seen = {}
    dup_count = 0
    invalid_count = 0
    zero_count = 0
    case_fixes = 0
    cleaned_rows = []
    for row in raw_rooftop:
        site = row["site_id"].strip()
        day = int(row["day_index"])
        raw_state = row["state"].strip()
        clean_state = raw_state.title()
        if raw_state != clean_state:
            case_fixes += 1
        key = (site, day)
        if key in seen:
            dup_count += 1
            continue
        seen[key] = row
        val = _valid_generation(row["generation_kwh"])
        if val is None:
            invalid_count += 1
        elif val == 0.0:
            zero_count += 1
        cleaned_rows.append(
            {
                "site_id": site,
                "state": clean_state,
                "city": row["city"].strip(),
                "day_index": day,
                "installed_capacity_kw": float(row["installed_capacity_kw"]),
                "generation_kwh": val,
                "next_day_cloud_forecast_pct": float(row["next_day_cloud_forecast_pct"]),
            }
        )

    rooftop_df = pd.DataFrame(cleaned_rows).sort_values(["site_id", "day_index"])
    qa_stats = {
        "raw_rows": len(raw_rooftop),
        "unique_rows": len(rooftop_df),
        "duplicates_removed": dup_count,
        "state_case_fixes": case_fixes,
        "invalid_missing": invalid_count,
        "true_zeros_kept": zero_count,
    }
    return market_df, rooftop_df, next_day_inputs, qa_stats


@st.cache_resource
def train_level2_model(rooftop_df: pd.DataFrame):
    by_key = {
        (r.site_id, int(r.day_index)): r
        for r in rooftop_df.itertuples(index=False)
    }
    examples = []
    for (site, day), today in sorted(by_key.items()):
        tomorrow = by_key.get((site, day + 1))
        if tomorrow is None:
            continue
        if today.generation_kwh is None or tomorrow.generation_kwh is None:
            continue
        if math.isnan(today.generation_kwh) or math.isnan(tomorrow.generation_kwh):
            continue
        examples.append(
            {
                "site_id": site,
                "feature_day_index": day,
                "target_day_index": day + 1,
                "installed_capacity_kw": float(today.installed_capacity_kw),
                "previous_day_generation_kwh": float(today.generation_kwh),
                "next_day_cloud_forecast_pct": float(today.next_day_cloud_forecast_pct),
                "target_generation_kwh": float(tomorrow.generation_kwh),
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

    raw_preds = model.predict(X_test)
    clipped_preds = [max(0.0, float(p)) for p in raw_preds]
    baseline_preds = [r["previous_day_generation_kwh"] for r in test]

    metrics = {
        "train_n": len(train),
        "test_n": len(test),
        "model_mae": mean_absolute_error(y_test, clipped_preds),
        "baseline_mae": mean_absolute_error(y_test, baseline_preds),
        "y_test": y_test,
        "y_pred": clipped_preds,
    }
    ranges = {
        name: (min(r[name] for r in train), max(r[name] for r in train))
        for name in FEATURE_NAMES
    }
    return model, metrics, ranges


def predict_single(cap_kw, prev_kwh, cloud_pct, model, ranges):
    feats = {
        "installed_capacity_kw": cap_kw,
        "previous_day_generation_kwh": prev_kwh,
        "next_day_cloud_forecast_pct": cloud_pct,
    }
    warnings = []
    for name in FEATURE_NAMES:
        lo, hi = ranges[name]
        if feats[name] < lo or feats[name] > hi:
            warnings.append(f"{name}={feats[name]:.2f} outside training range [{lo:.2f}, {hi:.2f}]")
    raw_pred = float(model.predict([[feats[n] for n in FEATURE_NAMES]])[0])
    display_pred = max(0.0, raw_pred)
    if raw_pred < 0:
        warnings.append(f"Raw estimate ({raw_pred:.2f} kWh) clipped to 0.00 kWh physical floor.")
    return display_pred, raw_pred, warnings


market_df, rooftop_df, next_day_inputs, qa_stats = load_datasets()
model, l2_metrics, train_ranges = train_level2_model(rooftop_df)

st.title("SolarSmart India — Level 1 & Level 2 Analytics Dashboard")
st.caption(
    "Author: Aadesh Bhamare (@aadeshbhamare) | Entry Type: Individual | Learner ID: 19894000011599300"
)

tab1, tab2, tab3 = st.tabs(
    [
        "Level 1: Market & Factory Planning (MW)",
        "Level 1: Rooftop Generation & QA (kW / kWh)",
        "Level 2: Next-Day kWh Predictor (Linear Regression)",
    ]
)

with tab1:
    st.subheader("Regional Module Sales & P07 Factory Capacity Scenario")
    c1, c2, c3 = st.columns(3)
    conv_pct = c1.slider("Pipeline conversion (%)", 0, 100, 40, 5)
    nameplate = c2.number_input("Proposed nameplate (MW/year)", min_value=12.0, max_value=500.0, value=126.0, step=6.0)
    util_pct = c3.slider("Factory utilization (%)", 10, 100, 78, 1)

    conv_frac = conv_pct / 100.0
    util_frac = util_pct / 100.0

    hist = market_df.groupby("state", as_index=False).agg(
        six_period_new_installs_mw=("regional_new_rooftop_capacity_mw", "sum"),
        six_period_company_sales_mw=("company_module_sales_mw", "sum"),
    )
    p06 = market_df[market_df["period_id"] == "P06"][
        ["state", "confirmed_orders_next_month_mw", "qualified_pipeline_next_month_mw"]
    ].rename(
        columns={
            "confirmed_orders_next_month_mw": "booked_p07_mw",
            "qualified_pipeline_next_month_mw": "pipeline_p07_mw",
        }
    )
    summary = hist.merge(p06, on="state")
    summary["expected_p07_sales_mw"] = summary["booked_p07_mw"] + conv_frac * summary["pipeline_p07_mw"]

    total_sales = summary["expected_p07_sales_mw"].sum()
    avail_output = nameplate * util_frac / 12.0
    gap = total_sales - avail_output

    m1, m2, m3 = st.columns(3)
    m1.metric("Expected P07 Sales (MW)", f"{total_sales:.3f}")
    m2.metric("Available Monthly Output (MW)", f"{avail_output:.3f}")
    m3.metric("Gap: Sales - Output (MW)", f"{gap:+.3f}", delta="Shortfall" if gap > 0 else "Capacity Buffer", delta_color="inverse")

    st.dataframe(summary.round(3), width="stretch", hide_index=True)
    st.info("Planning scenario only (MW / MW per year) — not an ML forecast and separate from rooftop kWh.")

with tab2:
    st.subheader("Rooftop Data Quality & Historical Generation")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Duplicates Removed", qa_stats["duplicates_removed"])
    q2.metric("State Case Fixes", qa_stats["state_case_fixes"])
    q3.metric("Missing/Invalid Kept NaN", qa_stats["invalid_missing"])
    q4.metric("True 0.0 kWh Preserved", qa_stats["true_zeros_kept"])

    site_sel = st.selectbox("Select rooftop site", sorted(rooftop_df["site_id"].unique()))
    sdf = rooftop_df[rooftop_df["site_id"] == site_sel].sort_values("day_index")
    valid_vals = sdf["generation_kwh"].dropna()

    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Location", f"{sdf['city'].iloc[0]}, {sdf['state'].iloc[0]}")
    s2.metric("Installed Capacity", f"{sdf['installed_capacity_kw'].iloc[0]:.1f} kW")
    s3.metric("Valid Days", f"{len(valid_vals)} / {len(sdf)}")
    s4.metric("Total / Avg Valid", f"{valid_vals.sum():.1f} kWh ({valid_vals.mean():.2f}/d)")

    fig, ax = plt.subplots(figsize=(10, 3.5))
    ax.plot(sdf["day_index"], sdf["generation_kwh"], marker="o", markersize=3, color="#087F78")
    ax.set_title(f"{site_sel} Historical Daily Generation (Days 1–120)")
    ax.set_xlabel("Relative Day Index")
    ax.set_ylabel("Generation (kWh/day)")
    ax.grid(alpha=0.3)
    st.pyplot(fig)

with tab3:
    st.subheader("Next-Day Generation Predictor (Single Linear Regression Model)")
    l1, l2, l3, l4 = st.columns(4)
    l1.metric("Training Pairs (Days <= 90)", l2_metrics["train_n"])
    l2.metric("Holdout Pairs (Days 91–120)", l2_metrics["test_n"])
    l3.metric("Linear Regression MAE", f"{l2_metrics['model_mae']:.3f} kWh")
    l4.metric("Persistence Baseline MAE", f"{l2_metrics['baseline_mae']:.3f} kWh")

    st.markdown("#### Interactive Day-121 / Custom Forecast")
    req_map = {r["site_id"]: r for r in next_day_inputs}
    preset_site = st.selectbox("Load Day-120 request from Next Day Solar Inputs.csv", list(req_map.keys()))
    preset = req_map[preset_site]

    in1, in2, in3 = st.columns(3)
    cap_in = in1.number_input("Installed Capacity (kW)", min_value=0.1, value=float(preset["installed_capacity_kw"]), step=0.5)
    prev_in = in2.number_input("Previous Day Generation (kWh)", min_value=0.0, value=float(preset["previous_day_generation_kwh"]), step=0.5)
    cloud_in = in3.slider("Next-Day Cloud Forecast (%)", 0.0, 100.0, float(preset["next_day_cloud_forecast_pct"]), 0.5)

    pred_kwh, raw_kwh, warns = predict_single(cap_in, prev_in, cloud_in, model, train_ranges)
    st.success(f"**Predicted Next-Day Generation ({preset_site}):** `{pred_kwh:.2f} kWh`")
    for w in warns:
        st.warning(w)

    # All 12 Day-121 predictions table
    rows_121 = []
    for r in next_day_inputs:
        p, _, w_list = predict_single(
            float(r["installed_capacity_kw"]),
            float(r["previous_day_generation_kwh"]),
            float(r["next_day_cloud_forecast_pct"]),
            model,
            train_ranges,
        )
        rows_121.append(
            {
                "site_id": r["site_id"],
                "target_day": int(r["last_observed_day_index"]) + 1,
                "installed_kw": float(r["installed_capacity_kw"]),
                "day120_kwh": float(r["previous_day_generation_kwh"]),
                "cloud_forecast_pct": float(r["next_day_cloud_forecast_pct"]),
                "predicted_day121_kwh": round(p, 2),
                "range_check": "; ".join(w_list) if w_list else "OK",
            }
        )
    st.dataframe(pd.DataFrame(rows_121), width="stretch", hide_index=True)
