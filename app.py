"""
Group 17: Forecasting Inflation in Nigeria
SEN 381 Data Science Projects - Plotly Dash dashboard

Run on your computer:   python app.py    then open http://127.0.0.1:8050
Run on Render:          gunicorn app:server

The file has four parts: 1. Load and summarise  2. Helpers  3. Layout  4. Callbacks
"""
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output

# ----------------------------------------------------------------------------
# 1. LOAD AND SUMMARISE
#    The same calculations as the EDA notebook, so every number matches it.
# ----------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
df = pd.read_csv(os.path.join(HERE, "inflation_fx_monthly_clean.csv"), parse_dates=["period"])
df = df.rename(columns={"exchange_rate_ngn_usd_monthly_avg": "fx"}).set_index("period").sort_index()

df["fx_mom_pct"] = df["fx"].pct_change() * 100       # % rise in naira per dollar = depreciation
df["fx_yoy_pct"] = df["fx"].pct_change(12) * 100
df["gap"] = df["food_yoy_pct"] - df["headline_yoy_pct"]

SERIES = ["Headline", "Food", "Core"]
YOY = {"Headline": "headline_yoy_pct", "Food": "food_yoy_pct", "Core": "core_yoy_pct"}
MOM = {"Headline": "headline_mom_pct", "Food": "food_mom_pct", "Core": "core_mom_pct"}
COLOUR = {"Headline": "#257de0", "Food": "#f47230", "Core": "#00b894", "FX": "#6a4ce2"}

# Policy shock periods (dates from CBN and NBS announcements)
SHOCKS = pd.DataFrame(
    [("2016-06-01", "A", "Naira float", "CBN ends the ₦197 peg and floats the naira"),
     ("2019-08-01", "B", "Border closure", "Land borders closed to goods trade"),
     ("2020-03-01", "C", "COVID devaluation", "Official rate moved from ₦306 to ₦360"),
     ("2023-06-01", "D", "Subsidy + FX reform", "Fuel subsidy removed and FX windows unified"),
     ("2024-02-01", "E", "Second devaluation", "Sharp devaluation after the rate method changed"),
     ("2025-01-01", "F", "CPI rebasing", "NBS rebases CPI to 2024 = 100 (statistical break)")],
    columns=["date", "code", "short", "description"])
SHOCKS["date"] = pd.to_datetime(SHOCKS["date"])
FX_SHOCKS = SHOCKS[SHOCKS["code"].isin(["A", "C", "D", "E"])]     # the four devaluations
REBASE = pd.Timestamp("2025-01-01")                              # CPI series breaks here

YEAR_MIN, YEAR_MAX = int(df.index.year.min()), int(df.index.year.max())
LAST = df.index[-1]

# ---- Numbers behind the findings (one block per research question) ----------
head, food, fx = df["headline_yoy_pct"], df["food_yoy_pct"], df["fx"]
gap = df["gap"].dropna()

# Q4: headline inflation 6 and 12 months after each devaluation
rise6 = {}
for _, s in FX_SHOCKS.iterrows():
    before = s["date"] - pd.DateOffset(months=1)
    rise6[s["code"]] = head[s["date"] + pd.DateOffset(months=6)] - head[before]
d_before = head[pd.Timestamp("2023-05-01")]
d_after = head[pd.Timestamp("2024-06-01")]

# Q5: correlation of inflation with FX depreciation k months earlier
LAGS = list(range(0, 13))
lag_tab = pd.DataFrame({name: [df[col].corr(df["fx_yoy_pct"].shift(k)) for k in LAGS]
                        for name, col in YOY.items()}, index=LAGS)

# Q6: average month-on-month inflation by calendar month, before the rebasing
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
pre = df[df.index < REBASE]
season = pre.groupby(pre.index.month)["headline_mom_pct"].mean()

