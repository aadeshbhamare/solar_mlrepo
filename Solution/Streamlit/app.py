import csv
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

st.set_page_config(
    page_title="SolarSmart India — Executive BI & ML Dashboard",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Power BI-inspired styling
st.markdown(
    """
    <style>
    .stApp { background-color: #F3F6FA; }
    .pbi-header {
        background: linear-gradient(120deg, #102D41 0%, #087F78 100%);
        padding: 1.15rem 1.5rem;
        border-radius: 10px;
        color: #FFFFFF;
        margin-bottom: 1rem;
        box-shadow: 0 4px 12px rgba(16, 45, 65, 0.14);
    }
    .pbi-header h1 { margin: 0; font-size: 1.65rem; font-weight: 700; color: #FFFFFF; }
    .pbi-header p { margin: 0.3rem 0 0 0; font-size: 0.9rem; color: #E2F4F2; }
    .kpi-card {
        background: #FFFFFF;
        border-radius: 8px;
        padding: 0.9rem 1rem;
        border-left: 4px solid #087F78;
        box-shadow: 0 2px 8px rgba(16, 45, 65, 0.06);
        height: 100%;
    }
    .kpi-card.amber { border-left-color: #F4A261; }
    .kpi-card.navy { border-left-color: #102D41; }
    .kpi-card.coral { border-left-color: #E76F51; }
    .kpi-label { font-size: 0.78rem; color: #526373; font-weight: 600; text-transform: uppercase; letter-spacing: 0.03em; }
    .kpi-value { font-size: 1.45rem; font-weight: 700; color: #102D41; margin: 0.18rem 0; }
    .kpi-sub { font-size: 0.78rem; color: #087F78; font-weight: 500; }
    .kpi-sub.warn { color: #D1492F; }
    .section-card {
        background: #FFFFFF;
        border-radius: 8px;
        padding: 0.85rem 1rem;
        box-shadow: 0 2px 8px rgba(16, 45, 65, 0.05);
        margin-bottom: 0.75rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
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

PBI_PALETTE = {
    "Maharashtra": "#102D41",
    "Gujarat": "#087F78",
    "Uttar Pradesh": "#F4A261",
    "Rajasthan": "#E76F51",
}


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
    dup_rows = []
    case_fixes = []
    invalid_rows = []
    zero_rows = []
    cleaned = []

    for row in rows:
        sid = row["site_id"].strip()
        day = int(row["day_index"])
        raw_st = row["state"].strip()
        st_clean = raw_st.title()
        if raw_st != st_clean:
            case_fixes.append((sid, day, raw_st, st_clean))

        key = (sid, day)
        if key in seen:
            dup_rows.append((sid, day))
            continue
        seen.add(key)

        g = valid_generation(row["generation_kwh"])
        if g is None:
            invalid_rows.append((sid, day, row["generation_kwh"] or "<blank>"))
        elif g == 0.0:
            zero_rows.append((sid, day))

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
    return pd.DataFrame(cleaned), {
        "raw_count": len(rows),
        "unique_count": len(cleaned),
        "duplicates": dup_rows,
        "case_fixes": case_fixes,
        "invalid_rows": invalid_rows,
        "zero_rows": zero_rows,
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
                "state": today["state"].strip().title(),
                "feature_day_index": day,
                "target_day_index": day + 1,
                "installed_capacity_kw": float(today["installed_capacity_kw"]),
                "previous_day_generation_kwh": known,
                "next_day_cloud_forecast_pct": float(today["next_day_cloud_forecast_pct"]),
                "target_generation_kwh": target,
            }
        )

    df_ex = pd.DataFrame(examples)
    train_df = df_ex[df_ex["target_day_index"] <= 90].copy()
    test_df = df_ex[df_ex["target_day_index"] >= 91].copy()

    model = LinearRegression()
    X_tr = np.asarray(train_df[FEATURE_NAMES], dtype=float)
    y_tr = np.asarray(train_df["target_generation_kwh"], dtype=float)
    X_te = np.asarray(test_df[FEATURE_NAMES], dtype=float)
    model.fit(X_tr, y_tr)

    raw_pred = model.predict(X_te)
    test_df["predicted_kwh"] = [max(0.0, float(p)) for p in raw_pred]
    test_df["baseline_kwh"] = test_df["previous_day_generation_kwh"]
    test_df["abs_err_model"] = (test_df["target_generation_kwh"] - test_df["predicted_kwh"]).abs()
    test_df["abs_err_base"] = (test_df["target_generation_kwh"] - test_df["baseline_kwh"]).abs()

    ranges = {f: (float(train_df[f].min()), float(train_df[f].max())) for f in FEATURE_NAMES}

    return {
        "model": model,
        "examples_df": df_ex,
        "train_count": len(train_df),
        "test_df": test_df,
        "model_mae": mean_absolute_error(test_df["target_generation_kwh"], test_df["predicted_kwh"]),
        "baseline_mae": mean_absolute_error(test_df["target_generation_kwh"], test_df["baseline_kwh"]),
        "ranges": ranges,
    }


def kpi_card(col, label, value, sub, style="", warn=False):
    sub_cls = "kpi-sub warn" if warn else "kpi-sub"
    col.markdown(
        f'<div class="kpi-card {style}"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div><div class="{sub_cls}">{sub}</div></div>',
        unsafe_allow_html=True,
    )


# Load data
market_raw = load_csv(str(MARKET_CSV))
rooftop_raw = load_csv(str(ROOFTOP_CSV))
next_day_raw = load_csv(str(NEXT_DAY_CSV))

mkt_df = pd.DataFrame(market_raw)
for col in [
    "regional_new_rooftop_capacity_mw",
    "company_module_sales_mw",
    "confirmed_orders_next_month_mw",
    "qualified_pipeline_next_month_mw",
]:
    mkt_df[col] = pd.to_numeric(mkt_df[col], errors="coerce")
mkt_df["state"] = mkt_df["state"].str.strip().str.title()

roof_df, qa = clean_rooftop_data(rooftop_raw)
l2 = train_level2_model(rooftop_raw)

# Sidebar Power BI Slicer Pane
with st.sidebar:
    st.markdown("### 🎛️ Slicers & Planning Controls")
    all_states = ["Maharashtra", "Gujarat", "Uttar Pradesh", "Rajasthan"]
    sel_states = st.multiselect("State Market Slicer", all_states, default=all_states)
    if not sel_states:
        sel_states = all_states

    avail_sites = sorted(roof_df[roof_df["state"].isin(sel_states)]["site_id"].unique())
    default_idx = avail_sites.index("GJ01") if "GJ01" in avail_sites else 0
    sel_site = st.selectbox("Rooftop Site Slicer", avail_sites, index=default_idx)
    day_range = st.slider("Rooftop Day Window", 1, 120, (1, 120))

    st.divider()
    st.markdown("### 🏭 Level 1 Factory Scenario")
    preset_mode = st.radio(
        "Scenario Preset",
        ["Edited Scenario (40% / 126 / 78%)", "Starter Baseline (35% / 120 / 75%)", "Custom"],
        index=0,
    )
    if preset_mode.startswith("Edited"):
        conv_pct, nameplate, util_pct = 40, 126.0, 78
    elif preset_mode.startswith("Starter"):
        conv_pct, nameplate, util_pct = 35, 120.0, 75
    else:
        conv_pct = st.slider("Pipeline Conversion (%)", 0, 100, 40, 1)
        nameplate = st.number_input("Factory Nameplate (MW/yr)", 12.0, 500.0, 126.0, 6.0)
        util_pct = st.slider("Factory Utilization (%)", 10, 100, 78, 1)

    conv_frac = conv_pct / 100.0
    util_frac = util_pct / 100.0

    st.divider()
    st.caption(
        "**Attribution:** Individual\n\n"
        "**Name:** Aadesh Bhamare\n\n"
        "**Learner ID:** `19894000011599300`"
    )

# Compute filtered Market KPIs
filt_mkt = mkt_df[mkt_df["state"].isin(sel_states)]
p06_mkt = filt_mkt[filt_mkt["period_id"] == "P06"]
total_sales_6p = filt_mkt["company_module_sales_mw"].sum()
total_booked_p07 = p06_mkt["confirmed_orders_next_month_mw"].sum()
total_pipe_p07 = p06_mkt["qualified_pipeline_next_month_mw"].sum()
exp_p07_sales = total_booked_p07 + conv_frac * total_pipe_p07
avail_monthly_output = nameplate * util_frac / 12.0
gap_mw = exp_p07_sales - avail_monthly_output

# Compute selected site KPIs
site_df = roof_df[
    (roof_df["site_id"] == sel_site)
    & (roof_df["day_index"] >= day_range[0])
    & (roof_df["day_index"] <= day_range[1])
].copy()
site_valid = site_df["generation_kwh"].dropna()
site_req = next(r for r in next_day_raw if r["site_id"] == sel_site)
site_req_feats = np.asarray([[float(site_req[f]) for f in FEATURE_NAMES]], dtype=float)
site_day121_pred = max(0.0, float(l2["model"].predict(site_req_feats)[0]))

# Header Banner
st.markdown(
    """
    <div class="pbi-header">
        <h1>☀️ SolarSmart India — Sales, Rooftop Analytics & Next-Day ML Dashboard</h1>
        <p>Interactive Power BI-Style Decision Suite (Level 1 Market & Rooftop QA + Level 2 Linear Regression Forecast) &nbsp;|&nbsp; Aadesh Bhamare (ID: 19894000011599300)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# Executive KPI Row
k1, k2, k3, k4, k5 = st.columns(5)
kpi_card(
    k1,
    "6-Period Module Sales",
    f"{total_sales_6p:.2f} MW",
    f"{len(sel_states)} state(s) selected | P01–P06",
    style="navy",
)
kpi_card(
    k2,
    "Expected P07 Sales vs Output",
    f"{exp_p07_sales:.2f} / {avail_monthly_output:.2f} MW",
    f"Gap: {gap_mw:+.3f} MW ({'Shortfall' if gap_mw > 0 else 'Buffer'})",
    style="coral" if gap_mw > 0 else "",
    warn=(gap_mw > 0),
)
site_avg_txt = f"{site_valid.mean():.2f} kWh/d" if len(site_valid) > 0 else "N/A (no valid days)"
kpi_card(
    k3,
    f"{sel_site} Valid Generation",
    f"{site_valid.sum():,.1f} kWh",
    f"{len(site_valid)}/{len(site_df)} valid days ({site_avg_txt})",
    style="amber",
)
kpi_card(
    k4,
    "Level 2 Holdout MAE",
    f"{l2['model_mae']:.2f} kWh",
    f"34.5% better than baseline ({l2['baseline_mae']:.2f} kWh)",
)
kpi_card(
    k5,
    f"{sel_site} Day-121 Forecast",
    f"{site_day121_pred:.2f} kWh",
    f"Day 120: {float(site_req['previous_day_generation_kwh']):.2f} kWh | Cloud: {float(site_req['next_day_cloud_forecast_pct']):.1f}%",
    style="navy",
)

st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📊 Executive Overview (Level 1 Market)",
        "🧹 Data Cleaning & Rooftop EDA",
        "🤖 Level 2 Next-Day ML & Simulator",
        "📋 Scope, QA Log & Submission",
    ]
)

