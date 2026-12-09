
"""Thesis Streamlit app in one file.   Run from the project folder:   streamlit run streamlit_app.py

Four pages (sidebar):
  1. Global: model outputs     LCOE for 186 countries: clickable world map, country trends, technology comparison, cost breakdown.
  2. Global: your inputs       Move capex, O&M, capacity factor, WACC (sliders, or year by year in a table); LCOE recomputed with 1_Base_LCOE/2_Model/lcoe.py.
  3. UK: model outputs         Curtailment-adjusted LCOE and merchant margin (Methods 1 and 2) from the saved UK results.
  4. UK: your inputs           Own costs, curtailment (four buckets), grid connection capex, balancing costs, revenue and FX.
Each page can overlay several scenarios ("Add to comparison").

The LCOE and UK model code stays in 1_Base_LCOE/2_Model/ and 2_UK_Model/ (it is the model, not the app); everything that belongs to the app is in this file.
Requirements: pip install -r requirements.txt   (numpy, pandas, streamlit, plotly, openpyxl)
"""
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="LCOE and UK curtailment tools", layout="wide")

ROOT = Path(__file__).resolve().parent                     # repository root (holds 1_Base_LCOE/ and 2_UK_Model/)
BASE = ROOT / "1_Base_LCOE"
UK = ROOT / "2_UK_Model"
for sub in (BASE / "2_Model", UK / "3_M1", UK / "4_M2"):
    sys.path.insert(0, str(sub))
from lcoe import PARTS, lcoe  # noqa: E402  (1_Base_LCOE/2_Model/lcoe.py)

RESULTS_CSV = BASE / "3_Data_Outputs" / "lcoe_results.csv"
# Constants read from Data_1_image.xlsx by 1_Base_LCOE/2_Model/settings.py (book SHA-256 12d5f313...ccaa3); sources are listed in 1_Base_LCOE/3_Data_Outputs/run_log.md.
CONSTANTS = {"base_year": 2026, "hours_per_year": 8760.0, "mbtu_per_mwh": 3.412, "lhv_hhv": 0.9, "emission_factor": 0.20196}
SSPS = ["SSP1", "SSP2", "SSP3", "SSP4", "SSP5"]
ALL_TECHS = ["Solar PV", "Onshore wind", "Offshore wind", "Hydropower", "Gas CCGT"]
UK_TECHS = ["Offshore wind", "Onshore wind", "Solar PV"]
GRID_UI = {"Persistent": "Persistent curtailment", "Faster relief": "Fast relief", "Delayed reinforcement": "Late relief"}   # model name -> label shown
MIL = [2026, 2030, 2035, 2040, 2050]                       # UK model milestone build years
USD_PER_GBP = 1.34                                         # placeholder FX used throughout the UK model

# ---------------------------------------------------------------------- look and feel
TECH_COLORS = {"Onshore wind": "#2a6fb0", "Offshore wind": "#169c9c", "Solar PV": "#e8a317", "Hydropower": "#7e57c2", "Gas CCGT": "#6f7782"}
SSP_COLORS = {"SSP1": "#1b9e77", "SSP2": "#2a6fb0", "SSP3": "#c0392b", "SSP4": "#e8a317", "SSP5": "#7e57c2"}
PIN_COLORS = ["#2a6fb0", "#e07b24", "#2a9d5c", "#8e44ad", "#c0392b", "#169c9c"]
OURS, YOURS = "#555b66", "#e07b24"                         # our model: dotted grey; the investor's numbers: solid orange
st.markdown("""<style>
.block-container {padding-top: 2.2rem; max-width: 1450px;}
h1 {font-weight: 650; letter-spacing: -0.01em; font-size: 1.85rem; margin-bottom: 0.2rem;}
h3 {font-weight: 600; font-size: 1.15rem; margin-top: 1.6rem;}
[data-testid="stMetric"] {background: #f5f7fa; border: 1px solid #e3e8ef; border-radius: 10px; padding: 12px 16px;}
[data-testid="stMetricLabel"] p {font-size: 0.82rem; color: #5a6270;}
[data-testid="stCaptionContainer"] {color: #6b7380;}
.footer {color: #8a93a0; font-size: 0.78rem; border-top: 1px solid #e6e9ef; margin-top: 2.5rem; padding-top: 0.6rem;}
.slidercap {color: #6b7380; font-size: 0.78rem; margin-top: -0.7rem; margin-bottom: 0.6rem; line-height: 1.25;}
</style>""", unsafe_allow_html=True)


def style(f, title=None, h=380, yt=None, xt=None, legend=True):
    """Shared plotly look: light, minimal, legend underneath."""
    f.update_layout(template="plotly_white", height=h, margin=dict(t=44 if title else 12, l=8, r=8, b=8), title=dict(text=title, x=0, font=dict(size=15)) if title else None,
                    showlegend=legend, legend=dict(orientation="h", y=-0.22, x=0), font=dict(size=12), yaxis_title=yt, xaxis_title=xt)
    return f


def footer():
    st.markdown('<div class="footer">Thesis model: MSc, Department of Chemical Engineering, Imperial College London. '
                'Code written with AI assistance (Claude, Anthropic); see the AI notice in the report. Real 2026 prices unless stated.</div>', unsafe_allow_html=True)


def slidercap(text):
    st.markdown(f'<div class="slidercap">{text}</div>', unsafe_allow_html=True)


# ====================================================================== global LCOE engine (was app/engine.py)
PART_LABELS = {"lcoe_capital": "Capital", "lcoe_fixed_om": "Fixed O&M", "lcoe_variable_om": "Variable O&M", "lcoe_fuel": "Fuel", "lcoe_carbon": "Carbon", "lcoe_decom": "Decommissioning"}
PART_COLORS = {"lcoe_capital": "#2a6fb0", "lcoe_fixed_om": "#169c9c", "lcoe_variable_om": "#e8a317", "lcoe_fuel": "#6f7782", "lcoe_carbon": "#c0392b", "lcoe_decom": "#b9a7d6"}


@dataclass(frozen=True)
class Const:
    base_year: int
    hours_per_year: float
    mbtu_per_mwh: float
    lhv_hhv: float
    emission_factor: float


# name -> (label, unit, min, max)
INPUT_SPECS = {
    "OC": ("Overnight capex", "USD/kW", 50.0, 20000.0), "FOM": ("Fixed O&M", "USD/kW/yr", 0.0, 500.0), "VOM": ("Variable O&M", "USD/MWh", 0.0, 100.0),
    "CF": ("Capacity factor", "fraction", 0.01, 0.99), "wacc_nominal_pct": ("Nominal WACC", "% p.a.", 0.5, 40.0), "eta": ("Efficiency (LHV)", "fraction", 0.2, 0.7),
    "gas_price_hhv": ("Gas price", "USD/MBtu (HHV)", 0.0, 100.0), "carbon_price": ("Carbon price", "USD/tCO2 (base-year USD)", 0.0, 1000.0),
}
COST_COLS = ["OC", "FOM", "VOM", "CF", "wacc_nominal_pct"]
COST_LABELS = {"OC": "Capex (USD/kW)", "FOM": "Fixed O&M (USD/kW/yr)", "VOM": "Variable O&M (USD/MWh)", "CF": "Capacity factor", "wacc_nominal_pct": "Nominal WACC (%)"}


def load_const():
    return Const(**CONSTANTS)


def run(cases, const):
    """cases + the six LCOE parts and total."""
    res = lcoe(cases, const)
    return pd.concat([cases[["SSP", "Policy", "Year", "Technology"]], res[PARTS + ["lcoe_total"]]], axis=1)


def reproduces_csv(base_cases, const, tol=1e-6):
    """Self-check: our recomputation of the unmodified cases equals the stored LCOEs."""
    res = lcoe(base_cases, const)
    return bool(((res["lcoe_total"] - base_cases["lcoe_total"]).abs() < tol * base_cases["lcoe_total"].abs().clip(lower=1)).all())


def apply_changes(cases, mult, cf_shift, w_shift, table, extra, vom_add=0.0):
    """Copy of cases with the investor's numbers in place. mult: {OC, FOM} -> factor; vom_add: USD/MWh added to variable O&M (floored at 0,
    an adder rather than a % because many techs have VOM = 0 in the model); cf_shift in fraction, w_shift in pp (applied to every SSP and year).
    table: DataFrame indexed by build year with absolute values (NaN = keep); a filled cell overrides the slider for that year (all SSPs).
    extra: {eta, gas_price_hhv, carbon_price} -> value (Gas CCGT only). WACC is nominal; the real rate r is rebuilt exactly as 1_Base_LCOE/2_Model/assemble.py does it."""
    out = cases.copy()
    for k, m in mult.items():
        out[k] = out[k] * m
    out["VOM"] = (out["VOM"] + vom_add).clip(lower=0.0)
    out["CF"] = out["CF"] + cf_shift
    out["wacc_nominal_pct"] = out["wacc_nominal_pct"] + w_shift
    for yr in table.index:
        for col in table.columns:
            x = table.loc[yr, col]
            if pd.notna(x):
                out.loc[out["Year"] == yr, col] = float(x)
    for k, v in extra.items():
        out[k] = v
    out["CF"] = out["CF"].clip(0.01, 0.99)
    out["r"] = (1 + out["wacc_nominal_pct"] / 100) / (1 + out["inflation_pct"] / 100) - 1
    return out


