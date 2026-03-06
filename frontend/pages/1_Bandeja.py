"""
Pantalla 1 — Bandeja diaria.
Punto de entrada operativo. Muestra todos los proyectos del dia anterior,
resumen por estado, filtros y acceso rapido al detalle.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, timedelta
import streamlit as st
from services.api import get_projects, run_daily, STATUS_CONFIG, BRAND, render_step_indicator

st.set_page_config(page_title="Bandeja — CGM", layout="wide")

# Fecha siempre ayer
REPORT_DATE = date.today() - timedelta(days=1)
report_date_str = str(REPORT_DATE)

# Orden de severidad para ordenar la tabla
STATUS_PRIORITY = {
    "ALERT": 0,
    "REQUIERE_REVISION_HUMANA": 1,
    "MANUAL_REQUIRED": 2,
    "AUTO_RECOVERED": 3,
    "AUTO_OK": 4,
}

SOURCE_LABELS = {
    "quoia": "Quoia",
    "fusion_solar": "Fusion Solar",
    "manual": "Manual",
    "sheets": "Sheets",
}

# ── Header ─────────────────────────────────────────────────────────────────────
with st.sidebar:
    current_step = st.session_state.get("process_step", 0)
    render_step_indicator(current_step)

col_title, col_btn = st.columns([4, 1])
with col_title:
    titulo_color = BRAND["purpura_profundo"]
    fecha_label = REPORT_DATE.strftime("%d de %B de %Y")
    st.markdown(
        f"<h2 style='color:{titulo_color}; margin-bottom:2px;'>Bandeja diaria</h2>"
        f"<p style='color:#888; margin-top:0;'>Generacion del {fecha_label} &nbsp;|&nbsp; "
        f"<strong>Fecha de reporte: {REPORT_DATE.strftime('%d/%m/%Y')}</strong></p>",
        unsafe_allow_html=True,
    )

with col_btn:
    st.markdown("<div style='padding-top:18px;'>", unsafe_allow_html=True)
    iniciar = st.button(
        "Iniciar proceso del dia",
        type="primary",
        use_container_width=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)

if iniciar:
    with st.spinner("Iniciando proceso..."):
        result = run_daily(report_date_str)
    st.session_state.process_step = 1
    st.success(result.get("message", "Proceso iniciado."))

st.divider()

# ── Cargar proyectos ───────────────────────────────────────────────────────────
try:
    projects = get_projects(report_date_str)
except Exception as e:
    st.error(f"Error al cargar proyectos: {e}")
    st.stop()

projects_sorted = sorted(
    projects,
    key=lambda p: STATUS_PRIORITY.get(p["status"], 99),
)

# ── Resumen por conteo ─────────────────────────────────────────────────────────
st.markdown("**Resumen del dia**")
summary_cols = st.columns(len(STATUS_CONFIG))
for col, (status_key, cfg) in zip(summary_cols, STATUS_CONFIG.items()):
    count = sum(1 for p in projects_sorted if p["status"] == status_key)
    bg = cfg["color"]
    fg = cfg["text_color"]
    with col:
        st.markdown(
            f"<div style='text-align:center; padding:10px 6px; border-radius:8px; "
            f"background:{bg}; color:{fg}; font-weight:600;'>"
            f"{cfg['icon']}<br/>"
            f"<span style='font-size:1.6em; line-height:1.2;'>{count}</span><br/>"
            f"<small style='font-weight:400;'>{cfg['label']}</small>"
            f"</div>",
            unsafe_allow_html=True,
        )

st.markdown("")

# ── Filtros ────────────────────────────────────────────────────────────────────
filtro = st.radio(
    "Filtrar:",
    options=["Todos", "Solo alertas", "Pendientes de revision", "Listos XM"],
    horizontal=True,
    label_visibility="collapsed",
)

if filtro == "Solo alertas":
    projects_view = [p for p in projects_sorted if p["status"] == "ALERT"]
elif filtro == "Pendientes de revision":
    projects_view = [p for p in projects_sorted if p.get("human_approval_required")]
elif filtro == "Listos XM":
    projects_view = [p for p in projects_sorted if p.get("xm_ready")]
else:
    projects_view = projects_sorted

st.divider()

# ── Tabla de proyectos ─────────────────────────────────────────────────────────
if not projects_view:
    st.info("No hay proyectos para el filtro seleccionado.")
    st.stop()

# Cabecera de la tabla
header = st.columns([2.5, 1.5, 1.1, 1.1, 1.1, 1.0, 1.0, 0.7])
for col, label in zip(
    header,
    ["Proyecto", "Estado", "Medidor kWh", "Inversores kWh", "Desviacion", "Fuente", "Confianza", ""],
):
    col.markdown(
        f"<small style='color:#888; font-weight:700; text-transform:uppercase; "
        f"letter-spacing:0.05em;'>{label}</small>",
        unsafe_allow_html=True,
    )

st.markdown(
    "<hr style='margin:4px 0 8px 0; border:none; border-top:1px solid #ddd;'>",
    unsafe_allow_html=True,
)

alerta_rojo = BRAND["alerta_rojo"]
purpura = BRAND["purpura_energico"]
avena = BRAND["avena"]
profundo = BRAND["purpura_profundo"]

for p in projects_view:
    cfg = STATUS_CONFIG[p["status"]]
    is_alert = p["status"] == "ALERT"
    is_review = p.get("human_approval_required")

    # Fondo de fila para estados que requieren atencion
    if is_alert:
        row_style = (
            f"background:{cfg['color']}20; border-left:4px solid {cfg['color']}; "
            f"border-radius:4px; padding:4px 8px;"
        )
    elif is_review:
        row_style = (
            f"background:{cfg['color']}15; border-left:3px solid {cfg['color']}; "
            f"border-radius:4px; padding:4px 8px;"
        )
    else:
        row_style = "padding:4px 8px;"

    row = st.columns([2.5, 1.5, 1.1, 1.1, 1.1, 1.0, 1.0, 0.7])

    with row[0]:
        st.markdown(
            f"<div style='{row_style}'><strong>{p['project_name']}</strong></div>",
            unsafe_allow_html=True,
        )

    with row[1]:
        badge_bg = cfg["color"]
        badge_fg = cfg["text_color"]
        st.markdown(
            f"<span style='background:{badge_bg}; color:{badge_fg}; "
            f"padding:2px 10px; border-radius:12px; font-size:0.78em; font-weight:700;'>"
            f"{cfg['icon']} {cfg['label']}</span>",
            unsafe_allow_html=True,
        )

    with row[2]:
        st.markdown(f"{p['meter_total']:,.1f}")

    with row[3]:
        st.markdown(f"{p['inverters_total']:,.1f}")

    with row[4]:
        desv = p["deviation_pct"]
        limite = p["allowed_loss_pct"]
        color_desv = alerta_rojo if desv > limite else purpura
        st.markdown(
            f"<span style='color:{color_desv}; font-weight:700;'>{desv:.2f}%</span>"
            f"<small style='color:#aaa;'>&nbsp;/ {limite:.1f}%</small>",
            unsafe_allow_html=True,
        )

    with row[5]:
        src = p.get("source_used", "N/D")
        st.markdown(
            f"<code style='font-size:0.8em;'>{SOURCE_LABELS.get(src, src)}</code>",
            unsafe_allow_html=True,
        )

    with row[6]:
        conf = p.get("confidence")
        if conf is not None:
            conf_color = alerta_rojo if conf < 0.5 else purpura
            st.markdown(
                f"<span style='color:{conf_color}; font-weight:600;'>"
                f"{conf * 100:.0f}%</span>",
                unsafe_allow_html=True,
            )
        else:
            st.caption("N/D")

    with row[7]:
        if st.button("Ver", key=f"ver_{p['project_id']}", use_container_width=True):
            st.session_state.selected_project_id = p["project_id"]
            st.switch_page("pages/2_Revision_Proyecto.py")

    st.markdown(
        "<hr style='margin:2px 0; border:none; border-top:1px solid #eee;'>",
        unsafe_allow_html=True,
    )
