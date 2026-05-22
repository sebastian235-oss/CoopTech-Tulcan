"""Gráficos e insights para el dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from ui_theme import C, CHART_LAYOUT, NIVEL_ORDER, PLOT_COLORS, insight_box


def normalize_cliente_id(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "cliente_id" in out.columns:
        out["cliente_id"] = out["cliente_id"].astype(str).str.strip()
    return out


def attach_raw_columns(
    scored: pd.DataFrame,
    raw: pd.DataFrame | None,
    columns: list[str],
) -> pd.DataFrame:
    """Une columnas de raw sin duplicar las que ya trae scored (evita _x/_y)."""
    frame = normalize_cliente_id(scored)
    missing = [c for c in columns if c not in frame.columns]
    if not missing:
        return frame
    if raw is None or "cliente_id" not in raw.columns:
        return frame
    raw_n = normalize_cliente_id(raw)
    avail = [c for c in missing if c in raw_n.columns]
    if not avail:
        return frame
    return frame.merge(
        raw_n[["cliente_id"] + avail].drop_duplicates("cliente_id"),
        on="cliente_id",
        how="left",
    )


def _apply_layout(fig, title: str, height: int = 340) -> go.Figure:
    fig.update_layout(**CHART_LAYOUT, title=title, height=height)
    fig.update_xaxes(gridcolor="#e5efe6", linecolor="#d1e7d4")
    fig.update_yaxes(gridcolor="#e5efe6", linecolor="#d1e7d4")
    return fig


def build_insights(scored: pd.DataFrame, raw: pd.DataFrame | None = None) -> list[str]:
    n = len(scored)
    if n == 0:
        return ["No hay datos para analizar."]

    insights = []
    pct_alto = (scored["nivel_riesgo"].isin(["Muy alto", "Alto"]).sum() / n) * 100
    pct_muy_alto = (scored["nivel_riesgo"] == "Muy alto").sum() / n * 100
    prob_mean = scored["prob_mora_futura"].mean()
    urgentes = (scored["accion"] == "Contacto preventivo urgente").sum()

    insights.append(
        f"<strong>{pct_alto:.1f}%</strong> de la cartera está en riesgo Alto o Muy alto "
        f"({scored['nivel_riesgo'].isin(['Muy alto', 'Alto']).sum():,} socios)."
    )
    insights.append(
        f"Probabilidad promedio de mora futura: <strong>{prob_mean:.1%}</strong>. "
        f"Se recomienda contacto urgente para <strong>{urgentes:,}</strong> socios."
    )

    if pct_muy_alto > 5:
        insights.append(
            f"La cola crítica (Muy alto) representa <strong>{pct_muy_alto:.1f}%</strong> — "
            "priorizar campaña preventiva esta semana."
        )
    else:
        insights.append(
            f"Solo <strong>{pct_muy_alto:.1f}%</strong> en Muy alto; enfoque en seguimiento "
            "para nivel Alto y monitoreo del resto."
        )

    if "cliente_id" in scored.columns:
        merged = attach_raw_columns(scored, raw, ["ingresos_socio"])
        if "ingresos_socio" not in merged.columns:
            merged = None
        else:
            merged = merged.dropna(subset=["ingresos_socio"])
        if merged is not None and len(merged) > 10:
            q75 = merged["prob_mora_futura"].quantile(0.75)
            top = merged[merged["prob_mora_futura"] >= q75]
            low_inc = top[top["ingresos_socio"] < top["ingresos_socio"].median()]
            if len(low_inc) > 0:
                insights.append(
                    f"En el cuartil de mayor riesgo, <strong>{len(low_inc):,}</strong> socios "
                    "tienen ingresos bajo la mediana del grupo — posible tensión de liquidez."
                )

    medios = (scored["nivel_riesgo"] == "Medio").sum()
    if medios > n * 0.15:
        insights.append(
            f"<strong>{medios:,}</strong> socios en riesgo Medio — candidatos a alertas tempranas "
            "antes de escalar a Alto."
        )

    return insights


def render_insights_panel(scored: pd.DataFrame, raw: pd.DataFrame | None = None) -> None:
    st.markdown("### Insights automáticos")
    for text in build_insights(scored, raw):
        insight_box(text)


def chart_nivel_pie(scored: pd.DataFrame) -> None:
    counts = scored["nivel_riesgo"].value_counts().reindex(NIVEL_ORDER, fill_value=0).reset_index()
    counts.columns = ["nivel", "cantidad"]
    fig = px.pie(
        counts,
        values="cantidad",
        names="nivel",
        color="nivel",
        color_discrete_map=PLOT_COLORS,
        hole=0.45,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(_apply_layout(fig, "Composición de la cartera por riesgo"), use_container_width=True)


def chart_accion_bar(scored: pd.DataFrame) -> None:
    acc = scored["accion"].value_counts().reset_index()
    acc.columns = ["accion", "cantidad"]
    colors = [C["green"], C["green_mid"], C["yellow_accent"], C["yellow_mid"]]
    fig = px.bar(
        acc,
        x="cantidad",
        y="accion",
        orientation="h",
        color="accion",
        color_discrete_sequence=colors[: len(acc)],
    )
    st.plotly_chart(_apply_layout(fig, "Socios por acción recomendada"), use_container_width=True)


def chart_prob_histogram(scored: pd.DataFrame) -> None:
    fig = px.histogram(
        scored,
        x="prob_mora_futura",
        nbins=35,
        color_discrete_sequence=[C["green"]],
    )
    fig.add_vline(x=0.5, line_dash="dash", line_color=C["yellow_accent"], annotation_text="Alerta 50%")
    fig.add_vline(x=0.39, line_dash="dot", line_color=C["green_mid"], annotation_text="F1 ~39%")
    st.plotly_chart(_apply_layout(fig, "Distribución de probabilidad"), use_container_width=True)


def chart_box_by_nivel(scored: pd.DataFrame) -> None:
    fig = px.box(
        scored,
        x="nivel_riesgo",
        y="prob_mora_futura",
        category_orders={"nivel_riesgo": NIVEL_ORDER},
        color="nivel_riesgo",
        color_discrete_map=PLOT_COLORS,
    )
    st.plotly_chart(_apply_layout(fig, "Probabilidad por nivel (dispersión)"), use_container_width=True)


def chart_top15_bar(scored: pd.DataFrame) -> None:
    top = scored.nlargest(15, "prob_mora_futura").copy()
    top["cliente_id"] = top["cliente_id"].astype(str)
    fig = px.bar(
        top,
        x="prob_mora_futura",
        y="cliente_id",
        orientation="h",
        color="nivel_riesgo",
        color_discrete_map=PLOT_COLORS,
    )
    fig.update_layout(yaxis=dict(categoryorder="total ascending"))
    st.plotly_chart(_apply_layout(fig, "Top 15 — mayor probabilidad", height=420), use_container_width=True)


def chart_scatter_ingresos(scored: pd.DataFrame, raw: pd.DataFrame | None) -> None:
    m = attach_raw_columns(scored, raw, ["ingresos_socio", "egresos_socio"])
    if "ingresos_socio" not in m.columns:
        st.info("No hay datos de ingresos en el dataset cargado.")
        return
    m = m.dropna(subset=["ingresos_socio", "prob_mora_futura"])
    if m.empty:
        st.info("Sin coincidencias cliente_id para cruce con ingresos.")
        return
    fig = px.scatter(
        m,
        x="ingresos_socio",
        y="prob_mora_futura",
        color="nivel_riesgo",
        color_discrete_map=PLOT_COLORS,
        opacity=0.65,
        size_max=12,
    )
    st.plotly_chart(
        _apply_layout(fig, "Ingresos vs probabilidad de mora"),
        use_container_width=True,
    )


def chart_cumulative_risk(scored: pd.DataFrame) -> None:
    s = scored.sort_values("prob_mora_futura", ascending=False).reset_index(drop=True)
    s["acumulado"] = (s.index + 1) / len(s) * 100
    s["prob_pct"] = s["prob_mora_futura"] * 100
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=s.index + 1,
            y=s["prob_pct"],
            mode="lines",
            fill="tozeroy",
            line=dict(color=C["green"], width=2),
            fillcolor="rgba(22, 101, 52, 0.15)",
            name="Probabilidad",
        )
    )
    fig.add_hline(y=50, line_dash="dash", line_color=C["yellow_accent"])
    st.plotly_chart(_apply_layout(fig, "Curva de riesgo (socios ordenados por score)"), use_container_width=True)


def chart_heatmap_bins(scored: pd.DataFrame) -> None:
    df = scored.copy()
    df["bin_prob"] = pd.cut(
        df["prob_mora_futura"],
        bins=[0, 0.2, 0.39, 0.5, 1.0],
        labels=["0-20%", "20-39%", "39-50%", "50-100%"],
    )
    cross = pd.crosstab(df["bin_prob"], df["nivel_riesgo"]).reindex(columns=NIVEL_ORDER, fill_value=0)
    fig = px.imshow(
        cross,
        text_auto=True,
        color_continuous_scale=[[0, C["green_light"]], [0.5, C["yellow_soft"]], [1, C["yellow_accent"]]],
        aspect="auto",
    )
    fig.update_layout(coloraxis_showscale=False)
    st.plotly_chart(_apply_layout(fig, "Mapa: tramos de probabilidad × nivel"), use_container_width=True)


def chart_creditos_bar(scored: pd.DataFrame, raw: pd.DataFrame | None) -> None:
    m = attach_raw_columns(scored, raw, ["n_creditos_unicos"])
    if "n_creditos_unicos" not in m.columns:
        return
    m = m.dropna(subset=["n_creditos_unicos"])
    if m.empty:
        st.info("Sin datos de créditos para graficar.")
        return
    m["n_creditos_unicos"] = m["n_creditos_unicos"].clip(upper=5)
    agg = m.groupby(["n_creditos_unicos", "nivel_riesgo"], observed=True).size().reset_index(name="n")
    fig = px.bar(
        agg,
        x="n_creditos_unicos",
        y="n",
        color="nivel_riesgo",
        barmode="stack",
        color_discrete_map=PLOT_COLORS,
        category_orders={"nivel_riesgo": NIVEL_ORDER},
    )
    st.plotly_chart(_apply_layout(fig, "Riesgo según número de créditos"), use_container_width=True)


def page_insights_full(scored: pd.DataFrame, raw: pd.DataFrame | None) -> None:
    st.markdown("## Insights avanzados")
    st.markdown(
        '<p class="section-lead">Análisis profundo para decisiones de cobranza preventiva.</p>',
        unsafe_allow_html=True,
    )
    render_insights_panel(scored, raw)
    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        chart_heatmap_bins(scored)
    with c2:
        chart_cumulative_risk(scored)
    c3, c4 = st.columns(2)
    with c3:
        chart_scatter_ingresos(scored, raw)
    with c4:
        chart_creditos_bar(scored, raw)
    chart_top15_bar(scored)