def validate_cases(out):
    """Problems with the investor's numbers (empty list = fine)."""
    problems = []
    for name, (label, unit, lo, hi) in INPUT_SPECS.items():
        if name in out and out[name].notna().any():
            bad = out.loc[(out[name] < lo) | (out[name] > hi), name]
            if len(bad):
                problems.append(f"{label} reaches {bad.iloc[0]:,.4g} {unit}; allowed range is {lo} to {hi}.")
    return problems


@st.cache_data(show_spinner="Loading the model results...")
def get_base():
    return pd.read_csv(RESULTS_CSV)


# ====================================================================== UK model: loaders
F1, F2 = UK / "3_M1" / "M1_adj_LCOE_margin_results.csv", UK / "4_M2" / "M2_adj_LCOE_margin_results.csv"
FS = UK / "5_Sensitivity_Post2050" / "Post2050_all_scenarios_results.csv"


@st.cache_data(show_spinner="Loading UK model results...")
def load_results():
    out = []
    for m, p in (("Method 1", F1), ("Method 2", F2)):
        if not p.exists():
            return None, f"Missing {p.name} in {p.parent.name}. Run the UK model scripts first (2_UK_Model/README.md)."
        d = pd.read_csv(p)
        d.insert(0, "Method", m)
        out.append(d)
    return pd.concat(out, ignore_index=True), None


@st.cache_data(show_spinner="Loading post-2050 scenarios...")
def load_scen():
    return pd.read_csv(FS) if FS.exists() else None


@st.cache_resource(show_spinner="Loading model code and FES inputs...")
def load_models():
    """Method 1 and Method 2 modules, plus c_FES, gamma by pathway and the c paths (cheap: reads UK_Model_Inputs.xlsx only)."""
    import M1_adj_lcoe_margin as m1
    import M2_adj_lcoe_margin as m2
    cf = m1.load_c_fes(m1.INPUTS)
    _, ct1 = m1.build_c_total(cf)
    gp = m2.gamma_by_pathway(m1.INPUTS)
    return m1, m2, cf, ct1, gp


@st.cache_data(show_spinner="Rebuilding the UK LCOE cost components (about 10 s the first time)...")
def load_lcoe_cases():
    m1, *_ = load_models()
    L, hours = m1.build_uk_lcoe(ROOT)
    return L.rename(columns={"WACC case": "WACC_case"}), hours


# ====================================================================== comparison ("Add to comparison"), one set of pins per page
MAX_PINS = 6


def compare_panel(key, now, shortcuts, yt, xt="Build year", auto=None, zero=False, title="Compare scenarios"):
    """now() -> (label, x, y) for the current choice; shortcuts {button text: callable -> [(label, x, y), ...]};
    auto = [(label, x, y, color, dash)] always drawn (e.g. our model vs yours on the inputs pages). Pins are kept per page and per y-axis unit."""
    pins = st.session_state.setdefault(f"pins_{key}", [])
    st.markdown(f"### {title}")
    label_now = now()[0]
    c1, c2, c3 = st.columns([4, 1.3, 1.3])
    lab = c1.text_input("Name for this scenario", value=label_now, key=f"pinlab_{key}_{abs(hash(label_now)) % 10**8}", label_visibility="collapsed")
    if c2.button("Add to comparison", key=f"pinadd_{key}", width="stretch"):
        lab_, x_, y_ = now()
        names = {p["label"] for p in pins}
        name, i = lab or lab_, 2
        while name in names:
            name, i = f"{lab or lab_} ({i})", i + 1
        if sum(p["yt"] == yt for p in pins) >= MAX_PINS:
            st.warning(f"The chart holds {MAX_PINS} pinned scenarios. Clear some first.")
        else:
            pins.append({"label": name, "x": list(x_), "y": list(y_), "yt": yt})
    if c3.button("Clear pins", key=f"pinclr_{key}", width="stretch"):
        pins.clear()
    if shortcuts:
        cols = st.columns(len(shortcuts))
        for col, (txt, fn) in zip(cols, shortcuts.items()):
            if col.button(txt, key=f"pinsc_{key}_{txt}", width="stretch"):
                pins.clear()
                for lab_, x_, y_ in fn()[:MAX_PINS]:
                    pins.append({"label": lab_, "x": list(x_), "y": list(y_), "yt": yt})
    shown = [p for p in pins if p["yt"] == yt]
    f = go.Figure()
    for lab_, x_, y_, col_, dash_ in (auto or []):
        f.add_scatter(x=list(x_), y=list(y_), name=lab_, mode="lines+markers", line=dict(color=col_, dash=dash_, width=2.5))
    for i, p in enumerate(shown):
        f.add_scatter(x=p["x"], y=p["y"], name=p["label"], mode="lines+markers", line=dict(color=PIN_COLORS[i % len(PIN_COLORS)], width=2.5))
    if zero:
        f.add_hline(y=0, line_dash="dot", line_color="#999")
    if not shown and not auto:
        st.caption("Nothing pinned yet. Set up a scenario above and press Add to comparison, or use a shortcut.")
    else:
        st.plotly_chart(style(f, h=400, yt=yt, xt=xt), width="stretch", key=f"cmpchart_{key}")
        if len(shown) < len(pins):
            st.caption(f"{len(pins) - len(shown)} pinned scenario(s) use a different metric and appear when you switch back to it.")


# ====================================================================== text blocks shared by pages
def method_explainer():
    """The only explainer in the app: the two curtailment methods."""
    with st.expander("How the two methods work"):
        a, b = st.columns(2)
        a.markdown(
            "**Method 1: FES plus network**\n\n"
            "Start from NESO's Future Energy Scenarios (FES 2025), which project how much wind and solar output the system cannot absorb "
            "(surplus curtailment) for each pathway, technology and year. Add a network layer: an observed baseline for grid-constraint curtailment "
            "(IEA 2025: onshore 8%, offshore 11%, solar assumed 0%) multiplied by a **grid path**: *Persistent curtailment* (no change), "
            "*Fast relief* (falls to a quarter by 2050) or *Late relief* (worse until 2030, back to today's level by 2050). "
            "The layers combine as 1 − (1 − network)(1 − surplus).")
        b.markdown(
            "**Method 2: Ueckerdt curve**\n\n"
            "Instead of FES curtailment by technology, curtailment follows how much wind and solar the system holds. Ueckerdt et al. (2017) give the curtailed share "
            "as a curve in the wind and solar shares of demand. It is run for each FES pathway, anchored to today's (2026) curtailment, and only the *increase* "
            "as shares grow is added, on top of the same network layer and grid paths.")
        st.markdown("Both methods give a curtailment figure for every year. **Effective curtailment (%)** is its average over the plant's life (discounted, after output degradation). "
                    "Adjusted LCOE = fixed costs ÷ (1 − effective curtailment) + variable costs; merchant margin = price captured − adjusted LCOE.")
        st.markdown("**Four curtailment buckets** (shown separately on *UK: your inputs*): (1) surplus / system balancing, (2) network constraints, "
                    "(3) system security (inertia, voltage; inside bucket 2 in our model) and (4) price-driven or contractual curtailment (not modelled).")


def sources_box(kind):
    with st.expander("Sources"):
        common = ["IEA and NEA (2020), *Projected Costs of Generating Electricity*: LCOE method.",
                  "Hatton et al. (2026): SSP-linked cost of capital (WACC) scenarios."]
        if kind == "global":
            items = common + ["Cost trajectories by SSP from the IMAGE 3.2 scenarios; capex from IRENA; capacity factors are regional (IEA WEO) values, not national. Full list: `1_Base_LCOE/3_Data_Outputs/run_log.md`."]
        else:
            items = common + ["NESO, *Future Energy Scenarios 2025* (ES1 curtailment, wind and solar shares of load).",
                              "Ueckerdt et al. (2017): curtailment as a function of wind and solar shares (Europe fit), Method 2.",
                              "IEA, *Renewables 2025*: observed network-curtailment baseline (Jan-Apr 2025).",
                              "ORIT, GB baseload prices and capture discounts, H1 2026.",
                              "Grid paths, post-2050 assumptions and the placeholder FX of 1.34 USD per GBP are the author's assumptions. "
                              "The balancing-cost range on *UK: your inputs* (balancing only, not curtailment): OECD NEA (2019), *The Costs of Decarbonisation*, NEA No. 7299, Table 11; "
                              "Heptonstall and Gross (2021), *Nature Energy*, DOI 10.1038/s41560-020-00695-4; Ueckerdt et al. (2013), *Energy* 63, 61-75; "
                              "Heptonstall, Gross and Steiner (2017), UKERC, *The costs and impacts of intermittency: 2016 update*."]
        st.markdown("\n".join(f"- {i}" for i in items))


# ====================================================================== page 1: global, model outputs
BREAKS = [30, 45, 60, 75, 90, 110, 140, 180]                 # USD/MWh band edges of the map legend
BAND_LABELS = ["< 30"] + [f"{a}-{b}" for a, b in zip(BREAKS[:-1], BREAKS[1:])] + ["180+"]
BAND_COLORS = ["#3b6fb6", "#5b9bd5", "#7fc4d8", "#a8dcc1", "#d9ec9a", "#fbe38a", "#f9b36b", "#ec7d57", "#c9443f"]


