"""Tema empresarial verde / amarillo suave."""

from __future__ import annotations

import streamlit as st

# Paleta corporativa
C = {
    "green_dark": "#14532d",
    "green_darker": "#052e16",
    "green": "#166534",
    "green_mid": "#15803d",
    "green_light": "#dcfce7",
    "green_pale": "#f0fdf4",
    "yellow_soft": "#fef9c3",
    "yellow_mid": "#fde68a",
    "yellow_accent": "#ca8a04",
    "text": "#1a2e1a",
    "text_muted": "#4b5563",
    "border": "#d1e7d4",
    "white": "#ffffff",
}

NIVEL_ORDER = ["Muy alto", "Alto", "Medio", "Bajo"]

NIVEL_STYLE = {
    "Muy alto": {
        "color": "#92400e",
        "bg": "#fef3c7",
        "border": "#fcd34d",
        "accent": "#b45309",
    },
    "Alto": {
        "color": "#a16207",
        "bg": "#fef9c3",
        "border": "#fde68a",
        "accent": "#ca8a04",
    },
    "Medio": {
        "color": "#854d0e",
        "bg": "#fffbeb",
        "border": "#fef08a",
        "accent": "#eab308",
    },
    "Bajo": {
        "color": "#14532d",
        "bg": "#dcfce7",
        "border": "#86efac",
        "accent": "#166534",
    },
}

MENU_ITEMS = [
    "Resumen",
    "Insights",
    "Lista de riesgo",
    "Evaluación manual",
    "Cómo cargar datos",
    "Cobranza preventiva",
    "Detalle socio",
    "Cargar datos",
]

PLOT_COLORS = {k: v["accent"] for k, v in NIVEL_STYLE.items()}
CHART_LAYOUT = dict(
    plot_bgcolor=C["white"],
    paper_bgcolor=C["green_pale"],
    font_family="IBM Plex Sans, DM Sans, system-ui, sans-serif",
    font_color=C["text"],
    margin=dict(t=48, b=36, l=24, r=16),
    title_font_size=15,
)


def inject_styles() -> None:
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'IBM Plex Sans', system-ui, sans-serif;
        }}

        .stApp {{
            background-color: {C["green_pale"]};
        }}

        .block-container {{
            padding-top: 1rem;
            max-width: 1280px;
        }}

        .main-header {{
            background: linear-gradient(135deg, {C["green_dark"]} 0%, {C["green_mid"]} 100%);
            color: {C["white"]};
            padding: 1.35rem 1.5rem;
            border-radius: 12px;
            margin-bottom: 1.5rem;
            border-left: 5px solid {C["yellow_mid"]};
        }}
        .main-header h1 {{
            color: {C["white"]} !important;
            font-size: 1.65rem !important;
            font-weight: 600 !important;
            margin: 0 !important;
        }}
        .main-header p {{
            color: #d1fae5;
            margin: 0.35rem 0 0 0;
            font-size: 0.9rem;
        }}

        [data-testid="stSidebar"] {{
            background: {C["green_dark"]} !important;
        }}
        [data-testid="stSidebar"] > div:first-child {{
            background: {C["green_dark"]} !important;
        }}
        [data-testid="stSidebar"] .stMarkdown, [data-testid="stSidebar"] label, [data-testid="stSidebar"] p {{
            color: #ecfdf5 !important;
        }}
        [data-testid="stSidebar"] hr {{
            border-color: {C["green_mid"]} !important;
            opacity: 0.5;
        }}

        /* Menú lateral — botones planos, sin radio */
        [data-testid="stSidebar"] .stButton > button {{
            width: 100% !important;
            justify-content: flex-start !important;
            text-align: left !important;
            font-weight: 500 !important;
            font-size: 0.88rem !important;
            padding: 0.62rem 1rem !important;
            margin: 0.1rem 0 !important;
            border-radius: 8px !important;
            border: none !important;
            box-shadow: none !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="secondary"] {{
            background: transparent !important;
            color: #bbf7d0 !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {{
            background: rgba(5, 46, 22, 0.6) !important;
            color: {C["yellow_soft"]} !important;
        }}
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background: {C["green_darker"]} !important;
            color: {C["yellow_soft"]} !important;
            font-weight: 600 !important;
            border-left: 3px solid {C["yellow_mid"]} !important;
        }}

        .risk-badge {{
            display: inline-block;
            padding: 0.38rem 1rem;
            border-radius: 6px;
            font-size: 0.82rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            border: 1px solid;
        }}

        .kpi-card {{
            background: {C["white"]};
            border: 1px solid {C["border"]};
            border-radius: 10px;
            padding: 1rem 1.15rem;
            height: 100%;
        }}
        .kpi-label {{
            font-size: 0.68rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: {C["text_muted"]};
            margin: 0 0 0.35rem 0;
        }}
        .kpi-value {{
            font-size: 1.5rem;
            font-weight: 600;
            color: {C["text"]};
            margin: 0;
        }}

        .section-lead {{
            color: {C["text_muted"]};
            font-size: 0.92rem;
            margin: -0.2rem 0 1.25rem 0;
        }}

        .insight-box {{
            background: {C["yellow_soft"]};
            border-left: 4px solid {C["yellow_accent"]};
            padding: 1rem 1.2rem;
            border-radius: 0 8px 8px 0;
            margin: 0.5rem 0 1rem 0;
            color: {C["text"]};
            font-size: 0.9rem;
            line-height: 1.55;
        }}
        .insight-box strong {{ color: {C["green_dark"]}; }}

        h2, h3 {{ color: {C["green_dark"]} !important; font-weight: 600 !important; }}

        .stButton > button[kind="primary"]:not([data-testid="stSidebar"] button) {{
            background: {C["green"]} !important;
            border: none !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_main_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="main-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def risk_badge_html(nivel: str) -> str:
    s = NIVEL_STYLE.get(nivel, NIVEL_STYLE["Bajo"])
    return (
        f'<span class="risk-badge" style="color:{s["color"]};background:{s["bg"]};'
        f'border-color:{s["border"]};">{nivel}</span>'
    )


def render_risk_badge(nivel: str) -> None:
    st.markdown(risk_badge_html(nivel), unsafe_allow_html=True)


def kpi_card(label: str, value: str, accent: str | None = None) -> None:
    accent = accent or C["green"]
    st.markdown(
        f"""
        <div class="kpi-card" style="border-top: 3px solid {accent};">
            <p class="kpi-label">{label}</p>
            <p class="kpi-value">{value}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def insight_box(html: str) -> None:
    st.markdown(f'<div class="insight-box">{html}</div>', unsafe_allow_html=True)


def sidebar_nav() -> str:
    if "nav_page" not in st.session_state:
        st.session_state.nav_page = "Resumen"

    st.sidebar.markdown(
        f'<p style="font-size:0.72rem;text-transform:uppercase;letter-spacing:0.1em;'
        f'color:#86efac;margin-bottom:0.5rem;">Navegación</p>',
        unsafe_allow_html=True,
    )

    for label in MENU_ITEMS:
        active = st.session_state.nav_page == label
        if st.sidebar.button(
            label,
            key=f"nav_{label}",
            use_container_width=True,
            type="primary" if active else "secondary",
        ):
            st.session_state.nav_page = label
            st.rerun()

    return st.session_state.nav_page
