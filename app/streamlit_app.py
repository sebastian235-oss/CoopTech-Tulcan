"""
Dashboard de prevención de mora — prototipo.
Ejecutar: streamlit run app/streamlit_app.py
"""
from __future__ import annotations

import io
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from predict import MoraPredictor  # noqa: E402
from charts import (  # noqa: E402
    chart_accion_bar,
    chart_box_by_nivel,
    chart_nivel_pie,
    chart_prob_histogram,
    normalize_cliente_id,
    page_insights_full,
    render_insights_panel,
)
from ui_theme import (  # noqa: E402
    C,
    NIVEL_ORDER,
    NIVEL_STYLE,
    PLOT_COLORS,
    inject_styles,
    kpi_card,
    render_main_header,
    render_risk_badge,
    sidebar_nav,
)

DATA_DIR = ROOT / "data"
EJEMPLOS_DIR = DATA_DIR / "ejemplos"
MUESTRAS_DIR = ROOT / "muestras_para_carga"
DEFAULT_CSV = DATA_DIR / "demo_socios.csv"
EJEMPLO_CSV = EJEMPLOS_DIR / "socios_ejemplo.csv"
EJEMPLO_RESULTADOS = EJEMPLOS_DIR / "resultados_ejemplo.csv"
PLANTILLA_MANUAL = EJEMPLOS_DIR / "plantilla_socio_manual.csv"
FALLBACK_CSV = ROOT.parent / "dataset_test_temporal.csv"

@st.cache_resource(show_spinner="Cargando modelo…")
def get_predictor() -> MoraPredictor:
    pkl = ROOT / "modelo_mora_futura.pkl"
    if not pkl.exists():
        raise FileNotFoundError(f"No se encontró {pkl.name} en la raíz del proyecto.")
    return MoraPredictor()


@st.cache_data(show_spinner=False)
def load_csv_path(path: str) -> pd.DataFrame:
    return pd.read_csv(path)


@st.cache_data(show_spinner=False)
def load_csv_bytes(content: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(content))


def load_plantilla_manual() -> pd.DataFrame:
    muestra = MUESTRAS_DIR / "socios_para_scoring.csv"
    for path in (muestra, PLANTILLA_MANUAL, EJEMPLO_CSV, DEFAULT_CSV):
        if path.exists():
            return pd.read_csv(path).iloc[0:1].copy()
    raise FileNotFoundError("No hay plantilla. Ejecuta: python scripts/generate_ejemplos.py")


def load_default_dataset() -> pd.DataFrame | None:
    for path in (DEFAULT_CSV, EJEMPLO_CSV, FALLBACK_CSV):
        if path.exists():
            return pd.read_csv(path)
    return None


def run_scoring(df: pd.DataFrame) -> pd.DataFrame:
    return get_predictor().score(df)


def append_manual_to_session(raw_row: pd.DataFrame, scored_row: pd.DataFrame) -> None:
    if "manual_clients" not in st.session_state:
        st.session_state["manual_clients"] = []
    st.session_state["manual_clients"].append(
        {"raw": raw_row, "scored": scored_row.iloc[0].to_dict()}
    )


def merge_scored_with_manual(scored: pd.DataFrame) -> pd.DataFrame:
    manuals = st.session_state.get("manual_clients", [])
    if not manuals:
        return scored
    extra = pd.DataFrame([m["scored"] for m in manuals])
    combined = pd.concat([scored, extra], ignore_index=True)
    combined["rank_riesgo"] = combined["prob_mora_futura"].rank(ascending=False, method="min").astype(int)
    return combined.sort_values("prob_mora_futura", ascending=False)


def kpi_row(scored: pd.DataFrame) -> None:
    cols = st.columns(5)
    metrics = [
        ("Socios evaluados", f"{len(scored):,}", C["green"]),
        ("Muy alto", str(int((scored["nivel_riesgo"] == "Muy alto").sum())), NIVEL_STYLE["Muy alto"]["accent"]),
        ("Alto", str(int((scored["nivel_riesgo"] == "Alto").sum())), NIVEL_STYLE["Alto"]["accent"]),
        ("Prob. promedio", f"{scored['prob_mora_futura'].mean():.1%}", C["yellow_accent"]),
        ("Urgentes", str(int((scored["accion"] == "Contacto preventivo urgente").sum())), C["green_dark"]),
    ]
    for col, (label, val, accent) in zip(cols, metrics):
        with col:
            kpi_card(label, val, accent)