def band_scale():
    n = len(BAND_COLORS)
    return [[k, c] for i, c in enumerate(BAND_COLORS) for k in (i / n, (i + 1) / n)]


def world_map(d, mode, sel_code, tech):
    """d: one row per country (Code, Country, lcoe_total, plus Cheapest for the technology tab). Clicking a country selects it."""
    f = go.Figure()
    nodim = dict(selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)))
    if mode == "LCOE (USD/MWh)":
        band = np.searchsorted(BREAKS, d["lcoe_total"].to_numpy(), side="right")
        f.add_trace(go.Choropleth(locations=d["Code"], z=band, zmin=-0.5, zmax=len(BAND_COLORS) - 0.5, colorscale=band_scale(), marker_line_color="white", marker_line_width=0.4,
                                  customdata=np.c_[d["Country"], d["lcoe_total"].round(1)], hovertemplate="%{customdata[0]}<br>%{customdata[1]} USD/MWh<extra></extra>",
                                  colorbar=dict(title=dict(text=f"{tech}<br>USD/MWh", side="top"), tickvals=list(range(len(BAND_COLORS))), ticktext=BAND_LABELS, len=0.85, thickness=14), **nodim))
    else:
        for t in ALL_TECHS:
            x = d[d["Cheapest"] == t]
            if len(x):
                f.add_trace(go.Choropleth(locations=x["Code"], z=np.ones(len(x)), colorscale=[[0, TECH_COLORS[t]], [1, TECH_COLORS[t]]], showscale=False, name=t, showlegend=True,
                                          marker_line_color="white", marker_line_width=0.4, customdata=np.c_[x["Country"], x["cheapest_lcoe"].round(1)],
                                          hovertemplate="%{customdata[0]}<br>" + t + ": %{customdata[1]} USD/MWh<extra></extra>", **nodim))
    if sel_code in set(d["Code"]):
        f.add_trace(go.Choropleth(locations=[sel_code], z=[0], colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False, showlegend=False, hoverinfo="skip",
                                  marker_line_color="#111", marker_line_width=2.6, **nodim))
    f.update_geos(projection_type="natural earth", showframe=False, showcoastlines=False, showcountries=False, landcolor="#eef0f3", bgcolor="rgba(0,0,0,0)", showlakes=False)
    f.update_layout(clickmode="event+select", height=520, margin=dict(t=0, l=0, r=0, b=0), legend=dict(orientation="h", y=0.02, x=0.02, bgcolor="rgba(255,255,255,0.7)"), template="plotly_white")
    return f


def page_global_out():
    st.title("Global LCOE: model outputs")
    st.caption("Levelised cost of electricity for 186 countries, five technologies and five SSPs. Click a country on the map, or pick it in the sidebar. All costs in 2026 USD/MWh.")
    base = get_base()
    const = load_const()

    st.sidebar.header("Choose the case")
    tech = st.sidebar.selectbox("Technology", ALL_TECHS, index=0, key="go_tech")
    ssp = st.sidebar.selectbox("SSP", SSPS, index=1, key="go_ssp")
    policy = st.sidebar.radio("Climate policy", ["Strong", "Weak"], horizontal=True, key="go_pol")
    years = sorted(base["Year"].unique())
    year = st.sidebar.select_slider("Year built", options=years, value=2030, key="go_year")

    # ---- map data: one row per country for the chosen case
    snap = base[(base["SSP"] == ssp) & (base["Policy"] == policy) & (base["Year"] == year)]
    d = snap[snap["Technology"] == tech][["Code", "Country", "lcoe_total"]].copy()
    cheap = snap.loc[snap.groupby("Code")["lcoe_total"].idxmin(), ["Code", "Technology", "lcoe_total"]].rename(columns={"Technology": "Cheapest", "lcoe_total": "cheapest_lcoe"})
    names = base[["Code", "Country"]].drop_duplicates().sort_values("Country")
    code_of = dict(zip(names["Country"], names["Code"]))
    st.session_state.setdefault("g_country", "United Kingdom")
    if st.session_state["g_country"] != st.session_state.get("g_seen", st.session_state["g_country"]):     # country changed in the dropdown: give the map a fresh selection state
        st.session_state["go_mapver"] = st.session_state.get("go_mapver", 0) + 1
        st.session_state["g_last_click"] = None
    st.session_state["g_seen"] = st.session_state["g_country"]
    sel_code = code_of.get(st.session_state["g_country"], "GBR")

    mode = st.radio("Map shows", ["LCOE (USD/MWh)", "Cheapest technology"], horizontal=True, key="go_mode", label_visibility="collapsed")
    dm = d if mode == "LCOE (USD/MWh)" else names.merge(cheap, on="Code")
    if mode == "LCOE (USD/MWh)" and len(dm) < len(names):
        st.caption(f"{tech} is not modelled in {len(names) - len(dm)} countries (shown in grey), for example landlocked countries for offshore wind.")
    ev = st.plotly_chart(world_map(dm, mode, sel_code, tech), key=f"go_map_{st.session_state.get('go_mapver', 0)}", on_select="rerun", selection_mode="points", width="stretch")
    pts = (ev.get("selection", {}) or {}).get("points", []) if ev else []
    if pts:
        code = pts[0].get("location") or (pts[0].get("customdata") or [None])[0]
        clicked = next((n for n, c in code_of.items() if c == code), None) or (code if code in code_of else None)
        if clicked and clicked != st.session_state.get("g_last_click"):
            st.session_state["g_last_click"] = clicked
            if clicked != st.session_state["g_country"]:
                st.session_state["g_country"] = clicked
                st.session_state["g_seen"] = clicked
                st.rerun()
    country = st.sidebar.selectbox("Country", names["Country"].tolist(), key="g_country")
    code = code_of[country]

    # ---- country detail
    cd = base[(base["Code"] == code) & (base["Policy"] == policy)]
    here = cd[(cd["SSP"] == ssp) & (cd["Year"] == year)].set_index("Technology")
    st.markdown(f"### {country}")
    if tech not in here.index:
        st.warning(f"{tech} is not modelled for {country}. Pick another technology in the sidebar.")
        footer()
        st.stop()
    row = here.loc[tech]
    rank = int((d["lcoe_total"] < row["lcoe_total"]).sum()) + 1
    best = here["lcoe_total"].idxmin()
    k1, k2, k3 = st.columns(3)
    k1.metric(f"{tech} LCOE ({ssp}, built {year})", f"{row['lcoe_total']:.1f} USD/MWh")
    k2.metric("Cheapest technology here", best, delta=f"{here.loc[best, 'lcoe_total']:.1f} USD/MWh", delta_color="off")
    k3.metric(f"Rank for {tech} (1 = cheapest)", f"{rank} of {len(d)}", help="Among all countries where this technology is modelled, same SSP, policy and year.")

    a, b = st.columns(2)
    f = go.Figure()
    for t in ALL_TECHS:
        x = cd[(cd["SSP"] == ssp) & (cd["Technology"] == t)].sort_values("Year")
        if len(x):
            f.add_scatter(x=x["Year"], y=x["lcoe_total"], name=t, mode="lines+markers", line=dict(color=TECH_COLORS[t], width=4 if t == tech else 1.8), opacity=1 if t == tech else 0.75)
    a.plotly_chart(style(f, f"All technologies, {ssp}", yt="USD/MWh", xt="Year built"), width="stretch")
    f = go.Figure()
    for s in SSPS:
        x = cd[(cd["SSP"] == s) & (cd["Technology"] == tech)].sort_values("Year")
        f.add_scatter(x=x["Year"], y=x["lcoe_total"], name=s, mode="lines+markers", line=dict(color=SSP_COLORS[s], width=4 if s == ssp else 1.8))
    b.plotly_chart(style(f, f"{tech} under each SSP", yt="USD/MWh", xt="Year built"), width="stretch")

    f = go.Figure()
    order = [t for t in ALL_TECHS if t in here.index]
    for p in PARTS:
        f.add_bar(name=PART_LABELS[p], x=order, y=[here.loc[t, p] for t in order], marker_color=PART_COLORS[p])
    f.update_layout(barmode="stack")
    st.plotly_chart(style(f, f"Cost breakdown by technology ({ssp}, built {year})", h=360, yt="USD/MWh"), width="stretch")

    # ---- comparison
    def series(c, t, s, p):
        x = base[(base["Code"] == c) & (base["Technology"] == t) & (base["SSP"] == s) & (base["Policy"] == p)].sort_values("Year")
        return x["Year"].tolist(), x["lcoe_total"].round(2).tolist()

    def now():
        return (f"{country} · {tech} · {ssp} · {policy}", *series(code, tech, ssp, policy))
    shortcuts = {"All SSPs": lambda: [(f"{country} · {tech} · {s}", *series(code, tech, s, policy)) for s in SSPS],
                 "All technologies": lambda: [(f"{country} · {t} · {ssp}", *series(code, t, ssp, policy)) for t in order],
                 "Strong vs weak policy": lambda: [(f"{country} · {tech} · {ssp} · {p}", *series(code, tech, ssp, p)) for p in ("Strong", "Weak")]}
    compare_panel("go", now, shortcuts, yt="LCOE (USD/MWh)")
    sources_box("global")
    footer()