# -------------------------------------------------------------------------
# TAB 1: Level 1 Market & Manufacturing Capacity Planning
# -------------------------------------------------------------------------
with tab1:
    col_a, col_b = st.columns([1.15, 1.0])

    with col_a:
        fig_trend = px.line(
            filt_mkt,
            x="period_id",
            y="company_module_sales_mw",
            color="state",
            markers=True,
            color_discrete_map=PBI_PALETTE,
            title="Regional PV Module Sales Trend (P01–P06, MW)",
            labels={"period_id": "Period", "company_module_sales_mw": "Module Sales (MW)", "state": "State"},
        )
        fig_trend.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=45, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            height=340,
        )
        st.plotly_chart(fig_trend, width="stretch")

    with col_b:
        fig_gauge = go.Figure(
            go.Indicator(
                mode="gauge+number+delta",
                value=exp_p07_sales,
                number={"suffix": " MW", "valueformat": ".3f"},
                delta={"reference": avail_monthly_output, "valueformat": "+.3f", "increasing": {"color": "#E76F51"}, "decreasing": {"color": "#087F78"}},
                title={"text": f"Expected P07 Sales vs. Output ({avail_monthly_output:.2f} MW)"},
                gauge={
                    "axis": {"range": [0, max(12.0, nameplate / 12.0)]},
                    "bar": {"color": "#102D41"},
                    "steps": [
                        {"range": [0, avail_monthly_output], "color": "#D7EFEA"},
                        {"range": [avail_monthly_output, max(12.0, nameplate / 12.0)], "color": "#FDE2DC"},
                    ],
                    "threshold": {"line": {"color": "#087F78", "width": 4}, "thickness": 0.78, "value": avail_monthly_output},
                },
            )
        )
        fig_gauge.update_layout(paper_bgcolor="#FFFFFF", margin=dict(l=20, r=20, t=55, b=15), height=340)
        st.plotly_chart(fig_gauge, width="stretch")

    col_c, col_d = st.columns([1.15, 1.0])
    with col_c:
        state_agg = []
        for s in sel_states:
            sub = filt_mkt[filt_mkt["state"] == s]
            p6 = sub[sub["period_id"] == "P06"]
            bkd = float(p6["confirmed_orders_next_month_mw"].sum())
            pip = float(p6["qualified_pipeline_next_month_mw"].sum())
            exp = bkd + conv_frac * pip
            p1_sal = float(sub[sub["period_id"] == "P01"]["company_module_sales_mw"].sum())
            p6_sal = float(p6["company_module_sales_mw"].sum())
            growth = ((p6_sal - p1_sal) / p1_sal * 100.0) if p1_sal else 0.0
            state_agg.append(
                {
                    "State": s,
                    "6P Installs (MW)": round(float(sub["regional_new_rooftop_capacity_mw"].sum()), 2),
                    "6P Sales (MW)": round(float(sub["company_module_sales_mw"].sum()), 2),
                    "P07 Booked (MW)": round(bkd, 2),
                    "P07 Pipeline (MW)": round(pip, 2),
                    "Expected P07 (MW)": round(exp, 3),
                    "P01→P06 Growth (%)": round(growth, 1),
                }
            )
        df_state_agg = pd.DataFrame(state_agg)

        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(name="Booked P07 Orders (MW)", x=df_state_agg["State"], y=df_state_agg["P07 Booked (MW)"], marker_color="#087F78"))
        fig_bar.add_trace(go.Bar(name="Expected P07 Sales (MW)", x=df_state_agg["State"], y=df_state_agg["Expected P07 (MW)"], marker_color="#F4A261"))
        fig_bar.update_layout(
            barmode="group",
            title=f"P07 Booked Orders vs. Expected Sales ({conv_pct}% Conversion)",
            yaxis_title="MW",
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=45, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            height=330,
        )
        st.plotly_chart(fig_bar, width="stretch")

    with col_d:
        st.markdown("#### Regional Summary Table (Units: MW)")
        st.dataframe(df_state_agg, width="stretch", hide_index=True)
        st.info(
            "**Unit Separation:** Module sales & monthly output are in **MW**; nameplate rate is in **MW/year** (`÷ 12`). "
            "This scenario is **not** an ML forecast, and rooftop kW/kWh do not predict factory sales."
        )