QUESTIONS = {
    "Q1": "How has headline inflation trended since 2016?",
    "Q2": "How does food inflation compare with headline inflation?",
    "Q3": "How has the naira/dollar exchange rate moved?",
    "Q4": "What happened to inflation after the major policy shocks?",
    "Q5": "How closely does inflation follow the exchange rate, and with what delay?",
    "Q6": "Is there a seasonal pattern in monthly inflation?",
}
FINDINGS = {
    "Q1": (f"Headline inflation averaged {head.mean():.1f}% from 2016 to 2026, peaked at {head.max():.1f}% in "
           f"{head.idxmax():%b %Y} and stood at {head.iloc[-1]:.1f}% in {LAST:%b %Y}."),
    "Q2": (f"Food inflation was above headline in {(gap > 0).sum()} of {len(gap)} months ({(gap > 0).mean():.0%}), "
           f"by {gap.mean():.1f} points on average; it peaked at {food.max():.1f}% in {food.idxmax():%b %Y}."),
    "Q3": (f"The dollar went from ₦{fx.iloc[0]:,.2f} ({df.index[0]:%b %Y}) to ₦{fx.iloc[-1]:,.0f} ({LAST:%b %Y}), "
           f"{fx.iloc[-1] / fx.iloc[0]:.1f} times as many naira. The rate moved less than 1% in "
           f"{(df['fx_mom_pct'].abs() < 1).sum()} of {df['fx_mom_pct'].notna().sum()} months and jumped "
           f"{df['fx_mom_pct'].max():.0f}% in {df['fx_mom_pct'].idxmax():%b %Y}."),
    "Q4": (f"Headline inflation was higher six months after all four devaluations, by {min(rise6.values()):.1f} to "
           f"{max(rise6.values()):.1f} points. After the June 2023 reforms it rose from {d_before:.1f}% to "
           f"{d_after:.1f}% within 12 months."),
    "Q5": (f"Yearly naira depreciation and headline inflation are strongly linked (r = {lag_tab['Headline'].max():.2f}), "
           f"strongest when the exchange rate leads by {lag_tab['Headline'].idxmax()} months. Core inflation responds "
           f"slowest ({lag_tab['Core'].idxmax()} months)."),
    "Q6": (f"Seasonality is mild: average monthly headline inflation ranges from {season.min():.2f}% in "
           f"{MONTHS[season.idxmin() - 1]} to {season.max():.2f}% in {MONTHS[season.idxmax() - 1]} (2015 to 2024)."),
}

# Save the results table so the deck, the dashboard and the notebook use the same sentences
pd.DataFrame({"Question": [f"{k} {v}" for k, v in QUESTIONS.items()], "Finding": list(FINDINGS.values())}) \
    .to_csv(os.path.join(HERE, "results_summary.csv"), index=False)

# ----------------------------------------------------------------------------
# 2. HELPERS
# ----------------------------------------------------------------------------
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"


def style(fig, y_title, x_title="", height=340):
    """Give every chart the same look."""
    fig.update_layout(
        height=height, margin=dict(l=60, r=20, t=58, b=45), paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Inter, Arial, sans-serif", size=12, color=INK), hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.09, x=0, title=None))
    fig.update_xaxes(title=x_title, showgrid=False, linecolor="#c2c2c2", tickfont=dict(color=MUTED))
    fig.update_yaxes(title=y_title, gridcolor=GRID, zerolinecolor="#8a8a8a", tickfont=dict(color=MUTED),
                     title_font=dict(color=MUTED))
    return fig


def add_shocks(fig, start, end, codes="ABCDEF"):
    """Dashed line and a letter for each policy shock inside the date range."""
    for _, s in SHOCKS.iterrows():
        if s["code"] in codes and start <= s["date"] <= end:
            fig.add_vline(x=s["date"], line_dash="dot", line_color="#9a9a9a", line_width=1)
            fig.add_annotation(x=s["date"], y=1.0, yref="paper", yanchor="bottom", text=f"<b>{s['code']}</b>",
                               showarrow=False, font=dict(size=11, color=MUTED))
    return fig


def empty(message="No data for this selection. Widen the filters."):
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color=MUTED))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return style(fig, "")


def kpi(value, label):
    return html.Div([html.Div(value, className="kpi-value"), html.Div(label, className="kpi-label")], className="kpi")


def card(q, graph_id, controls=None, note=None):
    """One card per research question: the question, the finding, then the chart."""
    return html.Div([
        html.Div(q, className="q-tag"),
        html.H3(QUESTIONS[q]),
        html.Div(FINDINGS[q], className="finding"),
        html.Div(controls, className="card-controls") if controls is not None else None,
        dcc.Graph(id=graph_id, config={"displaylogo": False}),
        html.Div(note, className="note") if note is not None else None,
    ], className="card")


def window(years):
    """Rows of df inside the selected year range."""
    return df[(df.index.year >= years[0]) & (df.index.year <= years[1])]


# ----------------------------------------------------------------------------
# 3. LAYOUT
# ----------------------------------------------------------------------------
app = Dash(__name__, title="Nigeria Inflation Monitor - Group 17")
server = app.server          # gunicorn app:server needs this line

shock_key = " | ".join(f"{s.code} {s.short} ({s.date:%b %Y})" for s in SHOCKS.itertuples())