# ====================================================================== page 2: global, your inputs
def page_global_in():
    st.title("Global LCOE: your inputs")
    st.caption("Change our assumptions and see LCOE and its trend from your point of view. Our model's numbers stay visible under every control; your line is solid, ours is dotted.")
    base = get_base()
    const = load_const()
    rk = st.session_state.get("gi_reset", 0)

    st.sidebar.header("Choose the project")
    names = base[["Country", "Code"]].drop_duplicates().sort_values("Country")
    country = st.sidebar.selectbox("Country", names["Country"].tolist(), index=names["Country"].tolist().index("United Kingdom"), key="gi_country")
    code = names.loc[names["Country"] == country, "Code"].iloc[0]
    techs = [t for t in ALL_TECHS if t in set(base.loc[base["Code"] == code, "Technology"])]
    tech = st.sidebar.selectbox("Technology", techs, key="gi_tech")
    policy = st.sidebar.radio("Climate policy", ["Strong", "Weak"], horizontal=True, key="gi_pol")
    ssps = st.sidebar.multiselect("SSPs to show", SSPS, default=SSPS, key="gi_ssps")
    if not ssps:
        st.warning("Pick at least one SSP in the sidebar.")
        footer()
        st.stop()
    cases = base[(base["Code"] == code) & (base["Technology"] == tech) & (base["Policy"] == policy) & (base["SSP"].isin(ssps))].reset_index(drop=True)
    ref = cases[(cases["SSP"] == ssps[0]) & (cases["Year"] == cases["Year"].min())].iloc[0]
    st.markdown(f"**{country} · {tech}** · reference for the model values below: {ssps[0]}, built {int(ref['Year'])}")

    # ---- sliders (IEA style): each shows the resulting number and our model value
    h1, h2 = st.columns([6, 1])
    h1.markdown("### Your assumptions")
    if h2.button("Reset assumptions", width="stretch"):
        st.session_state["gi_reset"] = rk + 1
        st.rerun()
    cols = st.columns(5)
    mult, notes = {}, {}
    for col, k, lab in zip(cols[:2], ["OC", "FOM"], ["Capex", "Fixed O&M"]):
        pct = col.slider(f"{lab} (% of model)", 50, 200, 100, 5, key=f"gi_{k}_{rk}")
        mult[k] = pct / 100
        with col:
            slidercap(f"{ref[k] * pct / 100:,.0f} {INPUT_SPECS[k][1]}  ·  model {ref[k]:,.0f}")
    vom_add = cols[2].slider("Variable O&M (+USD/MWh)", -20.0, 30.0, 0.0, 0.5, key=f"gi_VOM_{rk}",
                             help="Added to the model's variable O&M in every build year (floored at 0). An adder, not a %, because the model VOM is 0 for several technologies.")
    with cols[2]:
        slidercap(f"{max(ref['VOM'] + vom_add, 0.0):,.1f} USD/MWh  ·  model {ref['VOM']:,.1f}")
    cf_pp = cols[3].slider("Capacity factor (pp)", -15.0, 15.0, 0.0, 0.5, key=f"gi_cf_{rk}")
    with cols[3]:
        slidercap(f"{ref['CF'] * 100 + cf_pp:.1f}%  ·  model {ref['CF'] * 100:.1f}%")
    w_pp = cols[4].slider("Nominal WACC (pp)", -5.0, 10.0, 0.0, 0.25, key=f"gi_w_{rk}")
    with cols[4]:
        slidercap(f"{ref['wacc_nominal_pct'] + w_pp:.2f}%  ·  model {ref['wacc_nominal_pct']:.2f}%")
    extra = {}
    if tech == "Gas CCGT":
        g = st.columns(3)
        for col, k, lo, hi, step, lab in ((g[0], "gas_price_hhv", 0.0, 30.0, 0.5, "Gas price (USD/MBtu)"), (g[1], "carbon_price", 0.0, 300.0, 5.0, "Carbon price (USD/tCO2)"), (g[2], "eta", 0.30, 0.65, 0.01, "Efficiency (LHV)")):
            v = col.slider(lab, lo, hi, float(np.clip(ref[k], lo, hi)), step, key=f"gi_{k}_{rk}")
            with col:
                slidercap(f"model {ref[k]:,.3g} (held flat across years and SSPs)")
            if abs(v - float(np.clip(ref[k], lo, hi))) > 1e-9:
                extra[k] = v

    # ---- year by year table (advanced)
    years = sorted(cases["Year"].unique())
    with st.expander("Set values year by year (for your own numbers)"):
        st.caption("Left: our model's values (locked). Right: type your own value for any build year; blank keeps the slider result. A filled cell overrides the sliders for that year and applies to every SSP.")
        ours_tbl = cases[cases["SSP"] == ssps[0]].set_index("Year")[COST_COLS].rename(columns=COST_LABELS).round(4)
        t1, t2 = st.columns(2)
        t1.markdown("**Our model**")
        t1.dataframe(ours_tbl, width="stretch")
        t2.markdown("**Yours**")
        blank = pd.DataFrame(np.nan, index=pd.Index(years, name="Year"), columns=list(COST_LABELS.values()))
        yours = t2.data_editor(blank, key=f"gi_tbl_{code}_{tech}_{rk}", width="stretch",
                               column_config={COST_LABELS["CF"]: st.column_config.NumberColumn(format="%.3f")})
    table = yours.rename(columns={v: k for k, v in COST_LABELS.items()})

    custom = apply_changes(cases, mult, cf_pp / 100, w_pp, table, extra, vom_add)
    problems = validate_cases(custom)
    for p in problems:
        st.error(p)
    if problems:
        st.stop()
    base_res, cust_res = run(cases, const), run(custom, const)
    res = base_res.merge(cust_res, on=["SSP", "Policy", "Year", "Technology"], suffixes=("_base", "_custom"))
    res["delta"] = res["lcoe_total_custom"] - res["lcoe_total_base"]
    changed = bool(abs(res["delta"]).max() > 1e-9)

    # ---- results
    st.markdown("### Results")
    yrs = sorted(res["Year"].unique())
    c1, c2, c3, c4 = st.columns([1, 1, 1.2, 1.2])
    head_year = c1.selectbox("Year built", yrs, index=0, key="gi_hy")
    head_ssp = c2.selectbox("SSP", ssps, index=min(1, len(ssps) - 1), key="gi_hs")
    r0 = res[(res["Year"] == head_year) & (res["SSP"] == head_ssp)].iloc[0]
    c3.metric("Your LCOE (USD/MWh)", f"{r0['lcoe_total_custom']:.1f}", delta=f"{r0['delta']:+.1f} vs model ({r0['lcoe_total_base']:.1f})" if changed else "same as model", delta_color="inverse")
    c4.metric("Your real WACC", f"{custom[(custom['Year'] == head_year) & (custom['SSP'] == head_ssp)]['r'].iloc[0] * 100:.2f}%",
              delta=f"{(custom[(custom['Year'] == head_year) & (custom['SSP'] == head_ssp)]['r'].iloc[0] - cases[(cases['Year'] == head_year) & (cases['SSP'] == head_ssp)]['r'].iloc[0]) * 100:+.2f} pp", delta_color="off")

    a, b = st.columns([3, 2])
    f = go.Figure()
    for s in ssps:
        d = res[res["SSP"] == s].sort_values("Year")
        f.add_scatter(x=d["Year"], y=d["lcoe_total_custom"], name=f"{s}: yours" if changed else s, mode="lines+markers", line=dict(color=SSP_COLORS[s], width=3))
        if changed:
            f.add_scatter(x=d["Year"], y=d["lcoe_total_base"], name=f"{s}: model", mode="lines", line=dict(color=SSP_COLORS[s], dash="dot", width=1.8), opacity=0.8)
    a.plotly_chart(style(f, "LCOE by year built", yt="USD/MWh", xt="Year built"), width="stretch")
    f = go.Figure()
    for p in PARTS:
        f.add_bar(name=PART_LABELS[p], x=["Model", "Yours"], y=[r0[f"{p}_base"], r0[f"{p}_custom"]], marker_color=PART_COLORS[p])
    f.update_layout(barmode="stack")
    b.plotly_chart(style(f, f"Cost breakdown ({head_ssp}, {head_year})", yt="USD/MWh"), width="stretch")
    st.caption("Self-check: with no changes, " + ("this page reproduces the stored model results for the selection." if reproduces_csv(cases, const) else "WARNING: this page does NOT reproduce the stored results; check 1_Base_LCOE/3_Data_Outputs/lcoe_results.csv."))

    # ---- comparison: ours vs yours always drawn; pin variations of your inputs
    d_o, d_y = res[res["SSP"] == head_ssp].sort_values("Year"), res[res["SSP"] == head_ssp].sort_values("Year")

    def now():
        return (f"{country} · {tech} · {head_ssp} · {'yours' if changed else 'model'}", d_y["Year"].tolist(), d_y["lcoe_total_custom"].round(2).tolist())
    shortcuts = {"All SSPs (yours)": lambda: [(f"{country} · {tech} · {s} · yours", *(lambda d: (d["Year"].tolist(), d["lcoe_total_custom"].round(2).tolist()))(res[res["SSP"] == s].sort_values("Year"))) for s in ssps]}
    compare_panel("gi", now, shortcuts, yt="LCOE (USD/MWh)",
                  auto=[("Our model", d_o["Year"], d_o["lcoe_total_base"].round(2), OURS, "dot"), ("Yours (now)", d_y["Year"], d_y["lcoe_total_custom"].round(2), YOURS, "solid")])
    st.caption("IRENA capex already includes grid connection: enter an all-in figure only if you want it counted once. Capacity factors in the model are regional values, so overriding them is usually the most important change. "
               "Your WACC is nominal and is converted with the model's inflation assumption.")
    footer()