# -------------------------------------------------------------------------
# TAB 2: Data Cleaning & Rooftop EDA
# -------------------------------------------------------------------------
with tab2:
    q1, q2, q3, q4 = st.columns(4)
    kpi_card(q1, "Raw → Unique Records", f"{qa['raw_count']} → {qa['unique_count']}", "3 exact duplicate keys removed", style="navy")
    kpi_card(q2, "State Label Fixes", f"{len(qa['case_fixes'])} rows", "GUJARAT / RAJASTHAN / lowercase fixed")
    kpi_card(q3, "Invalid / Missing Kept NaN", f"{len(qa['invalid_rows'])} rows", "Blank, '-', -8.0 never imputed as 0", style="coral", warn=True)
    kpi_card(q4, "True 0.0 kWh Preserved", f"{len(qa['zero_rows'])} row", "UP03 day 45 retained as valid 0.0", style="amber")

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    c_left, c_right = st.columns([1.2, 1.0])

    with c_left:
        site_disp = site_df.copy()
        site_disp["rolling_7d"] = site_disp["generation_kwh"].rolling(7, min_periods=1).mean()
        fig_ts = go.Figure()
        fig_ts.add_trace(
            go.Scatter(
                x=site_disp["day_index"],
                y=site_disp["generation_kwh"],
                mode="lines+markers",
                name="Valid Daily Generation (kWh)",
                line=dict(color="#087F78", width=2),
                marker=dict(size=5),
                connectgaps=False,
            )
        )
        fig_ts.add_trace(
            go.Scatter(
                x=site_disp["day_index"],
                y=site_disp["rolling_7d"],
                mode="lines",
                name="7-Day Rolling Mean",
                line=dict(color="#F4A261", width=2, dash="dash"),
            )
        )
        fig_ts.update_layout(
            title=f"{sel_site} ({site_df['city'].iloc[0]}, {site_df['state'].iloc[0]}) — Daily kWh (Missing Days Gapped)",
            xaxis_title="Day Index",
            yaxis_title="Generation (kWh/day)",
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=45, b=20),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            height=340,
        )
        st.plotly_chart(fig_ts, width="stretch")

    with c_right:
        all_site_summary = (
            roof_df[roof_df["state"].isin(sel_states)]
            .groupby(["site_id", "state", "city"], as_index=False)
            .agg(
                installed_kw=("installed_capacity_kw", "first"),
                valid_days=("generation_kwh", "count"),
                total_kwh=("generation_kwh", "sum"),
                avg_kwh=("generation_kwh", "mean"),
            )
        )
        fig_sites = px.bar(
            all_site_summary.sort_values("avg_kwh", ascending=True),
            x="avg_kwh",
            y="site_id",
            color="state",
            orientation="h",
            color_discrete_map=PBI_PALETTE,
            hover_data=["city", "installed_kw", "valid_days", "total_kwh"],
            title="All Sites: Average Valid Generation (kWh/day)",
            labels={"avg_kwh": "Avg Valid kWh/day", "site_id": "Site"},
        )
        fig_sites.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=45, b=20),
            height=340,
        )
        st.plotly_chart(fig_sites, width="stretch")

    fig_eda = px.scatter(
        l2["examples_df"][l2["examples_df"]["state"].isin(sel_states)],
        x="next_day_cloud_forecast_pct",
        y="target_generation_kwh",
        color="state",
        size="installed_capacity_kw",
        color_discrete_map=PBI_PALETTE,
        opacity=0.65,
        hover_data=["site_id", "target_day_index", "previous_day_generation_kwh"],
        title="EDA Check 6: Day-D Cloud Forecast (%) vs. Observed Next-Day Generation (D+1 kWh)",
        labels={"next_day_cloud_forecast_pct": "Cloud Forecast Issued on Day D (%)", "target_generation_kwh": "Next-Day Generation (kWh)"},
    )
    fig_eda.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=20, r=20, t=45, b=20), height=320)
    st.plotly_chart(fig_eda, width="stretch")