app.layout = html.Div([
    html.Div([
        html.H1("Nigeria Inflation Monitor"),
        html.P("Group 17: Forecasting Inflation in Nigeria. Monthly NBS consumer prices and CBN exchange rates, "
               f"{df.index[0]:%B %Y} to {LAST:%B %Y}."),
    ], className="header"),

    html.Div([
        kpi(f"{head.iloc[-1]:.1f}%", f"Headline inflation, {LAST:%b %Y}"),
        kpi(f"{head.max():.1f}%", f"Peak headline inflation, {head.idxmax():%b %Y}"),
        kpi(f"{(gap > 0).mean():.0%}", "of months food inflation was above headline"),
        kpi(f"{fx.iloc[-1] / fx.iloc[0]:.1f}x", f"naira per dollar, {LAST:%Y} compared with {df.index[0]:%Y}"),
    ], className="kpi-row"),

    html.Div([
        html.Div([html.Label("Years"),
                  dcc.RangeSlider(YEAR_MIN, YEAR_MAX, 1, value=[YEAR_MIN, YEAR_MAX], id="years",
                                  marks={y: str(y) for y in range(YEAR_MIN, YEAR_MAX + 1)})], className="filter wide"),
        html.Div([html.Label("Inflation series"),
                  dcc.Checklist(SERIES, SERIES, id="series", inline=True)], className="filter"),
        html.Div([html.Label("Policy shocks"),
                  dcc.Checklist(["Show on charts"], ["Show on charts"], id="show-shocks", inline=True)], className="filter"),
    ], className="filters"),
    html.Div("Policy shocks: " + shock_key, className="shock-key"),

    html.Div([
        card("Q1", "trend",
             controls=dcc.RadioItems(["Year-on-year", "Month-on-month"], "Year-on-year", id="measure", inline=True),
             note="The January 2025 rebasing (F) lowers the measured rate; part of that fall is statistical."),
        card("Q2", "gap", note="Bars above zero: food prices rising faster than the overall basket."),
        card("Q3", "fx",
             controls=dcc.RadioItems(["Rate (log scale)", "Rate", "Monthly change (%)"], "Rate (log scale)",
                                     id="fx-view", inline=True)),
        card("Q4", "event",
             controls=dcc.Dropdown([{"label": f"{s.code}. {s.short} ({s.date:%b %Y})", "value": s.code}
                                    for s in FX_SHOCKS.itertuples()], "D", id="shock", clearable=False),
             note="Change in year-on-year inflation compared with the month before the shock. "
                  "Lines stop at December 2024 because the rebasing breaks the comparison."),
        card("Q5", "lag", note="A high correlation shows the two move together. It does not prove that the "
                               "exchange rate alone causes inflation."),
        card("Q6", "season", note="Uses years up to 2024 only; the rebasing makes later Januaries not comparable."),
    ], className="grid"),

    html.Div(["Sources: National Bureau of Statistics (CPI) and Central Bank of Nigeria (exchange rates). "
              "SEN 381 Data Science Projects, Veritas University, Abuja."], className="footer"),
], className="page")


# ----------------------------------------------------------------------------
# 4. CALLBACKS
#    Each function redraws one chart when a filter changes.
# ----------------------------------------------------------------------------
@app.callback(Output("trend", "figure"),
              Input("years", "value"), Input("series", "value"), Input("measure", "value"), Input("show-shocks", "value"))
def update_trend(years, series, measure, show):
    cols = YOY if measure == "Year-on-year" else MOM
    sel = window(years)[[cols[s] for s in SERIES if s in (series or [])]].dropna(how="all")
    if sel.empty or sel.shape[1] == 0:
        return empty()
    fig = go.Figure()
    for name in SERIES:
        if name in (series or []):
            fig.add_scatter(x=sel.index, y=sel[cols[name]], name=name, mode="lines",
                            line=dict(color=COLOUR[name], width=2.6 if name == "Headline" else 2),
                            hovertemplate="%{y:.1f}%")
    if show:
        add_shocks(fig, sel.index[0], sel.index[-1])
    return style(fig, f"{measure} change in CPI (%)")