# ====================================================================== UK helpers
POST_OPTS = {"Flat: curtailment and prices held at their 2050 level": ("flat", 0.0, 0.5),
             "Falling: curtailment fades to half by 2070 and prices follow their trend": ("fade", 0.0, 0.5)}
METRIC_ADJ, METRIC_MARGIN = "Adjusted LCOE (GBP/MWh)", "Merchant margin (GBP/MWh)"
BUCKETS = ["1  Surplus / system balancing", "2  Network constraints", "3  System security", "4  Price-driven / contractual"]
BUCKET_COLORS = ["#2a6fb0", "#e07b24", "#2a9d5c", "#8e44ad"]


def uk_load():
    """(R, S, m1, m2, cf, ct1, gp) or stops the page with a plain message."""
    R, err = load_results()
    S = load_scen()
    if err or S is None:
        st.error(err or f"Missing {FS.name}. Run 2_UK_Model/5_Sensitivity_Post2050/post2050_all_scenarios.py first.")
        st.stop()
    try:
        m1, m2, cf, ct1, gp = load_models()
    except Exception as e:
        st.error(f"Could not load the UK model code ({e.__class__.__name__}: {e}). Check that 2_UK_Model/3_M1, 4_M2 and 2_Data_Modification are in place.")
        st.stop()
    return R, S, m1, m2, cf, ct1, gp


def uk_pick_sidebar(m1, key, tech_label="Technology"):
    """The shared scenario picks of the two UK pages."""
    st.sidebar.header("Choose the case")
    p = {}
    p["ssp"] = st.sidebar.selectbox("SSP", SSPS, index=1, key=f"{key}_ssp")
    p["policy"] = st.sidebar.radio("Climate policy", ["Strong", "Weak"], horizontal=True, key=f"{key}_pol")
    p["wacc"] = st.sidebar.radio("Cost of capital", ["LOW", "CENTRAL", "HIGH"], index=1, horizontal=True, key=f"{key}_wacc")
    p["tech"] = st.sidebar.selectbox(tech_label, UK_TECHS, index=2, key=f"{key}_tech")
    st.sidebar.header("Curtailment")
    p["method"] = st.sidebar.radio("Method", ["Method 1", "Method 2"], horizontal=True, key=f"{key}_method", help="Method 1: FES curtailment plus a network layer. Method 2: Ueckerdt curve. See 'How the two methods work' on the page.")
    p["pth"] = st.sidebar.selectbox("FES pathway", list(m1.PATHWAYS), key=f"{key}_pth")
    p["grid"] = st.sidebar.selectbox("Grid path", list(m1.GRID_PATHS), format_func=lambda g: GRID_UI[g], key=f"{key}_grid", help="How the network (grid constraint) layer evolves.")
    p["post_name"] = st.sidebar.radio("After 2050", list(POST_OPTS), key=f"{key}_post", help="FES ends in 2050, so the 2040 and 2050 builds depend on this assumption.")
    p["post"] = POST_OPTS[p["post_name"]]
    return p


# ====================================================================== page 3: UK, model outputs
def uk_slice(R, S, method, wacc, ssp, policy, pth, grid, post, fx):
    s = S[(S["Method"] == method) & (S["WACC case"] == wacc) & (S["SSP"] == ssp) & (S["Policy"] == policy) & (S["FES pathway"] == pth) & (S["Grid path"] == grid) & (S["Post-2050 c"] == post)]
    r = R[(R["WACC case"] == wacc) & (R["SSP"] == ssp) & (R["Policy"] == policy)].drop_duplicates(["Technology", "Build year"])[["Technology", "Build year", "LCOE_USD_MWh"]]
    s = s.merge(r, on=["Technology", "Build year"])
    s = s.assign(LCOE_GBP=s["LCOE_USD_MWh"] * fx, ceff_pct=s["c_eff"] * 100)
    return s.sort_values(["Technology", "Build year"])


def page_uk_out():
    st.title("UK wind and solar: curtailment-adjusted LCOE")
    st.caption("Great Britain, three technologies, real 2026 GBP. Curtailment (output the system cannot use) raises the cost of every delivered MWh; the merchant margin compares the adjusted cost "
               "with the price the plant captures, before tax, subsidy and financing structure.")
    R, S, m1, m2, cf, ct1, gp = uk_load()
    FX = m1.GBP_PER_USD
    p = uk_pick_sidebar(m1, "uo")
    year = st.sidebar.select_slider("Build year", options=MIL, value=2030, key="uo_year")
    margin_col = "Margin_lifetime_GBP_MWh" if p["post"][0] == "flat" else "Margin_lifetime_trend_GBP_MWh"
    d = uk_slice(R, S, p["method"], p["wacc"], p["ssp"], p["policy"], p["pth"], p["grid"], p["post"][0], FX)
    if d.empty:
        st.warning("No results for this combination.")
        footer()
        st.stop()
    row = d[(d["Technology"] == p["tech"]) & (d["Build year"] == year)].iloc[0]
    k1, k2, k3 = st.columns(3)
    k1.metric(f"Adjusted LCOE, {p['tech']} built {year}", f"{row['adj_LCOE_GBP_MWh']:.1f} GBP/MWh", delta=f"{row['adj_LCOE_GBP_MWh'] - row['LCOE_GBP']:+.1f} vs unadjusted {row['LCOE_GBP']:.1f}", delta_color="inverse")
    k2.metric("Effective curtailment (%)", f"{row['ceff_pct']:.1f}%", help="Average curtailment over the plant's life, discounted and after output degradation.")
    k3.metric("Merchant margin", f"{row[margin_col]:+.1f} GBP/MWh", help="Captured price minus adjusted LCOE; positive = profitable before tax and financing structure.")

    metric = st.radio("Chart shows", [METRIC_ADJ, METRIC_MARGIN], horizontal=True, key="uo_metric", label_visibility="collapsed")
    a, b = st.columns([3, 2])
    f = go.Figure()
    for t in UK_TECHS:
        x = d[d["Technology"] == t]
        col = TECH_COLORS[t]
        if metric == METRIC_ADJ:
            f.add_scatter(x=x["Build year"], y=x["adj_LCOE_GBP_MWh"], name=t, mode="lines+markers", line=dict(color=col, width=3))
            f.add_scatter(x=x["Build year"], y=x["LCOE_GBP"], name=f"{t}, unadjusted", mode="lines", line=dict(color=col, dash="dot", width=1.6), opacity=0.85)
        else:
            f.add_scatter(x=x["Build year"], y=x[margin_col], name=t, mode="lines+markers", line=dict(color=col, width=3))
    if metric == METRIC_MARGIN:
        f.add_hline(y=0, line_dash="dot", line_color="#999")
    a.plotly_chart(style(f, metric.split(" (")[0] + " by build year", yt="GBP/MWh", xt="Build year"), width="stretch")
    f = go.Figure()
    for t in UK_TECHS:
        x = d[d["Technology"] == t]
        f.add_scatter(x=x["Build year"], y=x["ceff_pct"], name=t, mode="lines+markers", line=dict(color=TECH_COLORS[t], width=3))
    b.plotly_chart(style(f, "Effective curtailment (%) by build year", yt="%", xt="Build year"), width="stretch")
    method_explainer()

    # ---- comparison (the chosen technology; follows the chart's metric)
    def ser(**kw):
        q = {**dict(method=p["method"], wacc=p["wacc"], ssp=p["ssp"], policy=p["policy"], pth=p["pth"], grid=p["grid"]), **kw}
        x = uk_slice(R, S, q["method"], q["wacc"], q["ssp"], q["policy"], q["pth"], q["grid"], p["post"][0], FX)
        x = x[x["Technology"] == p["tech"]]
        return x["Build year"].tolist(), x["adj_LCOE_GBP_MWh" if metric == METRIC_ADJ else margin_col].round(2).tolist()
    base_lab = lambda **kw: " · ".join([p["tech"], kw.get("method", p["method"]), kw.get("ssp", p["ssp"]), kw.get("pth", p["pth"]), GRID_UI[kw.get("grid", p["grid"])]])
    shortcuts = {"All SSPs": lambda: [(f"{p['tech']} · {s}", *ser(ssp=s)) for s in SSPS],
                 "Method 1 vs Method 2": lambda: [(base_lab(method=m), *ser(method=m)) for m in ("Method 1", "Method 2")],
                 "All grid paths": lambda: [(f"{p['tech']} · {GRID_UI[g]}", *ser(grid=g)) for g in m1.GRID_PATHS],
                 "All FES pathways": lambda: [(f"{p['tech']} · {q}", *ser(pth=q)) for q in m1.PATHWAYS]}
    compare_panel("uo", lambda: (base_lab(), *ser()), shortcuts, yt=metric, zero=(metric == METRIC_MARGIN))
    sources_box("uk")
    footer()


