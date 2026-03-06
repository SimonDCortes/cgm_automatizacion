"""
Pantalla 5 — Reportes XM.

Flujo obligatorio en 3 pasos:
  Paso 1 — Estado: ver que proyectos estan listos y cuales bloquean
  Paso 2 — Verificar: grafica agregada pre-envio con anomalias marcadas
  Paso 3 — Descargar: confirmar y bajar el ZIP del reporte
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, timedelta
import streamlit as st
import plotly.graph_objects as go
from services.api import (
    get_projects,
    generate_xm_report,
    get_xm_preview,
    download_xm_report,
    STATUS_CONFIG,
    BRAND,
    CHART_COLORS,
    render_step_indicator,
)

st.set_page_config(page_title="Reportes XM — CGM", layout="wide")

REPORT_DATE = date.today() - timedelta(days=1)
report_date_str = str(REPORT_DATE)

c_purpura = BRAND["purpura_energico"]
c_rojo    = BRAND["alerta_rojo"]
c_naranja = BRAND["warning_naranja"]
c_profundo = BRAND["purpura_profundo"]
c_avena   = BRAND["avena"]
c_amarillo = BRAND["amarillo_solar"]

SOURCE_LABELS = {
    "quoia": "Quoia Manager",
    "fusion_solar": "Fusion Solar",
    "manual": "Carga Manual",
    "sheets": "Google Sheets",
}

DECISION_LABELS = {
    "approve_source": "Fuente aprobada",
    "mark_manual": "Carga manual",
    "retry_fetch": "Reintento exitoso",
}

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Reportes XM")
    st.divider()
    render_step_indicator(st.session_state.get("process_step", 2))
    st.divider()
    if st.button("Ir a Bandeja", use_container_width=True):
        st.switch_page("pages/1_Bandeja.py")

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown(
    f"<h2 style='color:{c_profundo}; margin-bottom:2px;'>Reportes XM</h2>"
    f"<p style='color:#888; margin-top:0;'>Fecha de reporte: "
    f"<strong>{REPORT_DATE.strftime('%d/%m/%Y')}</strong></p>",
    unsafe_allow_html=True,
)

# ── Cargar proyectos ───────────────────────────────────────────────────────────
try:
    projects = get_projects(report_date_str)
except Exception as e:
    st.error(f"Error al cargar proyectos: {e}")
    st.stop()

listos     = [p for p in projects if p.get("xm_ready")]
pendientes = [p for p in projects if not p.get("xm_ready")]
bloqueantes = [
    p for p in projects
    if p["status"] == "ALERT" or p.get("human_approval_required")
]

# ── PASO 1 — Estado de proyectos ───────────────────────────────────────────────
st.markdown("### Paso 1 — Estado de proyectos")

col_l, col_p, col_b = st.columns(3)
with col_l:
    st.markdown(
        f"<div style='text-align:center; padding:14px; border-radius:8px; "
        f"background:{c_amarillo}; color:{c_profundo}; font-weight:700;'>"
        f"<span style='font-size:1.8em;'>{len(listos)}</span><br/>"
        f"<small>Listos para XM</small></div>",
        unsafe_allow_html=True,
    )
with col_p:
    st.markdown(
        f"<div style='text-align:center; padding:14px; border-radius:8px; "
        f"background:{c_naranja}18; border:1px solid {c_naranja}; color:{c_profundo}; font-weight:700;'>"
        f"<span style='font-size:1.8em;'>{len(pendientes)}</span><br/>"
        f"<small>Pendientes</small></div>",
        unsafe_allow_html=True,
    )
with col_b:
    color_b = c_rojo if bloqueantes else c_purpura
    st.markdown(
        f"<div style='text-align:center; padding:14px; border-radius:8px; "
        f"background:{color_b}18; border:1px solid {color_b}; color:{c_profundo}; font-weight:700;'>"
        f"<span style='font-size:1.8em;'>{len(bloqueantes)}</span><br/>"
        f"<small>Bloqueantes</small></div>",
        unsafe_allow_html=True,
    )

st.markdown("")

# Tabla de estado por proyecto
header = st.columns([2.5, 1.5, 1.2, 1.2, 1.2, 1.2])
for col, lbl in zip(header, ["Proyecto", "Estado", "Desviacion", "Fuente", "Confianza", "XM Listo"]):
    col.markdown(
        f"<small style='color:#888; font-weight:700; text-transform:uppercase; "
        f"letter-spacing:0.05em;'>{lbl}</small>",
        unsafe_allow_html=True,
    )
st.markdown("<hr style='margin:4px 0 8px 0; border:none; border-top:1px solid #ddd;'>",
            unsafe_allow_html=True)

for p in sorted(projects, key=lambda x: (x.get("xm_ready", False), x["project_name"])):
    cfg = STATUS_CONFIG.get(p["status"], {})
    listo = p.get("xm_ready", False)
    bloquea = p["status"] == "ALERT" or p.get("human_approval_required")

    row_bg = f"background:{c_rojo}12; border-left:3px solid {c_rojo};" if bloquea else ""
    row = st.columns([2.5, 1.5, 1.2, 1.2, 1.2, 1.2])

    with row[0]:
        st.markdown(
            f"<div style='{row_bg} padding:3px 8px; border-radius:4px;'>"
            f"<strong>{p['project_name']}</strong></div>",
            unsafe_allow_html=True,
        )
    with row[1]:
        bg = cfg.get("color", "#ccc")
        fg = cfg.get("text_color", c_avena)
        st.markdown(
            f"<span style='background:{bg}; color:{fg}; padding:2px 8px; "
            f"border-radius:12px; font-size:0.78em; font-weight:700;'>"
            f"{cfg.get('icon','')} {cfg.get('label', p['status'])}</span>",
            unsafe_allow_html=True,
        )
    with row[2]:
        desv = p.get("deviation_pct", 0)
        limite = p.get("allowed_loss_pct", 2.0)
        color_d = c_rojo if desv > limite else c_purpura
        st.markdown(
            f"<span style='color:{color_d}; font-weight:600;'>{desv:.2f}%</span>"
            f"<small style='color:#aaa;'> / {limite:.1f}%</small>",
            unsafe_allow_html=True,
        )
    with row[3]:
        src = p.get("source_used", "N/D")
        st.markdown(
            f"<code style='font-size:0.8em;'>{SOURCE_LABELS.get(src, src)}</code>",
            unsafe_allow_html=True,
        )
    with row[4]:
        conf = p.get("confidence")
        if conf is not None:
            color_c = c_rojo if conf < 0.5 else c_purpura
            st.markdown(
                f"<span style='color:{color_c}; font-weight:600;'>{conf*100:.0f}%</span>",
                unsafe_allow_html=True,
            )
        else:
            st.caption("N/D")
    with row[5]:
        if listo:
            st.markdown(
                f"<span style='color:{c_profundo}; background:{c_amarillo}; "
                f"padding:2px 8px; border-radius:10px; font-size:0.8em; font-weight:700;'>"
                f"LISTO</span>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"<span style='color:{c_avena}; background:{c_naranja}; "
                f"padding:2px 8px; border-radius:10px; font-size:0.8em; font-weight:700;'>"
                f"PENDIENTE</span>",
                unsafe_allow_html=True,
            )
    st.markdown("<hr style='margin:1px 0; border:none; border-top:1px solid #eee;'>",
                unsafe_allow_html=True)

# Advertencia de bloqueantes antes del boton
if bloqueantes:
    nombres_bloqueo = ", ".join(p["project_name"] for p in bloqueantes)
    st.markdown(
        f"<div style='background:{c_rojo}; color:{c_avena}; padding:12px 18px; "
        f"border-radius:8px; font-weight:600; margin:12px 0;'>"
        f"[!!!] No se puede generar el reporte. Proyectos bloqueantes: {nombres_bloqueo}. "
        f"Resuelve las revisiones pendientes en la Bandeja."
        f"</div>",
        unsafe_allow_html=True,
    )

st.divider()

# ── PASO 2 — Generar reporte y verificar grafica ───────────────────────────────
st.markdown("### Paso 2 — Generar y verificar")

# Estado de sesion para el flujo de generacion
if "xm_report_id" not in st.session_state:
    st.session_state.xm_report_id = None

col_gen, col_info = st.columns([1, 3])
with col_gen:
    generar_btn = st.button(
        "Generar reporte XM",
        type="primary",
        use_container_width=True,
        disabled=bool(bloqueantes),
    )
with col_info:
    if not bloqueantes and listos:
        st.caption(
            f"Se incluiran {len(listos)} proyecto(s) en el reporte: "
            f"{', '.join(p['project_name'] for p in listos)}."
        )
    elif not listos:
        st.caption("No hay proyectos listos para incluir en el reporte.")

if generar_btn and not bloqueantes:
    with st.spinner("Generando reporte XM..."):
        result = generate_xm_report(report_date_str)
    st.session_state.xm_report_id = result.get("report_id")
    st.session_state.process_step = 2
    st.success(
        f"Reporte generado. "
        f"Proyectos incluidos: {result.get('projects_included', '?')}. "
        f"ID: `{st.session_state.xm_report_id}`"
    )

# ── Grafica de verificacion pre-envio ─────────────────────────────────────────
if st.session_state.xm_report_id:
    report_id = st.session_state.xm_report_id
    st.markdown("#### Verificacion visual pre-envio")
    st.caption(
        "Inspecciona la curva agregada antes de confirmar el envio. "
        "Los triangulos rojos marcan horas con valores anomalos detectados automaticamente."
    )

    try:
        preview = get_xm_preview(report_id, report_date_str)
    except Exception as e:
        st.error(f"Error al cargar preview: {e}")
        st.stop()

    horas = preview["hours"]
    gen_total = preview["total_generation_kwh"]
    con_total = preview["total_consumption_kwh"]
    anomaly_hours = preview.get("anomaly_hours", [])

    fig = go.Figure()

    # Curva de generacion total
    fig.add_trace(go.Scatter(
        x=horas, y=gen_total,
        name="Generacion total (kWh)",
        mode="lines+markers",
        line=dict(color=CHART_COLORS["generacion"], width=2.5),
        marker=dict(size=4),
        fill="tozeroy",
        fillcolor=CHART_COLORS["generacion"] + "15",
        hovertemplate="%{x}:00 — %{y:.2f} kWh<extra>Generacion</extra>",
    ))

    # Curva de consumo total
    fig.add_trace(go.Scatter(
        x=horas, y=con_total,
        name="Consumo total (kWh)",
        mode="lines",
        line=dict(color=CHART_COLORS["consumo"], width=1.5, dash="dot"),
        hovertemplate="%{x}:00 — %{y:.3f} kWh<extra>Consumo</extra>",
    ))

    # Marcadores de anomalias
    if anomaly_hours:
        anomaly_vals = [gen_total[h] for h in anomaly_hours]
        fig.add_trace(go.Scatter(
            x=anomaly_hours,
            y=[v * 1.08 for v in anomaly_vals],
            name="Anomalia detectada",
            mode="markers",
            marker=dict(
                color=c_rojo,
                size=14,
                symbol="triangle-down",
            ),
            hovertemplate="Hora %{x}:00 — ANOMALIA<br>Valor: %{y:.2f} kWh<extra></extra>",
        ))
        # Lineas verticales en horas anomalas
        for ah in anomaly_hours:
            fig.add_vline(
                x=ah,
                line_color=c_rojo,
                line_dash="dash",
                line_width=1,
                opacity=0.5,
                annotation_text=f"H{ah}",
                annotation_font_color=c_rojo,
                annotation_font_size=10,
            )

    fig.update_layout(
        title=f"Generacion y consumo agregado — todos los proyectos — {REPORT_DATE.strftime('%d/%m/%Y')}",
        xaxis_title="Hora del dia",
        yaxis_title="kWh",
        xaxis=dict(tickmode="linear", tick0=0, dtick=1, range=[-0.5, 23.5]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
        margin=dict(l=0, r=0, t=50, b=0),
        height=380,
    )
    st.plotly_chart(fig, use_container_width=True)

    # Alertas de anomalias en texto
    if anomaly_hours:
        st.markdown(
            f"<div style='background:{c_rojo}18; border-left:4px solid {c_rojo}; "
            f"padding:12px 16px; border-radius:0 8px 8px 0; margin:8px 0;'>"
            f"<strong style='color:{c_rojo};'>Anomalias detectadas en horas: "
            f"{[f'{h:02d}:00' for h in anomaly_hours]}</strong><br/>"
            f"<small>Verifica si estos valores corresponden a datos reales "
            f"antes de confirmar el envio.</small>"
            f"</div>",
            unsafe_allow_html=True,
        )

    # Metricas de resumen
    st.markdown("")
    col_m1, col_m2, col_m3 = st.columns(3)
    with col_m1:
        st.metric("Generacion total del dia", f"{sum(gen_total):,.2f} kWh")
    with col_m2:
        st.metric("Consumo total del dia", f"{sum(con_total):,.3f} kWh")
    with col_m3:
        proyectos_incluidos = preview.get("projects_included", [])
        st.metric("Proyectos incluidos", len(proyectos_incluidos))

    st.divider()

    # ── PASO 3 — Confirmar y descargar ────────────────────────────────────────
    st.markdown("### Paso 3 — Confirmar y descargar")

    if anomaly_hours:
        confirmar_anomalia = st.checkbox(
            f"Confirmo que he revisado las anomalias en las horas "
            f"{anomaly_hours} y los datos son correctos.",
            value=False,
            key="confirmar_anomalia_xm",
        )
    else:
        confirmar_anomalia = True
        st.success("Sin anomalias detectadas. Listo para descargar.")

    col_dl, col_dl_info = st.columns([1, 3])
    with col_dl:
        descargar_btn = st.button(
            "Confirmar y descargar ZIP",
            type="primary",
            use_container_width=True,
            disabled=not confirmar_anomalia,
        )
    with col_dl_info:
        if anomaly_hours and not confirmar_anomalia:
            st.caption("Activa la casilla de confirmacion para habilitar la descarga.")

    if descargar_btn and confirmar_anomalia:
        with st.spinner("Preparando descarga..."):
            zip_bytes = download_xm_report(report_id)

        if zip_bytes:
            st.download_button(
                label="Descargar ZIP del reporte XM",
                data=zip_bytes,
                file_name=f"reporte_xm_{report_date_str}.zip",
                mime="application/zip",
                use_container_width=False,
            )
            st.session_state.process_step = 3
        else:
            # En modo MOCK no hay ZIP real — confirmacion visual
            st.markdown(
                f"<div style='background:{c_purpura}18; border-left:4px solid {c_purpura}; "
                f"padding:14px 18px; border-radius:0 8px 8px 0;'>"
                f"<strong style='color:{c_purpura};'>Reporte confirmado [MOCK]</strong><br/>"
                f"En produccion, aqui se descargaria el ZIP del reporte XM. "
                f"Proyectos incluidos: {', '.join(proyectos_incluidos)}."
                f"</div>",
                unsafe_allow_html=True,
            )
            st.session_state.process_step = 3
            st.balloons()