@app.callback(Output("gap", "figure"), Input("years", "value"), Input("show-shocks", "value"))
def update_gap(years, show):
    sel = window(years)["gap"].dropna()
    if sel.empty:
        return empty("Year-on-year rates start in 2016. Widen the year range.")
    fig = go.Figure()
    fig.add_bar(x=sel.index, y=sel.clip(lower=0), name="Food above headline", marker_color=COLOUR["Food"],
                hovertemplate="%{y:.1f} pts")
    fig.add_bar(x=sel.index, y=sel.clip(upper=0), name="Food below headline", marker_color=COLOUR["Headline"],
                hovertemplate="%{y:.1f} pts")
    fig.update_layout(barmode="relative", bargap=0.15)
    if show:
        add_shocks(fig, sel.index[0], sel.index[-1])
    return style(fig, "Food minus headline (percentage points)")


@app.callback(Output("fx", "figure"), Input("years", "value"), Input("fx-view", "value"), Input("show-shocks", "value"))
def update_fx(years, view, show):
    sel = window(years)
    if sel.empty:
        return empty()
    fig = go.Figure()
    if view == "Monthly change (%)":
        m = sel["fx_mom_pct"].dropna()
        fig.add_bar(x=m.index, y=m, marker_color=np.where(m >= 0, COLOUR["Food"], COLOUR["Headline"]),
                    name="Monthly change", hovertemplate="%{y:.1f}%")
        fig.update_layout(showlegend=False)
        y_title = "Monthly change in naira per dollar (%)"
    else:
        fig.add_scatter(x=sel.index, y=sel["fx"], mode="lines", name="Naira per US dollar",
                        line=dict(color=COLOUR["FX"], width=2.4), hovertemplate="₦%{y:,.0f}")
        fig.update_layout(showlegend=False)
        y_title = "Naira per US dollar"
        if view == "Rate (log scale)":
            fig.update_yaxes(type="log", tickvals=[150, 200, 300, 400, 600, 800, 1200, 1600])
            y_title += " (log scale)"
    if show:
        add_shocks(fig, sel.index[0], sel.index[-1], codes="ACDE")
    return style(fig, y_title)


@app.callback(Output("event", "figure"), Input("shock", "value"))
def update_event(code):
    s = SHOCKS[SHOCKS["code"] == code].iloc[0]
    d, base = s["date"], s["date"] - pd.DateOffset(months=1)
    win = df.loc[d - pd.DateOffset(months=6): d + pd.DateOffset(months=12)]
    win = win[win.index < REBASE]
    k = (win.index.year - d.year) * 12 + (win.index.month - d.month)
    fig = go.Figure()
    for name in ["Headline", "Food"]:
        fig.add_scatter(x=k, y=win[YOY[name]] - df.loc[base, YOY[name]], name=name, mode="lines+markers",
                        line=dict(color=COLOUR[name], width=2.2), marker=dict(size=5),
                        hovertemplate="%{y:+.1f} pts")
    fig.add_vline(x=0, line_dash="dot", line_color="#9a9a9a")
    fig.add_annotation(x=0, y=1.0, yref="paper", yanchor="bottom", showarrow=False,
                       text=f"<b>{s['short']}, {d:%b %Y}</b>", font=dict(size=11, color=MUTED))
    fig = style(fig, "Change in inflation since month before (points)", "Months from the shock")
    fig.update_xaxes(tickvals=[-6, -3, 0, 3, 6, 9, 12], range=[-6.5, 12.5])
    return fig


@app.callback(Output("lag", "figure"), Input("series", "value"))
def update_lag(series):
    if not series:
        return empty("Tick at least one inflation series.")
    fig = go.Figure()
    for name in SERIES:
        if name in series:
            fig.add_scatter(x=LAGS, y=lag_tab[name], name=name, mode="lines+markers",
                            line=dict(color=COLOUR[name], width=2.2), marker=dict(size=6),
                            hovertemplate="r = %{y:.2f}")
    fig = style(fig, "Correlation with yearly naira depreciation", "Months by which the exchange rate leads inflation")
    fig.update_yaxes(range=[0, 1]); fig.update_xaxes(dtick=1)
    return fig


@app.callback(Output("season", "figure"), Input("years", "value"), Input("series", "value"))
def update_season(years, series):
    sel = window(years)
    sel = sel[sel.index < REBASE]
    if sel.empty or not series:
        return empty("Pick years up to 2024 and at least one series.")
    by_month = sel.groupby(sel.index.month)[[MOM[s] for s in SERIES if s in series]].mean().reindex(range(1, 13))
    fig = go.Figure()
    for name in SERIES:
        if name in series:
            fig.add_bar(x=MONTHS, y=by_month[MOM[name]], name=name, marker_color=COLOUR[name],
                        hovertemplate="%{y:.2f}%")
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    return style(fig, "Average month-on-month inflation (%)")


if __name__ == "__main__":
    app.run(debug=True)