# ====================================================================== UK calculation core (curtailment buckets, prices, FX)
def uk_apply_post(c, CYa, post):
    """c after 2050: flat (unchanged: FES ends in 2050), up/down by x pp, or fade to a share of c(2050) by 2070."""
    mode, shift, frac = post
    c = np.array(c, float)
    after = CYa > 2050
    i50 = list(CYa).index(2050)
    if mode == "plus":
        c[after] += shift
    elif mode == "minus":
        c[after] -= shift
    elif mode == "fade":
        f = np.clip((CYa - 2050) / 20.0, 0, 1)
        c[after] = c[i50] * (1 - (1 - frac) * f[after])
    return np.clip(c, 0.0, 0.95)


def uk_buckets(m1, cf, gp, method, tech, pth, grid, baseline, shift2, edits, post):
    """The four curtailment buckets by calendar year and the combined path c = 1 - prod(1 - c_i).
    Method 1: bucket 1 = c_FES; Method 2: bucket 1 = c_FES(2026) + gamma increment / (1 - c2) (exactly the Method 2 formula); bucket 2 = baseline x grid-path multiplier;
    buckets 3 and 4 start at 0. edits: {bucket index: array over MIL (fractions, NaN = keep)}; a typed value replaces the bucket at that milestone year (ramped linearly between milestones)."""
    CYa = np.array(m1.CAL_YEARS)
    i0 = list(CYa).index(2026)
    idx = [list(CYa).index(y) for y in MIL]
    c2 = baseline * m1.multiplier(grid)
    if method == "Method 1":
        c1 = np.array(cf[(pth, tech)], float)
    else:
        g = gp[pth][0].reindex(m1.CAL_YEARS).ffill()
        dg = np.where(CYa <= 2026, 0.0, g.to_numpy() - g.loc[2026])
        c1 = cf[(pth, tech)][i0] + dg / (1 - c2) + shift2
    b = [np.array(c1, float), np.array(c2, float), np.zeros(len(CYa)), np.zeros(len(CYa))]
    for i, arr in (edits or {}).items():
        d = np.where(np.isnan(arr), 0.0, np.asarray(arr, float) - b[i][idx])
        b[i] = b[i] + np.interp(CYa, MIL, d)
    b = [np.clip(x, 0.0, 0.95) for x in b]
    keep = np.ones(len(CYa))
    for x in b:
        keep = keep * (1 - x)
    return dict(c=uk_apply_post(1 - keep, CYa, post), b=b, raw=1 - keep, years=CYa)


@st.cache_resource(show_spinner=False)
def orit_tables():
    m1, *_ = load_models()
    return m1.price_table(), m1.price_arrays(), m1.price_arrays(trend=True)


def uk_prices(m1, tech, Y, prices):
    """(baseload in build year, captured price in build year, captured flat-after-2050 array, captured trend array) over calendar years."""
    CYa = np.array(m1.CAL_YEARS)
    if prices["kind"] == "ORIT":
        pt, (who, cap), (who_t, cap_t) = orit_tables()
        r = pt[(pt.Technology == tech) & (pt["Build year"] == Y)].iloc[0]
        return float(r["Wholesale_GBP_MWh"]), float(r["Wholesale_GBP_MWh"] * r["VF"]), cap[tech], cap_t[tech]
    if prices["kind"] == "realised":                              # fixed real price per MWh delivered (CfD strike, PPA)
        P = prices["P"]
        return P, P, np.full(len(CYa), P), np.full(len(CYa), P)
    B0, g, disc = prices["B0"], prices["g"], prices["disc"]
    path = lambda y: np.maximum(0.0, B0 * (1 + g) ** (np.maximum(y, 2026) - 2026))
    return float(path(np.array(Y))), float(path(np.array(Y)) * (1 - disc)), path(np.minimum(CYa, 2050)) * (1 - disc), path(CYa) * (1 - disc)


def uk_calc(m1, tech, Y, v, grid_capex, balancing, c_arr, fx, prices):
    """One build year. v = plant inputs (OC, FOM, VOM, CF, wacc_nominal_pct, T, n, d, decom_share, D, inflation_pct). grid_capex (USD/kW) is added to the overnight capex;
    balancing (USD/MWh delivered) is added to the adjusted LCOE. fx = GBP per USD, a number or an array over calendar years (then averaged with the discounted output weights)."""
    const = load_const()
    r = (1 + v["wacc_nominal_pct"] / 100) / (1 + v["inflation_pct"] / 100) - 1

    def parts(oc_extra):
        row = pd.DataFrame([{"Technology": tech, "r": r, "OC": v["OC"] + oc_extra, "FOM": v["FOM"], "VOM": v["VOM"], "CF": v["CF"], "T": v["T"], "n": v["n"],
                             "d": v["d"], "decom_share": v["decom_share"], "D": v["D"], "eta": np.nan, "gas_price_hhv": np.nan, "carbon_price": np.nan, "emission_factor": np.nan}])
        return lcoe(row, const).iloc[0]
    p0, p1 = parts(0.0), parts(grid_capex)
    fixed = p1["lcoe_capital"] + p1["lcoe_fixed_om"] + p1["lcoe_decom"]
    var = p1["lcoe_variable_om"]
    n = int(v["n"])
    t = np.arange(1, n + 1)
    w = (1 + r) ** -t * (1 - v["d"]) ** (t - 1)
    ii = np.minimum(int(Y) + t - m1.CAL_YEARS[0], len(m1.CAL_YEARS) - 1)
    c_t = c_arr[ii]
    ceff = float((w * c_t).sum() / w.sum())
    adj = fixed / (1 - ceff) + var                                   # USD/MWh, before balancing
    adj_all = adj + balancing
    fx_eff = float((w * np.asarray(fx)[ii]).sum() / w.sum()) if np.ndim(fx) else float(fx)
    who_Y, cap_Y, cap_flat, cap_trend = uk_prices(m1, tech, int(Y), prices)
    wd = w * (1 - c_t)
    lev, lev_t = float((wd * cap_flat[ii]).sum() / wd.sum()), float((wd * cap_trend[ii]).sum() / wd.sum())
    adj_g = adj_all * fx_eff
    return dict(r=r, p0=p0, p1=p1, lcoe_base=p0["lcoe_total"], lcoe_grid=p1["lcoe_total"], fixed=fixed, var=var, ceff=ceff, adj=adj, adj_all=adj_all, adj_g=adj_g, fx_eff=fx_eff,
                balancing=balancing, who_Y=who_Y, cap_Y=cap_Y, lev=lev, lev_t=lev_t, c_t=c_t,
                m_build=cap_Y - adj_g, m_life=lev - adj_g, m_trend=lev_t - adj_g, m_naive=who_Y - p0["lcoe_total"] * fx_eff)


def uk_plant(Lb, mult, cf_pp, w_pp, table, vom_add=0.0):
    """Cost inputs by milestone build year after the sliders and the typed year-by-year cells (NaN = keep)."""
    ed = Lb.set_index("Year")[COST_COLS].astype(float).copy()
    for k in ("OC", "FOM"):
        ed[k] *= mult[k]
    ed["VOM"] = (ed["VOM"] + vom_add).clip(lower=0.0)  # adder in USD/MWh, not a %, so it still works when the model VOM is 0
    ed["CF"] += cf_pp
    ed["wacc_nominal_pct"] += w_pp
    for yr in table.index:
        for c in table.columns:
            if yr in ed.index and pd.notna(table.loc[yr, c]):
                ed.loc[yr, c] = float(table.loc[yr, c])
    ed["CF"] = ed["CF"].clip(0.01, 0.99)
    return ed


def uk_sweep(m1, tech, ed, other, c_arr, grid_capex, balancing, fx, prices, years=range(2026, 2051)):
    rows = []
    for yy in years:
        v = {c: float(np.interp(yy, ed.index, ed[c])) for c in COST_COLS}
        v.update(other)
        r = uk_calc(m1, tech, yy, v, grid_capex, balancing, c_arr, fx, prices)
        rows.append(dict(Year=yy, base=r["lcoe_base"] * r["fx_eff"], adj=r["adj_g"], ceff=r["ceff"] * 100, m_life=r["m_life"], m_trend=r["m_trend"], m_build=r["m_build"]))
    return pd.DataFrame(rows)


