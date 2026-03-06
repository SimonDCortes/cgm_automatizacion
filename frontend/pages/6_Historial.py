"""
Pantalla 6 — Historial de decisiones.
Vista de auditoria: recomendacion original del sistema vs decision humana,
fecha, operador y notas. Incluye filtros por fecha, proyecto y tipo de decision.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, timedelta
import streamlit as st
import pandas as pd
from services.api import get_projects, get_history, BRAND, render_step_indicator

st.set_page_config(page_title="Historial — CGM", layout="wide")

REPORT_DATE = date.today() - timedelta(days=1)
report_date_str = str(REPORT_DATE)

c_purpura = BRAND["purpura_energico"]
c_naranja = BRAND["warning_naranja"]
c_rojo    = BRAND["alerta_rojo"]
c_profundo = BRAND["purpura_profundo"]
c_avena   = BRAND["avena"]
c_amarillo = BRAND["amarillo_solar"]

DECISION_CONFIG = {
    "approve_source": {
        "label": "Fuente aprobada",
        "color": c_purpura,
        "icon": "[APR]",
    },
    "mark_manual": {
        "label": "Carga manual",
        "color": c_naranja,
        "icon": "[MAN]",
    },
    "retry_fetch": {
        "label": "Reintento",
        "color": "#38BDF8",
        "icon": "[RET]",
    },
}

# ── Sidebar ────────────────────────────────────────────────────────────────────
try:
    all_projects = get_projects(report_date_str)
    project_names = {p["project_id"]: p["project_name"] for p in all_projects}
except Exception:
    all_projects = []
    project_names = {}

with st.sidebar:
    st.markdown("### Historial")
    st.divider()
    render_step_indicator(st.session_state.get("process_step", 3))
    st.divider()
    if st.button("Ir a Bandeja", use_container_width=True):
        st.switch_page("pages/1_Bandeja.py")
    if st.button("Ir a Reportes XM", use_container_width=True):
        st.switch_page("pages/5_Reportes_XM.py")

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown(
    f"<h2 style='color:{c_profundo}; margin-bottom:2px;'>Historial de decisiones</h2>"
    f"<p style='color:#888; margin-top:0;'>Registro de auditoria — "
    f"recomendacion del sistema vs decision del operador</p>",
    unsafe_allow_html=True,
)

st.divider()

# ── Filtros ────────────────────────────────────────────────────────────────────
st.markdown("#### Filtros")
col_f1, col_f2, col_f3, col_f4 = st.columns(4)

with col_f1:
    fecha_filtro = st.date_input(
        "Fecha",
        value=REPORT_DATE,
        max_value=date.today(),
        label_visibility="collapsed",
        help="Fecha del historial a consultar",
    )

with col_f2:
    opciones_proyecto = ["Todos"] + [
        f"{pid} — {nombre}"
        for pid, nombre in sorted(project_names.items(), key=lambda x: x[1])
    ]
    filtro_proyecto = st.selectbox(
        "Proyecto",
        options=opciones_proyecto,
        label_visibility="collapsed",
    )
    pid_filtro = None if filtro_proyecto == "Todos" else filtro_proyecto.split(" — ")[0]

with col_f3:
    tipo_opciones = ["Todas las decisiones"] + [
        cfg["label"] for cfg in DECISION_CONFIG.values()
    ]
    filtro_tipo = st.selectbox(
        "Tipo de decision",
        options=tipo_opciones,
        label_visibility="collapsed",
    )
    tipo_key_filtro = None
    if filtro_tipo != "Todas las decisiones":
        tipo_key_filtro = next(
            (k for k, v in DECISION_CONFIG.items() if v["label"] == filtro_tipo),
            None,
        )

with col_f4:
    buscar_btn = st.button("Aplicar filtros", use_container_width=True, type="primary")

st.divider()

# ── Cargar historial ───────────────────────────────────────────────────────────
try:
    history_raw = get_history(str(fecha_filtro))
except Exception as e:
    st.error(f"Error al cargar historial: {e}")
    st.stop()

# Aplicar filtros
history = history_raw
if pid_filtro:
    history = [h for h in history if h.get("project_id") == pid_filtro]
if tipo_key_filtro:
    history = [h for h in history if h.get("human_decision") == tipo_key_filtro]

# ── Contadores de resumen ──────────────────────────────────────────────────────
col_c1, col_c2, col_c3, col_c4 = st.columns(4)
with col_c1:
    st.metric("Registros", len(history))
with col_c2:
    n_apr = sum(1 for h in history if h.get("human_decision") == "approve_source")
    st.metric("Fuentes aprobadas", n_apr)
with col_c3:
    n_man = sum(1 for h in history if h.get("human_decision") == "mark_manual")
    st.metric("Cargas manuales", n_man)
with col_c4:
    n_ret = sum(1 for h in history if h.get("human_decision") == "retry_fetch")
    st.metric("Reintentos", n_ret)

st.markdown("")

if not history:
    st.info(
        "No hay registros de historial para los filtros seleccionados. "
        "Las decisiones del operador aparecen aqui despues de ejecutarse."
    )
    st.stop()

# ── Tabla de historial ─────────────────────────────────────────────────────────
# Cabecera
header_cols = st.columns([2, 1.2, 2.5, 1.5, 1.2, 1.2, 1.5])
for col, lbl in zip(
    header_cols,
    ["Proyecto", "Decision", "Recomendacion original", "Fuente aprobada", "Operador", "Fecha/Hora", "Nota"],
):
    col.markdown(
        f"<small style='color:#888; font-weight:700; text-transform:uppercase; "
        f"letter-spacing:0.05em;'>{lbl}</small>",
        unsafe_allow_html=True,
    )

st.markdown(
    "<hr style='margin:4px 0 8px 0; border:none; border-top:1px solid #ddd;'>",
    unsafe_allow_html=True,
)

for entry in sorted(history, key=lambda x: x.get("timestamp", ""), reverse=True):
    dec_key = entry.get("human_decision", "")
    dec_cfg = DECISION_CONFIG.get(dec_key, {"label": dec_key, "color": "#888", "icon": "?"})
    timestamp = entry.get("timestamp", "")
    fecha_hora = timestamp.replace("T", " ")[:16] if timestamp else "N/D"

    row = st.columns([2, 1.2, 2.5, 1.5, 1.2, 1.2, 1.5])

    with row[0]:
        nombre = entry.get("project_name", entry.get("project_id", "N/D"))
        st.markdown(f"**{nombre}**")

    with row[1]:
        bg = dec_cfg["color"]
        st.markdown(
            f"<span style='background:{bg}; color:{c_avena}; padding:3px 10px; "
            f"border-radius:12px; font-size:0.78em; font-weight:700;'>"
            f"{dec_cfg['icon']} {dec_cfg['label']}</span>",
            unsafe_allow_html=True,
        )

    with row[2]:
        rec = entry.get("recommended_action", "—")
        st.markdown(
            f"<small style='color:#555;'>{rec}</small>",
            unsafe_allow_html=True,
        )

    with row[3]:
        src = entry.get("approved_source")
        SOURCE_LABELS = {
            "quoia": "Quoia",
            "fusion_solar": "Fusion Solar",
            "manual": "Manual",
            "sheets": "Sheets",
        }
        if src:
            st.markdown(
                f"<code style='font-size:0.82em;'>{SOURCE_LABELS.get(src, src)}</code>",
                unsafe_allow_html=True,
            )
        else:
            st.caption("—")

    with row[4]:
        st.caption(entry.get("operator", "N/D"))

    with row[5]:
        st.caption(fecha_hora)

    with row[6]:
        nota = entry.get("note", "")
        if nota:
            st.markdown(
                f"<small style='color:#666; font-style:italic;'>{nota}</small>",
                unsafe_allow_html=True,
            )
        else:
            st.caption("—")

    st.markdown(
        "<hr style='margin:2px 0; border:none; border-top:1px solid #f0f0f0;'>",
        unsafe_allow_html=True,
    )

# ── Exportar historial ────────────────────────────────────────────────────────
st.divider()
st.markdown("#### Exportar")

df_export = pd.DataFrame([
    {
        "Proyecto": h.get("project_name", h.get("project_id")),
        "Fecha": h.get("date"),
        "Decision": DECISION_CONFIG.get(h.get("human_decision", ""), {}).get("label", h.get("human_decision")),
        "Recomendacion original": h.get("recommended_action"),
        "Fuente aprobada": h.get("approved_source", ""),
        "Nota": h.get("note", ""),
        "Operador": h.get("operator"),
        "Timestamp": h.get("timestamp"),
    }
    for h in history
])

csv_export = df_export.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Descargar historial como CSV",
    data=csv_export,
    file_name=f"historial_{fecha_filtro}.csv",
    mime="text/csv",
)
