"""Plotly chart builders with one consistent look. Every chart carries its source in a footnote."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from bankinsight.utils.configuration import all_indicators, sources, units

PALETTE = ["#1f5f8b", "#d17a22", "#3a8d5c", "#8e4585", "#c23b3b", "#5b6770", "#b39b2f", "#2a9d8f"]
FORECAST_COLOR = "#d17a22"
TEMPLATE = "plotly_white"


def _source_note(indicator_ids: list[str]) -> str:
    cat, src = all_indicators(), sources()
    names = []
    for i in indicator_ids:
        sid = cat.get(i, {}).get("source")
        n = "BankInsight 360 calculation" if sid == "derived" else src.get(sid, {}).get("publisher", sid)
        if n and n not in names:
            names.append(n)
    return "Source: " + "; ".join(names)


def _layout(fig: go.Figure, title: str, ytitle: str, note: str, height: int = 420) -> go.Figure:
    fig.update_layout(template=TEMPLATE, title={"text": title, "x": 0, "font": {"size": 16}}, height=height,
                      margin={"l": 60, "r": 20, "t": 60, "b": 80}, yaxis_title=ytitle, hovermode="x unified",
                      legend={"orientation": "h", "y": -0.18, "x": 0}, colorway=PALETTE)
    fig.add_annotation(text=note, xref="paper", yref="paper", x=0, y=-0.32, showarrow=False, align="left",
                       font={"size": 10, "color": "#5b6770"})
    return fig


def unit_label(indicator_id: str) -> str:
    u = all_indicators()[indicator_id]["unit"]
    return units().get(u, {}).get("label", u)


def line_chart(obs: pd.DataFrame, indicator_ids: list[str], title: str, scale: float = 1.0,
               ytitle: str | None = None, start: pd.Timestamp | None = None) -> go.Figure:
    """Lines for indicators that share one unit (caller guarantees; checked here)."""
    cat = all_indicators()
    us = {cat[i]["unit"] for i in indicator_ids}
    if len(us) > 1:
        raise ValueError(f"Cannot plot different units on one axis: {us}")
    fig = go.Figure()
    for i in indicator_ids:
        d = obs[(obs["indicator_id"] == i) & (obs["quality_flag"] == "ok")].sort_values("period_end")
        if start is not None:
            d = d[d["period_end"] >= start]
        if d.empty:
            continue
        shape = "hv" if cat[i]["frequency"] == "E" else "linear"
        fig.add_trace(go.Scatter(x=d["period_end"], y=d["value"] / scale, name=cat[i]["name"], mode="lines",
                                 line={"shape": shape, "width": 2},
                                 hovertemplate="%{y:,.2f}<extra>" + cat[i]["name"][:40] + "</extra>"))
    return _layout(fig, title, ytitle or unit_label(indicator_ids[0]), _source_note(indicator_ids))


def bar_chart(df: pd.DataFrame, x: str, y: str, title: str, ytitle: str, note: str, color: str | None = None,
              text_fmt: str = ",.1f") -> go.Figure:
    fig = go.Figure(go.Bar(x=df[x], y=df[y], marker_color=color or PALETTE[0], texttemplate="%{y:" + text_fmt + "}",
                           textposition="outside"))
    return _layout(fig, title, ytitle, note)


def forecast_chart(history: pd.Series, fc: pd.DataFrame, title: str, ytitle: str, note: str,
                   scale: float = 1.0, level: float = 0.8) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=history.index, y=history / scale, name="Observed", line={"color": PALETTE[0], "width": 2}))
    fig.add_trace(go.Scatter(x=list(fc["period_end"]) + list(fc["period_end"][::-1]),
                             y=list(fc["upper"] / scale) + list(fc["lower"][::-1] / scale), fill="toself",
                             fillcolor="rgba(209,122,34,0.18)", line={"width": 0}, name=f"{int(level * 100)}% interval (estimate)",
                             hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=fc["period_end"], y=fc["forecast"] / scale, name="Forecast (estimate)",
                             line={"color": FORECAST_COLOR, "dash": "dash", "width": 2}))
    return _layout(fig, title, ytitle, note)


def heatmap(corr: pd.DataFrame, title: str, note: str) -> go.Figure:
    names = all_indicators()
    labels = [names.get(c, {}).get("name", c)[:32] for c in corr.columns]
    fig = go.Figure(go.Heatmap(z=corr.to_numpy(), x=labels, y=labels, zmin=-1, zmax=1, colorscale="RdBu",
                               text=corr.round(2).to_numpy(), texttemplate="%{text}", hoverongaps=False))
    return _layout(fig, title, "", note, height=560)