# ====================================================================== page 4: UK, your inputs
def page_uk_in():
    st.title("UK: your inputs")
    st.caption("Change our assumptions for one technology and see the adjusted LCOE and merchant margin from your point of view. Our model's number stays under every control; "
               "your line is solid, ours is dotted. Real 2026 prices; merchant margin only (no CfD, tax or financing structure unless you enter a realised price).")
    R, S, m1, m2, cf, ct1, gp = uk_load()
    try:
        L, _ = load_lcoe_cases()
    except Exception as e:
        st.error(f"Could not load the UK cost data ({e.__class__.__name__}: {e}). Check that 1_Base_LCOE/ and 2_UK_Model/ are in the project folder.")
        st.stop()
    p = uk_pick_sidebar(m1, "ui")
    tech, ssp, policy, wacc, method, pth, grid, post = p["tech"], p["ssp"], p["policy"], p["wacc"], p["method"], p["pth"], p["grid"], p["post"]
    Y = st.sidebar.slider("Build year", 2026, 2050, 2030, 1, key="ui_year", help="Any year 2026 to 2050. The model has values for 2026, 2030, 2035, 2040 and 2050; years in between are interpolated linearly.")
    rk = st.session_state.get("ui_reset", 0)
    Lb = L[(L["Technology"] == tech) & (L["SSP"] == ssp) & (L["Policy"] == policy) & (L["WACC_case"] == wacc)].sort_values("Year")
    base_row = Lb.iloc[0]
    other = {k: float(base_row[k]) for k in ("T", "n", "d", "decom_share", "D", "inflation_pct")}
    CYa = np.array(m1.CAL_YEARS)
    idx = [list(CYa).index(y) for y in MIL]
    model_base = float(m1.C_TECH_BASE[tech])

    h1, h2 = st.columns([6, 1])
    h1.markdown("### Your assumptions")
    if h2.button("Reset assumptions", width="stretch", key="ui_resetbtn"):
        st.session_state["ui_reset"] = rk + 1
        st.rerun()

    # ---------------- costs
    st.markdown("**Plant costs**  (apply to every build year)")
    cols = st.columns(5)
    mult = {}
    ref = Lb.iloc[0]
    for col, k, lab in zip(cols[:2], ["OC", "FOM"], ["Capex", "Fixed O&M"]):
        pct = col.slider(f"{lab} (% of model)", 50, 200, 100, 5, key=f"ui_{k}_{rk}")
        mult[k] = pct / 100
        with col:
            slidercap(f"{ref[k] * pct / 100:,.0f} {INPUT_SPECS[k][1]}  ·  model {ref[k]:,.0f} (2026 build)")
    vom_add = cols[2].slider("Variable O&M (+USD/MWh)", -20.0, 30.0, 0.0, 0.5, key=f"ui_VOM_{rk}",
                             help="Added to the model's variable O&M in every build year (floored at 0). An adder, not a %, because the model VOM is 0 for several technologies.")
    with cols[2]:
        slidercap(f"{max(ref['VOM'] + vom_add, 0.0):,.1f} USD/MWh  ·  model {ref['VOM']:,.1f} (2026 build)")
    cf_pp = cols[3].slider("Capacity factor (pp)", -15.0, 15.0, 0.0, 0.5, key=f"ui_cf_{rk}")
    with cols[3]:
        slidercap(f"{ref['CF'] * 100 + cf_pp:.1f}%  ·  model {ref['CF'] * 100:.1f}%")
    w_pp = cols[4].slider("Nominal WACC (pp)", -5.0, 10.0, 0.0, 0.25, key=f"ui_w_{rk}")
    with cols[4]:
        slidercap(f"{ref['wacc_nominal_pct'] + w_pp:.2f}%  ·  model {ref['wacc_nominal_pct']:.2f}%")
    with st.expander("Set plant costs year by year (for your own numbers)"):
        st.caption("Left: our model's values (locked). Right: type your own value for a milestone build year; blank keeps the slider result. Years in between are interpolated.")
        t1, t2 = st.columns(2)
        t1.markdown("**Our model**")
        t1.dataframe(Lb.set_index("Year")[COST_COLS].rename(columns=COST_LABELS).round(4), width="stretch")
        t2.markdown("**Yours**")
        yours = t2.data_editor(pd.DataFrame(np.nan, index=pd.Index(MIL, name="Year"), columns=list(COST_LABELS.values())), key=f"ui_tbl_{tech}_{ssp}_{policy}_{wacc}_{rk}", width="stretch",
                               column_config={COST_LABELS["CF"]: st.column_config.NumberColumn(format="%.3f")})
    table = yours.rename(columns={v: k for k, v in COST_LABELS.items()})
    ed = uk_plant(Lb, mult, cf_pp / 100, w_pp, table, vom_add)
    ed0 = uk_plant(Lb, {"OC": 1, "FOM": 1}, 0.0, 0.0, table.iloc[0:0])
    bad = validate_cases(ed.rename(columns={}))
    for b_ in bad:
        st.error(b_)
    if bad:
        st.stop()

    # ---------------- grid connection and balancing
    st.markdown("**Extra costs on top of our model**")
    x1, x2, _ = st.columns([1, 1, 1])
    grid_capex = x1.slider("Additional grid connection capex (USD/kW)", 0, 1000, 0, 10, key=f"ui_gc_{rk}",
                           help="Added to the overnight capex, so it is financed, decommissioned and spread over the curtailed output like the rest of the plant. "
                                "IRENA capex already includes some grid connection for most countries: enter only what is on top, to avoid counting it twice.")
    with x1:
        slidercap("model: 0 (included in IRENA capex)")
    balancing = x2.slider("Balancing costs (USD/MWh delivered)", 0.0, 10.0, 0.0, 0.1, key=f"ui_bal_{rk}",
                          help="Added to the adjusted LCOE per delivered MWh. Balancing only (forecast-error and reserve cost); curtailment and constraint costs are already in the adjusted LCOE. "
                               "Roughly 0.5 to 4 USD/MWh at low-to-moderate wind and solar shares (OECD NEA 2019; Heptonstall and Gross 2021). "
                               "GB reserve cost is up to about 7 to 8 USD/MWh (UKERC 2017), and 15 or more at high shares or low flexibility. "
                               "EUR and GBP figures were converted at assumed exchange rates. Sources are listed at the foot of the page.")
    with x2:
        slidercap("model: 0. Literature: about 0.5 to 4 (GB up to 8)")

    # ---------------- curtailment, bucket by bucket
    st.markdown("**Curtailment, bucket by bucket**")
    c1_, c2_ = st.columns(2)
    baseline = c1_.slider(f"Network constraint baseline, {tech} (%)", 0.0, 40.0, model_base * 100, 0.5, key=f"ui_base_{tech}_{rk}") / 100
    with c1_:
        slidercap(f"model {model_base * 100:.1f}% (IEA Renewables 2025: onshore 8%, offshore 11%; solar 0% is an assumption). Multiplied by the grid path ({GRID_UI[grid]}).")
    shift2 = c2_.slider("Shift Method 2 surplus curve (pp)", -10.0, 10.0, 0.0, 0.5, key=f"ui_sh2_{rk}", disabled=(method != "Method 2")) / 100
    with c2_:
        slidercap("Method 2 only: moves bucket 1 up or down in every year, for example a more congested system than FES implies.")
    model_b = uk_buckets(m1, cf, gp, method, tech, pth, grid, model_base, 0.0, None, post)
    with st.expander("Set curtailment by bucket and year (for your own numbers)"):
        st.caption("Rows are the four buckets. Left: our model (locked). Right: type your own curtailment (%) for a calendar year; blank keeps ours. A typed value replaces that bucket in that year; years in between are interpolated.")
        t1, t2 = st.columns(2)
        t1.markdown("**Our model (%)**")
        t1.dataframe(pd.DataFrame([x[idx] * 100 for x in model_b["b"]], index=BUCKETS, columns=MIL).round(2), width="stretch")
        t2.markdown("**Yours (%)**")
        cy = t2.data_editor(pd.DataFrame(np.nan, index=BUCKETS, columns=MIL), key=f"ui_cur_{tech}_{method}_{pth}_{grid}_{rk}", width="stretch")
    edits = {i: cy.iloc[i].to_numpy(float) / 100 for i in range(4) if cy.iloc[i].notna().any()}
    yb = uk_buckets(m1, cf, gp, method, tech, pth, grid, baseline, shift2, edits, post)

    # ---------------- revenue and FX
    st.markdown("### Revenue and FX")
    rv, fxc = st.columns(2)
    pt, _, _ = orit_tables()
    r26 = pt[(pt.Technology == tech) & (pt["Build year"] == 2026)].iloc[0]
    mode = rv.radio("Revenue", ["Our default (ORIT H1 2026)", "My price path", "My realised GBP/MWh"], key=f"ui_rev_{rk}",
                    help="Default: baseload price x capture discount by period (ORIT). My price path: your baseload price and capture discount. My realised price: a fixed real price per MWh delivered, "
                         "for example a CfD strike or PPA price; it replaces the capture-discount step.")
    prices, prices0 = {"kind": "ORIT"}, {"kind": "ORIT"}
    if mode.startswith("My price"):
        q = rv.columns(3)
        b0 = q[0].slider("Baseload 2026 (GBP/MWh)", 20.0, 200.0, float(round(r26["Wholesale_GBP_MWh"])), 1.0, key=f"ui_b0_{tech}_{rk}")
        g_ = q[1].slider("Real price change (% a year, to 2050)", -5.0, 5.0, 0.0, 0.1, key=f"ui_g_{rk}")
        dsc = q[2].slider("Capture discount (%)", 0.0, 60.0, float(round((1 - r26["VF"]) * 100)), 1.0, key=f"ui_dsc_{tech}_{rk}")
        prices = {"kind": "own", "B0": b0, "g": g_ / 100, "disc": dsc / 100}
        rv.caption(f"Model: baseload {r26['Wholesale_GBP_MWh']:.0f} GBP/MWh in 2026, capture discount {(1 - r26['VF']) * 100:.0f}% (ORIT; varies by period).")
    elif mode.startswith("My realised"):
        cap_def = uk_prices(m1, tech, Y, prices0)[1]
        P = rv.slider("Realised price (GBP/MWh, real 2026)", 0.0, 300.0, float(round(cap_def)), 1.0, key=f"ui_P_{tech}_{Y}_{rk}")
        prices = {"kind": "realised", "P": P}
        rv.caption(f"Model: captured price in the {Y} build period is {cap_def:.1f} GBP/MWh. Your price is held constant in real terms over the plant's life.")
    fxmode = fxc.radio("Exchange rate (USD per GBP)", ["Fixed", "Real drift", "Year by year"], horizontal=True, key=f"ui_fxm_{rk}",
                       help="The model costs are in USD and the revenue in GBP. Our placeholder is 1.34 USD per GBP, fixed.")
    fx0 = fxc.slider("USD per GBP", 1.00, 1.80, USD_PER_GBP, 0.01, key=f"ui_fx0_{rk}", disabled=(fxmode == "Year by year"))
    usd = np.full(len(CYa), fx0)
    if fxmode == "Real drift":
        gd = fxc.slider("GBP real change (% a year)", -3.0, 3.0, 0.0, 0.1, key=f"ui_fxg_{rk}", help="Positive: GBP strengthens in real terms (more USD per GBP).")
        usd = fx0 * (1 + gd / 100) ** (np.maximum(CYa, 2026) - 2026)
    elif fxmode == "Year by year":
        ft = fxc.data_editor(pd.DataFrame({"USD per GBP": [USD_PER_GBP] * len(MIL)}, index=pd.Index(MIL, name="Calendar year")), key=f"ui_fxt_{rk}", width="stretch")
        usd = np.interp(CYa, MIL, ft["USD per GBP"].fillna(USD_PER_GBP).to_numpy(float))
    fx = 1.0 / usd
    fx_model = 1.0 / USD_PER_GBP
    if fxmode == "Fixed":
        fx = float(fx[0])
    fxc.caption("Model: 1.34 USD per GBP, fixed. With a changing rate the cost is converted with the discounted-output-weighted average over the plant's life.")

    # ---------------- run: ours and yours
    sweep_y = uk_sweep(m1, tech, ed, other, yb["c"], grid_capex, balancing, fx, prices)
    sweep_o = uk_sweep(m1, tech, ed0, other, model_b["c"], 0.0, 0.0, fx_model, {"kind": "ORIT"})
    vY = {**{c: float(np.interp(Y, ed.index, ed[c])) for c in COST_COLS}, **other}
    vY0 = {**{c: float(np.interp(Y, ed0.index, ed0[c])) for c in COST_COLS}, **other}
    ry = uk_calc(m1, tech, Y, vY, grid_capex, balancing, yb["c"], fx, prices)
    ro = uk_calc(m1, tech, Y, vY0, 0.0, 0.0, model_b["c"], fx_model, {"kind": "ORIT"})
    mkey = "m_life" if post[0] == "flat" else "m_trend"
    changed = abs(ry["adj_g"] - ro["adj_g"]) > 1e-9 or abs(ry[mkey] - ro[mkey]) > 1e-9

    # ---------------- results
    st.markdown("### Results")
    st.caption(f"{tech} · {ssp} · {policy} · {wacc} · {method}, {p['pth']}, {GRID_UI[grid]} · built {Y} · after 2050: {p['post_name'].split(':')[0].lower()}")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Your adjusted LCOE", f"{ry['adj_g']:.1f} GBP/MWh", delta=f"{ry['adj_g'] - ro['adj_g']:+.1f} vs model ({ro['adj_g']:.1f})" if changed else "same as model", delta_color="inverse")
    k2.metric("Your effective curtailment (%)", f"{ry['ceff'] * 100:.1f}%", delta=f"{(ry['ceff'] - ro['ceff']) * 100:+.1f} pp vs model ({ro['ceff'] * 100:.1f}%)" if changed else "same as model", delta_color="inverse")
    k3.metric("Your merchant margin", f"{ry[mkey]:+.1f} GBP/MWh", delta=f"{ry[mkey] - ro[mkey]:+.1f} vs model ({ro[mkey]:+.1f})" if changed else "same as model")
    k4.metric("Your real WACC", f"{ry['r'] * 100:.2f}%", delta=f"{(ry['r'] - ro['r']) * 100:+.2f} pp", delta_color="off")

    metric = st.radio("Chart shows", [METRIC_ADJ, METRIC_MARGIN], horizontal=True, key="ui_metric", label_visibility="collapsed")
    a, b = st.columns([3, 2])
    ycol = "adj" if metric == METRIC_ADJ else mkey
    f = go.Figure()
    f.add_scatter(x=sweep_o["Year"], y=sweep_o[ycol], name="Our model", mode="lines", line=dict(color=OURS, dash="dot", width=2.2))
    f.add_scatter(x=sweep_y["Year"], y=sweep_y[ycol], name="Yours", mode="lines", line=dict(color=YOURS, width=3.2))
    if metric == METRIC_ADJ:
        f.add_scatter(x=sweep_y["Year"], y=sweep_y["base"], name="Unadjusted LCOE (yours)", mode="lines", line=dict(color="#9aa3af", width=1.4))
    else:
        f.add_hline(y=0, line_dash="dot", line_color="#999")
    f.add_vline(x=Y, line_dash="dash", line_color="#c9ced6")
    a.plotly_chart(style(f, f"{metric.split(' (')[0]} by build year, {tech}", yt="GBP/MWh", xt="Build year"), width="stretch")
    m = CYa <= 2070
    f = go.Figure()
    raw = np.where(yb["raw"] > 1e-12, yb["raw"], 1.0)
    keep = np.ones(len(CYa))
    for i, nm in enumerate(BUCKETS):
        contrib = keep * yb["b"][i] * (yb["c"] / raw)
        keep = keep * (1 - yb["b"][i])
        f.add_scatter(x=CYa[m], y=contrib[m] * 100, name=nm, mode="lines", stackgroup="c", line=dict(width=0.5, color=BUCKET_COLORS[i]), fillcolor=BUCKET_COLORS[i] + "99")
    f.add_scatter(x=CYa[m], y=model_b["c"][m] * 100, name="Our model (total)", mode="lines", line=dict(color=OURS, dash="dot", width=2.2))
    b.plotly_chart(style(f, "Curtailment by bucket, calendar year (%)", yt="% of potential output", xt="Calendar year"), width="stretch")

    f = go.Figure(go.Waterfall(x=["Base LCOE", "Grid connection", "Curtailment", "Balancing", "All-in adjusted LCOE"], measure=["absolute", "relative", "relative", "relative", "total"],
                               y=[ry["lcoe_base"] * ry["fx_eff"], (ry["lcoe_grid"] - ry["lcoe_base"]) * ry["fx_eff"], (ry["adj"] - ry["lcoe_grid"]) * ry["fx_eff"], balancing * ry["fx_eff"], None],
                               text=[f"{ry['lcoe_base'] * ry['fx_eff']:.1f}", f"{(ry['lcoe_grid'] - ry['lcoe_base']) * ry['fx_eff']:+.1f}", f"{(ry['adj'] - ry['lcoe_grid']) * ry['fx_eff']:+.1f}",
                                     f"{balancing * ry['fx_eff']:+.1f}", f"{ry['adj_g']:.1f}"], textposition="outside"))
    cap_line = {"m_life": ry["lev"], "m_trend": ry["lev_t"]}[mkey]
    f.add_hline(y=cap_line, line_dash="dot", line_color="green", annotation_text="captured price (GBP/MWh)")
    st.plotly_chart(style(f, f"From base LCOE to all-in adjusted LCOE, built {Y} (GBP/MWh)", h=360, legend=False), width="stretch")
    method_explainer()

    # ---------------- comparison: ours vs yours always drawn; pin variations
    def now():
        return (f"{tech} · {method} · {ssp} · yours", sweep_y["Year"].tolist(), sweep_y[ycol].round(2).tolist())
    compare_panel("ui", now, {}, yt=metric, zero=(metric == METRIC_MARGIN),
                  auto=[("Our model", sweep_o["Year"], sweep_o[ycol].round(2), OURS, "dot"), ("Yours (now)", sweep_y["Year"], sweep_y[ycol].round(2), YOURS, "solid")])
    st.caption("Merchant margin only: no CfD or subsidy, tax or financing structure unless you enter a realised price. Average, not marginal, curtailment: a new plant in a congested zone would see more. "
               "Bucket 4 (price-driven curtailment) may overlap with the capture discount in the default prices.")
    sources_box("uk")
    footer()


# ====================================================================== router
PAGES = {"Global: model outputs": page_global_out, "Global: your inputs": page_global_in, "UK: model outputs": page_uk_out, "UK: your inputs": page_uk_in}
st.sidebar.title("LCOE tools")
page = st.sidebar.radio("Page", list(PAGES), key="app_page", label_visibility="collapsed")
st.sidebar.divider()
PAGES[page]()
