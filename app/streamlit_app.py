"""
Dashboard de prevención de mora — prototipo hackathon.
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

from predict import MoraPredictor  # noqa: E402

DATA_DIR = ROOT / "data"
DEFAULT_CSV = DATA_DIR / "demo_socios.csv"
FALLBACK_CSV = ROOT.parent / "dataset_test_temporal.csv"

NIVEL_ORDER = ["Muy alto", "Alto", "Medio", "Bajo"]
NIVEL_COLORS = {
    "Muy alto": "#c0392b",
    "Alto": "#e67e22",
    "Medio": "#f1c40f",
    "Bajo": "#27ae60",
}


@st.cache_resource(show_spinner="Cargando modelo…")
def get_predictor() -> MoraPredictor:
    pkl = ROOT / "modelo_mora_futura.pkl"
    if not pkl.exists():
        raise FileNotFoundError(
            f"No se encontró {pkl.name}. Colócalo en la raíz del proyecto."
        )
    return MoraPredictor()


@st.cache_data(show_spinner=False)
def load_csv_bytes(content: bytes) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(content))


def load_default_dataset() -> pd.DataFrame | None:
    for path in (DEFAULT_CSV, FALLBACK_CSV):
        if path.exists():
            return pd.read_csv(path)
    return None


def run_scoring(df: pd.DataFrame) -> pd.DataFrame:
    return get_predictor().score(df)


def kpi_row(scored: pd.DataFrame) -> None:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Socios evaluados", f"{len(scored):,}")
    c2.metric("Riesgo muy alto", int((scored["nivel_riesgo"] == "Muy alto").sum()))
    c3.metric("Riesgo alto", int((scored["nivel_riesgo"] == "Alto").sum()))
    c4.metric("Prob. promedio", f"{scored['prob_mora_futura'].mean():.1%}")
    c5.metric(
        "Acción urgente",
        int((scored["accion"] == "Contacto preventivo urgente").sum()),
    )


def page_resumen(scored: pd.DataFrame) -> None:
    st.subheader("Resumen ejecutivo")
    kpi_row(scored)

    col1, col2 = st.columns(2)
    counts = scored["nivel_riesgo"].value_counts().reindex(NIVEL_ORDER, fill_value=0)

    with col1:
        fig = px.bar(
            x=counts.index.astype(str),
            y=counts.values,
            labels={"x": "Nivel", "y": "Socios"},
            title="Distribución por nivel de riesgo",
            color=counts.index.astype(str),
            color_discrete_map=NIVEL_COLORS,
        )
        fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="Cantidad")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig2 = px.histogram(
            scored,
            x="prob_mora_futura",
            nbins=30,
            title="Distribución de probabilidad de mora futura",
            labels={"prob_mora_futura": "Probabilidad"},
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("#### Top 15 mayor riesgo")
    cols_show = ["cliente_id", "prob_mora_futura", "nivel_riesgo", "accion", "rank_riesgo"]
    extra = [c for c in ("ingresos_socio", "n_creditos_unicos") if c in scored.columns]
    st.dataframe(
        scored[cols_show + extra].head(15),
        use_container_width=True,
        hide_index=True,
    )


def page_lista(scored: pd.DataFrame) -> None:
    st.subheader("Lista de socios por riesgo")
    filtro = st.multiselect("Filtrar por nivel", options=NIVEL_ORDER, default=NIVEL_ORDER)
    prob_min = st.slider("Probabilidad mínima", 0.0, 1.0, 0.0, 0.01)
    q = st.text_input("Buscar cliente_id (contiene)", "")

    view = scored[scored["nivel_riesgo"].isin(filtro)]
    view = view[view["prob_mora_futura"] >= prob_min]
    if q.strip():
        view = view[view["cliente_id"].astype(str).str.contains(q.strip(), case=False, na=False)]

    st.caption(f"Mostrando {len(view):,} de {len(scored):,} socios")
    display_cols = [
        c
        for c in [
            "rank_riesgo",
            "cliente_id",
            "prob_mora_futura",
            "nivel_riesgo",
            "accion",
            "pred_mora_futura",
            "fecha_corte",
            "ingresos_socio",
            "n_creditos_unicos",
        ]
        if c in view.columns
    ]
    st.dataframe(view[display_cols], use_container_width=True, hide_index=True)

    buf = io.StringIO()
    view.to_csv(buf, index=False)
    st.download_button(
        "Descargar lista filtrada (CSV)",
        buf.getvalue(),
        file_name="lista_riesgo_mora.csv",
        mime="text/csv",
    )


def page_preventivos(scored: pd.DataFrame, raw: pd.DataFrame | None) -> None:
    st.subheader("Cobranza preventiva")
    st.info(
        "Socios con mayor probabilidad de caer en mora en el próximo período. "
        "Priorizar contacto según la columna **acción**."
    )
    if raw is not None and "mora_actual" in raw.columns:
        preventivos = scored[raw["mora_actual"].values == 0]
        preventivos = preventivos[preventivos["prob_mora_futura"] >= get_predictor().umbral_alto]
    else:
        preventivos = scored[scored["nivel_riesgo"].isin(["Muy alto", "Alto"])]

    kpi_row(preventivos)
    cols = ["cliente_id", "prob_mora_futura", "nivel_riesgo", "accion", "rank_riesgo"]
    st.dataframe(preventivos[cols], use_container_width=True, hide_index=True)

    buf = io.StringIO()
    preventivos.to_csv(buf, index=False)
    st.download_button(
        "Exportar lista preventiva (CSV)",
        buf.getvalue(),
        file_name="lista_preventiva_cobranza.csv",
        mime="text/csv",
    )


def page_detalle(scored: pd.DataFrame) -> None:
    st.subheader("Detalle de socio")
    ids = scored["cliente_id"].astype(str).tolist()
    sel = st.selectbox("Seleccionar cliente_id", ids, index=0)
    row = scored[scored["cliente_id"].astype(str) == sel].iloc[0]

    c1, c2, c3 = st.columns(3)
    c1.metric("Probabilidad mora futura", f"{row['prob_mora_futura']:.1%}")
    c2.metric("Nivel de riesgo", row["nivel_riesgo"])
    c3.metric("Ranking", int(row["rank_riesgo"]))
    st.success(f"**Acción recomendada:** {row['accion']}")
    st.json(row.to_dict())


def page_carga() -> None:
    st.subheader("Cargar datos y ejecutar scoring")
    st.markdown(
        "Sube un CSV con el mismo formato que `dataset_entrenamiento_prevencion.csv`."
    )

    uploaded = st.file_uploader("Archivo CSV de socios", type=["csv"])
    use_default = st.checkbox("Usar dataset de demo local", value=uploaded is None)

    raw = None
    if uploaded is not None:
        raw = load_csv_bytes(uploaded.getvalue())
        st.success(f"Archivo cargado: {len(raw):,} filas × {len(raw.columns)} columnas")
    elif use_default:
        raw = load_default_dataset()
        if raw is None:
            st.warning(
                f"No hay demo en `{DEFAULT_CSV}` ni en `{FALLBACK_CSV}`. "
                "Sube un CSV o copia el dataset de prueba a `data/demo_socios.csv`."
            )
            return
        st.success(f"Dataset local: {len(raw):,} socios")

    if raw is not None and st.button("Ejecutar scoring", type="primary"):
        with st.spinner("Calculando riesgo…"):
            scored = run_scoring(raw)
        st.session_state["raw_df"] = raw
        st.session_state["scored_df"] = scored
        st.session_state["scored_at"] = datetime.now().isoformat(timespec="seconds")
        st.success(f"Scoring completado — {len(scored):,} socios")


def page_arquitectura() -> None:
    st.subheader("Arquitectura del prototipo")
    st.markdown(
        """
        | Capa | Componente |
        |------|------------|
        | **Ingesta** | CSV local / carga manual (Streamlit) |
        | **Almacenamiento** | SQLite (`db/mora_demo.db`) vía `etl/load_to_sqlite.py` |
        | **Motor de riesgo** | `MoraPredictor` + LightGBM (`modelo_mora_futura.pkl`) |
        | **Perfilamiento** | Features transaccionales + agregados crédito (`xt_*`) |
        | **Visualización** | Dashboard Streamlit + Plotly |
        | **Acciones** | Muy alto → contacto urgente; Alto → seguimiento; resto → monitoreo |
        """
    )
    cfg_path = ROOT / "config.json"
    if cfg_path.exists():
        import json

        with open(cfg_path, encoding="utf-8") as f:
            st.json(json.load(f))


def main() -> None:
    st.set_page_config(
        page_title="Prevención de Mora",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.title("Prevención de mora — Perfilamiento transaccional")
    st.caption("Prototipo · Modelo LightGBM · Socios con crédito vigente")

    try:
        get_predictor()
        model_ok = True
    except FileNotFoundError as e:
        model_ok = False
        st.error(str(e))

    with st.sidebar:
        st.header("Navegación")
        page = st.radio(
            "Sección",
            [
                "Resumen",
                "Lista de riesgo",
                "Cobranza preventiva",
                "Detalle socio",
                "Cargar / Scoring",
                "Arquitectura",
            ],
        )
        if st.session_state.get("scored_at"):
            st.caption(f"Último scoring: {st.session_state['scored_at']}")

        if model_ok and st.button("Scoring rápido (demo local)"):
            raw = load_default_dataset()
            if raw is not None:
                with st.spinner("Scoring…"):
                    st.session_state["raw_df"] = raw
                    st.session_state["scored_df"] = run_scoring(raw)
                    st.session_state["scored_at"] = datetime.now().isoformat(timespec="seconds")
                st.rerun()
            else:
                st.sidebar.warning("Coloca `data/demo_socios.csv` para scoring rápido.")

    if page == "Cargar / Scoring":
        page_carga()
        return

    if page == "Arquitectura":
        page_arquitectura()
        return

    if not model_ok:
        st.stop()

    scored = st.session_state.get("scored_df")
    raw = st.session_state.get("raw_df")

    if scored is None:
        raw = load_default_dataset()
        if raw is not None:
            with st.spinner("Cargando y evaluando dataset de demo…"):
                scored = run_scoring(raw)
                st.session_state["raw_df"] = raw
                st.session_state["scored_df"] = scored
        else:
            st.warning(
                "No hay resultados de scoring. Ve a **Cargar / Scoring** o agrega "
                "`data/demo_socios.csv`."
            )
            st.stop()

    if page == "Resumen":
        page_resumen(scored)
    elif page == "Lista de riesgo":
        page_lista(scored)
    elif page == "Cobranza preventiva":
        page_preventivos(scored, raw)
    elif page == "Detalle socio":
        page_detalle(scored)


if __name__ == "__main__":
    main()
