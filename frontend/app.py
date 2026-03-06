"""
CGM Automatizacion — Consola de Operador XM
Entrada principal de la aplicacion Streamlit.

Fecha de reporte: siempre el dia anterior (hoy - 1 dia).
"""
import sys
from pathlib import Path

# Permite importar desde frontend/ independientemente del directorio de ejecucion
sys.path.insert(0, str(Path(__file__).parent))

from datetime import date, timedelta
import streamlit as st
from services.api import get_projects, STATUS_CONFIG, BRAND, render_step_indicator

# ── Configuracion global ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="CGM — Consola XM",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Fecha de reporte: siempre ayer ─────────────────────────────────────────────
REPORT_DATE = date.today() - timedelta(days=1)

if "report_date" not in st.session_state:
    st.session_state.report_date = REPORT_DATE

# ── Cargar proyectos para badge en sidebar ─────────────────────────────────────
try:
    projects = get_projects(str(REPORT_DATE))
    alert_count = sum(
        1 for p in projects
        if p["status"] == "ALERT" or p.get("human_approval_required")
    )
except Exception:
    projects = []
    alert_count = 0

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### CGM Automatizacion")
    st.caption(f"Reporte: **{REPORT_DATE.strftime('%d/%m/%Y')}** (ayer)")
    st.divider()

    if alert_count > 0:
        st.error(f"ALERTA: {alert_count} proyecto(s) requieren atencion")
    else:
        st.success("Sin alertas activas")

    st.divider()

    st.caption("Estado de integraciones")
    st.caption("Backend: [MOCK]")
    st.caption("Quoia: pendiente")
    st.caption("Fusion Solar: pendiente")
    st.caption("Google Sheets: pendiente")

    st.divider()
    current_step = st.session_state.get("process_step", 0)
    render_step_indicator(current_step)
    st.divider()
    st.caption("v0.1.0 — Fase 6")

# ── Home ───────────────────────────────────────────────────────────────────────
st.markdown(
    f"<h1 style='color:{BRAND[\"purpura_profundo\"]};'>"
    f"CGM <span style='color:{BRAND[\"purpura_energico\"]};'>—</span> "
    f"Consola de Operador XM</h1>",
    unsafe_allow_html=True,
)

col1, col2 = st.columns([3, 1])
with col1:
    st.markdown(
        f"**Fecha de reporte:** {REPORT_DATE.strftime('%A %d de %B de %Y')} "
        f"— generacion y consumo del dia anterior"
    )
with col2:
    total = len(projects)
    ok = sum(1 for p in projects if p["status"] in ("AUTO_OK", "AUTO_RECOVERED"))
    pendientes = total - ok
    st.metric("Proyectos listos", f"{ok} / {total}")
    if pendientes > 0:
        st.metric("Pendientes", pendientes, delta_color="inverse")

st.divider()
st.info("Navega usando el menu lateral para operar la consola.")

# Resumen rapido de estados si hay proyectos
if projects:
    st.markdown("#### Resumen del dia")
    cols = st.columns(len(STATUS_CONFIG))
    for i, (status_key, cfg) in enumerate(STATUS_CONFIG.items()):
        count = sum(1 for p in projects if p["status"] == status_key)
        with cols[i]:
            text_color = cfg.get("text_color", BRAND["avena"])
            st.markdown(
                f"<div style='"
                f"text-align:center; padding:14px; border-radius:8px; "
                f"background-color:{cfg['color']}; color:{text_color}; "
                f"font-weight:600;'>"
                f"{cfg['icon']}<br/>"
                f"<span style='font-size:1.6em;'>{count}</span><br/>"
                f"<small style='font-weight:400;'>{cfg['label']}</small>"
                f"</div>",
                unsafe_allow_html=True,
            )