def style_dataframe_risk(df: pd.DataFrame) -> None:
    def color_nivel(val: str) -> str:
        s = NIVEL_STYLE.get(val, NIVEL_STYLE["Bajo"])
        return f"color: {s['color']}; background-color: {s['bg']}; font-weight: 600;"

    if "nivel_riesgo" not in df.columns:
        st.dataframe(df, use_container_width=True, hide_index=True)
        return
    styled = df.style.map(color_nivel, subset=["nivel_riesgo"])
    st.dataframe(styled, use_container_width=True, hide_index=True)


def page_header(title: str, subtitle: str) -> None:
    st.markdown(f"## {title}")
    st.markdown(f'<p class="section-lead">{subtitle}</p>', unsafe_allow_html=True)


def page_resumen(scored: pd.DataFrame, raw: pd.DataFrame | None = None) -> None:
    page_header("Resumen ejecutivo", "Vista general de la cartera y concentración de riesgo.")
    kpi_row(scored)

    render_insights_panel(scored, raw)

    st.markdown("### Análisis visual")
    r1c1, r1c2 = st.columns(2)
    with r1c1:
        chart_nivel_pie(scored)
    with r1c2:
        chart_prob_histogram(scored)

    r2c1, r2c2 = st.columns(2)
    with r2c1:
        chart_box_by_nivel(scored)
    with r2c2:
        chart_accion_bar(scored)

    counts = scored["nivel_riesgo"].value_counts().reindex(NIVEL_ORDER, fill_value=0)
    fig_bar = px.bar(
        x=counts.index.astype(str),
        y=counts.values,
        color=counts.index.astype(str),
        color_discrete_map=PLOT_COLORS,
        labels={"x": "Nivel", "y": "Socios"},
    )
    fig_bar.update_layout(
        plot_bgcolor=C["white"],
        paper_bgcolor=C["green_pale"],
        showlegend=False,
        title="Conteo por nivel de riesgo",
        font_family="IBM Plex Sans",
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("### Mayor riesgo")
    cols_show = ["cliente_id", "prob_mora_futura", "nivel_riesgo", "accion", "rank_riesgo"]
    extra = [c for c in ("ingresos_socio", "n_creditos_unicos") if c in scored.columns]
    style_dataframe_risk(scored[cols_show + extra].head(15))


def page_lista(scored: pd.DataFrame) -> None:
    page_header("Lista de riesgo", "Filtra y exporta socios según nivel y probabilidad.")
    filtro = st.multiselect("Nivel de riesgo", options=NIVEL_ORDER, default=NIVEL_ORDER)
    prob_min = st.slider("Probabilidad mínima", 0.0, 1.0, 0.0, 0.01)
    q = st.text_input("Buscar por cliente_id", "")

    view = scored[scored["nivel_riesgo"].isin(filtro)]
    view = view[view["prob_mora_futura"] >= prob_min]
    if q.strip():
        view = view[view["cliente_id"].astype(str).str.contains(q.strip(), case=False, na=False)]

    st.caption(f"{len(view):,} socios")
    display_cols = [
        c
        for c in [
            "rank_riesgo", "cliente_id", "prob_mora_futura", "nivel_riesgo", "accion",
            "pred_mora_futura", "fecha_corte", "ingresos_socio", "n_creditos_unicos",
        ]
        if c in view.columns
    ]
    style_dataframe_risk(view[display_cols])

    buf = io.StringIO()
    view.to_csv(buf, index=False)
    st.download_button("Exportar CSV", buf.getvalue(), "lista_riesgo_mora.csv", "text/csv")


def page_manual() -> None:
    page_header(
        "Evaluación manual",
        "Ingresa los datos de un socio. El resto del perfil se completa desde la plantilla del modelo.",
    )

    try:
        plantilla = load_plantilla_manual()
    except FileNotFoundError as e:
        st.error(str(e))
        return

    t = plantilla.iloc[0]

    with st.form("form_manual", border=True):
        st.markdown("##### Identificación")
        c1, c2, c3 = st.columns(3)
        cliente_id = c1.text_input("ID cliente", value="SOCIO-NUEVO-001")
        fecha_corte = c2.text_input("Fecha corte (YYYY-MM-DD)", value=str(t.get("fecha_corte", "2026-04-01")))
        fecha_objetivo = c3.text_input("Fecha objetivo", value=str(t.get("fecha_objetivo", "2026-05-01")))

        st.markdown("##### Perfil financiero")
        f1, f2, f3, f4 = st.columns(4)
        ingresos = f1.number_input("Ingresos mensuales", min_value=0.0, value=float(t.get("ingresos_socio", 800) or 800), step=50.0)
        egresos = f2.number_input("Egresos mensuales", min_value=0.0, value=float(t.get("egresos_socio", 600) or 600), step=50.0)
        capacidad = f3.number_input("Capacidad de pago", min_value=0.0, value=float(t.get("capacidad_pago", 200) or 200), step=25.0)
        ratio_eg = f4.number_input("Ratio egresos/ingresos", min_value=0.0, max_value=3.0, value=float(t.get("ratio_egresos_ingresos", 0.75) or 0.75), step=0.05)

        st.markdown("##### Comportamiento crediticio")
        g1, g2, g3, g4 = st.columns(4)
        n_creditos = int(g1.number_input("Créditos únicos", min_value=1, max_value=20, value=int(t.get("n_creditos_unicos", 1) or 1)))
        n_ops = int(g2.number_input("Operaciones crédito", min_value=1, max_value=50, value=int(t.get("n_operaciones_credito", 2) or 2)))
        dias_ult_max = int(g3.number_input("Días desde último pago (máx)", min_value=0, max_value=365, value=int(t.get("dias_desde_ultimo_pago_max", 30) or 30)))
        dias_ult_prom = int(g4.number_input("Días desde último pago (prom)", min_value=0, max_value=365, value=int(t.get("dias_desde_ultimo_pago_prom", 25) or 25)))

        g5, g6, g7 = st.columns(3)
        antig_max = int(g5.number_input("Antigüedad crédito máx (días)", min_value=0, value=int(t.get("antiguedad_credito_max", 400) or 400)))
        mora_actual = int(g6.number_input("Mora actual (0 = al día)", min_value=0, max_value=1, value=0))
        ratio_ahorro = g7.number_input(
            "Ratio ahorro/ingresos",
            min_value=0.0,
            value=float(t.get("ratio_ahorro_ingresos", 0.1) if "ratio_ahorro_ingresos" in t.index else 0.1),
            step=0.05,
        )

        st.markdown("##### Datos sociodemográficos")
        h1, h2, h3 = st.columns(3)
        estado_civil = h1.selectbox("Estado civil", ["Soltero", "Casado", "Unión libre", "Divorciado", "Viudo"], index=1)
        nivel_educa = h2.selectbox("Nivel educativo", ["Primaria", "Secundaria", "Técnico", "Universitario", "Postgrado"], index=2)
        tipo_vivien = h3.selectbox("Tipo vivienda", ["Propia", "Alquilada", "Familiar", "Otra"], index=0)

        h4, h5 = st.columns(2)
        tipo_op = h4.selectbox("Tipo operación dominante", ["Consumo", "Microcrédito", "Vivienda", "Comercial"], index=0)
        actividad = h5.selectbox("Actividad socio", ["Comercio", "Servicios", "Agricultura", "Empleado", "Otro"], index=0)

        submitted = st.form_submit_button("Calcular nivel de riesgo", type="primary", use_container_width=True)

    if not submitted:
        st.info("Completa el formulario y pulsa **Calcular nivel de riesgo**.")
        return

    row = plantilla.copy()
    overrides = {
        "cliente_id": str(cliente_id).strip(),
        "fecha_corte": fecha_corte,
        "fecha_objetivo": fecha_objetivo,
        "ingresos_socio": ingresos,
        "egresos_socio": egresos,
        "capacidad_pago": capacidad,
        "ratio_egresos_ingresos": ratio_eg,
        "n_creditos_unicos": n_creditos,
        "n_operaciones_credito": n_ops,
        "dias_desde_ultimo_pago_max": dias_ult_max,
        "dias_desde_ultimo_pago_prom": dias_ult_prom,
        "antiguedad_credito_max": antig_max,
        "mora_actual": mora_actual,
        "estado_civil": estado_civil,
        "nivel_educa": nivel_educa,
        "tipo_vivien": tipo_vivien,
        "tipo_operacion_dominante": tipo_op,
        "actividad_socio_dominante": actividad,
    }
    if "ratio_ahorro_ingresos" in row.columns:
        overrides["ratio_ahorro_ingresos"] = ratio_ahorro

    for k, v in overrides.items():
        if k in row.columns:
            row[k] = v

    with st.spinner("Evaluando…"):
        result = run_scoring(row)

    r = result.iloc[0]
    append_manual_to_session(row, result)

    st.markdown("---")
    col_a, col_b = st.columns([1, 2])
    with col_a:
        st.markdown("### Resultado")
        render_risk_badge(r["nivel_riesgo"])
        st.markdown(f"**Probabilidad:** {r['prob_mora_futura']:.1%}")
        st.markdown(f"**Acción:** {r['accion']}")
    with col_b:
        st.progress(min(float(r["prob_mora_futura"]), 1.0), text="Índice de riesgo")
        detalle = {k: r[k] for k in ["cliente_id", "prob_mora_futura", "nivel_riesgo", "accion", "pred_mora_futura"] if k in r.index}
        if "ingresos_socio" in r.index:
            detalle["ingresos_socio"] = r["ingresos_socio"]
        st.json(detalle)

    if st.session_state.get("manual_clients"):
        st.markdown("#### Evaluaciones manuales en esta sesión")
        hist = pd.DataFrame([m["scored"] for m in st.session_state["manual_clients"]])
        style_dataframe_risk(hist)


def page_ejemplos() -> None:
    page_header(
        "Cómo cargar datos",
        "Los archivos de prueba se generan fuera de la app; tú los subes manualmente.",
    )
    st.markdown(
        """
        1. En tu PC, genera las muestras:
        ```text
        python scripts/generate_muestras.py
        ```
        2. Se crean en la carpeta `muestras_para_carga/` (no se cargan solas).
        3. Ve a **Cargar datos** → sube `socios_para_scoring.csv`.
        4. Pulsa **Ejecutar scoring**.
        """
    )
    if MUESTRAS_DIR.exists():
        archivos = list(MUESTRAS_DIR.glob("*.csv"))
        if archivos:
            st.markdown("##### Archivos en `muestras_para_carga/`")
            for f in archivos:
                st.code(str(f.name), language="text")
        else:
            st.info("Ejecuta `python scripts/generate_muestras.py` para crear los CSV.")
    else:
        st.info("Aún no existe la carpeta `muestras_para_carga/`. Ejecuta el script de generación.")


def page_preventivos(scored: pd.DataFrame, raw: pd.DataFrame | None) -> None:
    page_header("Cobranza preventiva", "Socios a contactar antes de caer en mora.")
    umbral = get_predictor().umbral_alto
    base = normalize_cliente_id(scored)

    if raw is not None and "mora_actual" in raw.columns:
        mora = normalize_cliente_id(
            raw[["cliente_id", "mora_actual"]].drop_duplicates("cliente_id")
        )
        base = base.merge(mora, on="cliente_id", how="left")
        al_dia = base["mora_actual"].fillna(0) == 0
        preventivos = base[al_dia & (base["prob_mora_futura"] >= umbral)]
    else:
        preventivos = base[
            base["nivel_riesgo"].isin(["Muy alto", "Alto"])
            & (base["prob_mora_futura"] >= umbral)
        ]

    kpi_row(preventivos)

    if len(preventivos) > 0:
        pc1, pc2 = st.columns(2)
        with pc1:
            vc = preventivos["nivel_riesgo"].value_counts().reset_index()
            vc.columns = ["nivel_riesgo", "cantidad"]
            fig_p = px.pie(
                vc,
                values="cantidad",
                names="nivel_riesgo",
                color="nivel_riesgo",
                color_discrete_map=PLOT_COLORS,
                hole=0.4,
            )
            fig_p.update_layout(
                title="Preventivos por nivel",
                paper_bgcolor=C["green_pale"],
                plot_bgcolor=C["white"],
            )
            st.plotly_chart(fig_p, use_container_width=True)
        with pc2:
            chart_prob_histogram(preventivos)

    style_dataframe_risk(preventivos[["cliente_id", "prob_mora_futura", "nivel_riesgo", "accion", "rank_riesgo"]])

    buf = io.StringIO()
    preventivos.to_csv(buf, index=False)
    st.download_button("Exportar preventivos", buf.getvalue(), "lista_preventiva.csv", "text/csv")


def page_detalle(scored: pd.DataFrame) -> None:
    page_header("Detalle de socio", "Consulta individual.")
    ids = scored["cliente_id"].astype(str).tolist()
    sel = st.selectbox("Cliente", ids)
    row = scored[scored["cliente_id"].astype(str) == sel].iloc[0]

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        kpi_card("Probabilidad", f"{row['prob_mora_futura']:.1%}", NIVEL_STYLE.get(row["nivel_riesgo"], {})["accent"])
    with c2:
        render_risk_badge(row["nivel_riesgo"])
    with c3:
        st.markdown(f"**Acción recomendada**  \n{row['accion']}")
        st.caption(f"Ranking #{int(row['rank_riesgo'])}")


def page_carga() -> None:
    page_header("Cargar datos", "Sube el CSV de socios y ejecuta el scoring en el servidor.")
    uploaded = st.file_uploader(
        "CSV de socios (mismo formato que entrenamiento)",
        type=["csv"],
        help="Puedes usar socios_para_scoring.csv de muestras_para_carga/",
    )

    if uploaded is None:
        st.info("Selecciona un archivo CSV para continuar.")
        return

    raw = load_csv_bytes(uploaded.getvalue())
    st.success(f"{len(raw):,} filas × {len(raw.columns)} columnas")

    if st.button("Ejecutar scoring", type="primary"):
        with st.spinner("Procesando…"):
            scored = run_scoring(raw)
        st.session_state["raw_df"] = raw
        st.session_state["scored_df"] = merge_scored_with_manual(scored)
        st.session_state["scored_at"] = datetime.now().isoformat(timespec="seconds")
        st.session_state["manual_clients"] = []
        st.success(f"Listo — {len(scored):,} socios evaluados")
        st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="Prevención de Mora",
        page_icon="◆",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()

    try:
        get_predictor()
        model_ok = True
    except FileNotFoundError as e:
        model_ok = False
        st.error(str(e))

    with st.sidebar:
        st.markdown(
            f'<p style="font-size:1.15rem;font-weight:600;color:#fef9c3;margin:0;">'
            f'Prevención de Mora</p>'
            f'<p style="font-size:0.75rem;color:#86efac;margin:0.2rem 0 1rem 0;">'
            f'Riesgo crediticio</p>',
            unsafe_allow_html=True,
        )
        if st.session_state.get("scored_at"):
            st.caption(f"Último scoring: {st.session_state['scored_at']}")

    page = sidebar_nav()

    with st.sidebar:
        st.divider()
        st.caption("Herramientas")
        if model_ok and DEFAULT_CSV.exists():
            if st.button("Scoring rápido (demo local)", use_container_width=True, type="secondary", key="btn_scoring"):
                raw = pd.read_csv(DEFAULT_CSV)
                subset = raw.head(500) if len(raw) > 500 else raw
                with st.spinner("…"):
                    scored = run_scoring(subset)
                    st.session_state["raw_df"] = subset
                    st.session_state["scored_df"] = merge_scored_with_manual(scored)
                    st.session_state["scored_at"] = datetime.now().isoformat(timespec="seconds")
                    st.session_state["manual_clients"] = []
                st.rerun()

    render_main_header(
        "Panel de prevención de mora",
        "Perfilamiento transaccional · Indicadores de riesgo y cobranza preventiva",
    )

    if page == "Evaluación manual":
        if not model_ok:
            st.stop()
        page_manual()
        return

    if page == "Cómo cargar datos":
        page_ejemplos()
        return

    if page == "Cargar datos":
        if not model_ok:
            st.stop()
        page_carga()
        return

    if not model_ok:
        st.stop()

    scored = st.session_state.get("scored_df")
    raw = st.session_state.get("raw_df")

    if scored is None:
        st.warning(
            "Aún no hay datos evaluados. Ve a **Cargar datos**, sube un CSV "
            "(por ejemplo `socios_para_scoring.csv` de `muestras_para_carga/`) "
            "y ejecuta el scoring."
        )
        st.stop()

    if raw is not None and len(raw) != len(scored):
        raw = normalize_cliente_id(raw)
        scored_ids = normalize_cliente_id(scored)[["cliente_id"]]
        raw = raw.merge(scored_ids, on="cliente_id", how="inner")

    scored = merge_scored_with_manual(scored)

    routes = {
        "Resumen": lambda: page_resumen(scored, raw),
        "Insights": lambda: page_insights_full(scored, raw),
        "Lista de riesgo": lambda: page_lista(scored),
        "Cobranza preventiva": lambda: page_preventivos(scored, raw),
        "Detalle socio": lambda: page_detalle(scored),
    }
    routes.get(page, lambda: page_resumen(scored, raw))()


if __name__ == "__main__":
    main()