# -------------------------------------------------------------------------
# TAB 3: Level 2 Next-Day ML & Interactive Simulator
# -------------------------------------------------------------------------
with tab3:
    m = l2["model"]
    st.markdown(
        f"**Single Trained Model (`LinearRegression`):** trained on `{l2['train_count']}` chronological pairs (`target day <= 90`)  \n"
        f"`y_hat(D+1 kWh) = {m.intercept_:.3f} + ({m.coef_[0]:+.3f} × installed_kw) + ({m.coef_[1]:+.3f} × prev_kwh) + ({m.coef_[2]:+.3f} × cloud_pct)`"
    )

    c1, c2 = st.columns([0.85, 1.15])
    with c1:
        fig_mae = go.Figure(
            go.Bar(
                x=["Persistence Baseline<br>(Tomorrow = Today)", "Linear Regression<br>(3 Features)"],
                y=[l2["baseline_mae"], l2["model_mae"]],
                text=[f"{l2['baseline_mae']:.2f} kWh", f"{l2['model_mae']:.2f} kWh"],
                textposition="outside",
                marker_color=["#E76F51", "#087F78"],
                width=0.45,
            )
        )
        fig_mae.update_layout(
            title=f"Holdout MAE Comparison ({len(l2['test_df'])} Pairs, Days 91–120)",
            yaxis_title="MAE (kWh)",
            yaxis_range=[0, l2["baseline_mae"] * 1.25],
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=45, b=20),
            height=330,
        )
        st.plotly_chart(fig_mae, width="stretch")

    with c2:
        tdf = l2["test_df"]
        max_axis = float(max(tdf["target_generation_kwh"].max(), tdf["predicted_kwh"].max()))
        fig_sc = px.scatter(
            tdf,
            x="target_generation_kwh",
            y="predicted_kwh",
            color="state",
            color_discrete_map=PBI_PALETTE,
            opacity=0.65,
            hover_data=["site_id", "target_day_index", "abs_err_model"],
            title="Holdout Actual vs. Predicted Next-Day Generation (kWh)",
            labels={"target_generation_kwh": "Actual D+1 (kWh)", "predicted_kwh": "Predicted D+1 (kWh)"},
        )
        fig_sc.add_trace(
            go.Scatter(x=[0, max_axis], y=[0, max_axis], mode="lines", name="Ideal (y = x)", line=dict(color="#102D41", dash="dash"))
        )
        fig_sc.update_layout(plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF", margin=dict(l=20, r=20, t=45, b=20), height=330)
        st.plotly_chart(fig_sc, width="stretch")

    st.markdown("### 🔮 Interactive Day-Ahead Prediction Simulator (with Validation & Range Guard)")
    s_col1, s_col2, s_col3, s_col4 = st.columns(4)
    sim_site = s_col1.selectbox("Preset Site (Day 120)", [r["site_id"] for r in next_day_raw], index=0)
    sim_preset = next(r for r in next_day_raw if r["site_id"] == sim_site)
    cap_in = s_col2.number_input(
        "Installed Capacity (kW)",
        min_value=0.1,
        max_value=100.0,
        value=float(sim_preset["installed_capacity_kw"]),
        step=0.5,
        key=f"cap_{sim_site}",
    )
    prev_in = s_col3.number_input(
        "Previous-Day Generation (kWh)",
        min_value=0.0,
        max_value=500.0,
        value=float(sim_preset["previous_day_generation_kwh"]),
        step=0.5,
        key=f"prev_{sim_site}",
    )
    cloud_in = s_col4.slider(
        "Day-Ahead Cloud Forecast (%)",
        0.0,
        100.0,
        float(sim_preset["next_day_cloud_forecast_pct"]),
        0.5,
        key=f"cloud_{sim_site}",
    )

    raw_est = float(m.predict(np.asarray([[cap_in, prev_in, cloud_in]], dtype=float))[0])
    disp_est = max(0.0, raw_est)
    warns = []
    if raw_est < 0:
        warns.append(f"Raw estimate ({raw_est:.2f} kWh) clamped to 0.00 kWh (>=0 physical bound)")
    for fname, val in zip(FEATURE_NAMES, [cap_in, prev_in, cloud_in]):
        lo, hi = l2["ranges"][fname]
        if val < lo or val > hi:
            warns.append(f"{fname}={val:.1f} outside training range [{lo:.1f}, {hi:.1f}]")

    st.success(f"**Estimated Next-Day Energy (`{sim_site}`, Day 121): {disp_est:.2f} kWh** *(raw model value: {raw_est:.2f} kWh)*")
    if warns:
        st.warning("Caution: " + "; ".join(warns))

    # All 12 sites Day-121 chart + table
    pred_rows = []
    for r in next_day_raw:
        feats = [float(r[f]) for f in FEATURE_NAMES]
        rp = float(m.predict(np.asarray([feats], dtype=float))[0])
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
                "Day 121 Predicted (kWh)": round(dp, 2),
                "Status": "Caution: " + "; ".join(w) if w else "OK",
            }
        )
    df_d121 = pd.DataFrame(pred_rows)

    fig_d121 = go.Figure()
    fig_d121.add_trace(go.Bar(name="Day 120 Observed (kWh)", x=df_d121["Site ID"], y=df_d121["Day 120 (kWh)"], marker_color="#102D41"))
    bar_colors = ["#E76F51" if s != "OK" else "#087F78" for s in df_d121["Status"]]
    fig_d121.add_trace(go.Bar(name="Day 121 Predicted (kWh)", x=df_d121["Site ID"], y=df_d121["Day 121 Predicted (kWh)"], marker_color=bar_colors))
    fig_d121.update_layout(
        barmode="group",
        title="All 12 Sites: Day 120 Observed vs. Day 121 Predicted Generation (Orange = Out-of-Range Caution on RJ02)",
        yaxis_title="Energy (kWh)",
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        margin=dict(l=20, r=20, t=45, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=330,
    )
    st.plotly_chart(fig_d121, width="stretch")
    st.dataframe(df_d121, width="stretch", hide_index=True)

# -------------------------------------------------------------------------
# TAB 4: Scope, QA Log & Submission Checklist
# -------------------------------------------------------------------------
with tab4:
    st.subheader("Data Quality Audit, Scope & Hackathon Submission Summary")
    st.info(
        "**Level 1 (Planning & QA):** 4 states across P01–P06 (`28.24 MW` sales); edited P07 scenario (`40%` conv, `126 MW/yr`, `78%` util) = `8.040 MW` sales vs. `8.190 MW` output (`-0.150 MW` buffer).  \n"
        "**Level 2 (ML Prediction):** Single `LinearRegression` trained on `1,056` pairs (`target day <= 90`), evaluated on `354` pairs (`91–120`) with **MAE = `2.65 kWh`** vs. persistence **`4.05 kWh`**. Day-121 forecasts enforce `>= 0 kWh` and flag out-of-range inputs (`RJ02` at `91.3%` cloud).  \n"
        "**Attribution:** Individual — **Aadesh Bhamare** | Learner Unique ID: `19894000011599300`"
    )
    col_q1, col_q2 = st.columns(2)
    with col_q1:
        st.markdown("**Duplicate `(site_id, day_index)` Keys Removed (3)**")
        st.dataframe(pd.DataFrame(qa["duplicates"], columns=["site_id", "day_index"]), width="stretch", hide_index=True)
        st.markdown("**State Casing Fixes (4)**")
        st.dataframe(pd.DataFrame(qa["case_fixes"], columns=["site_id", "day_index", "raw_state", "cleaned_state"]), width="stretch", hide_index=True)
    with col_q2:
        st.markdown("**Invalid / Missing Readings Kept Unavailable (9)**")
        st.dataframe(pd.DataFrame(qa["invalid_rows"], columns=["site_id", "day_index", "raw_value"]), width="stretch", hide_index=True)
        st.markdown("**Legitimate `0.0 kWh` Readings Preserved (1)**")
        st.dataframe(pd.DataFrame(qa["zero_rows"], columns=["site_id", "day_index"]), width="stretch", hide_index=True)
