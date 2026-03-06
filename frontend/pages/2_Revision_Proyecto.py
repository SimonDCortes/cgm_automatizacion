"""
Pantalla 2 — Revision de proyecto.
Detalle operativo con 4 tabs:
  - Resumen:       metricas, recomendacion y acciones del operador
  - Graficas:      curvas horarias Quoia vs Fusion Solar vs Medidor
  - Tabla Horaria: 24 filas con datos y diferencias por hora
  - Datos Raw:     datos crudos del backend
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, timedelta
import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from services.api import (
    get_projects,
    get_project_status,
    get_chart_data,
    get_raw_data,
    approve_source,
    retry_fetch,
    mark_manual,
    STATUS_CONFIG,
    BRAND,
    CHART_COLORS,
    render_step_indicator,
)

st.set_page_config(page_title="Revision — CGM", layout="wide")

REPORT_DATE = date.today() - timedelta(days=1)
report_date_str = str(REPORT_DATE)

SOURCE_LABELS = {
    "quoia": "Quoia Manager",
    "fusion_solar": "Fusion Solar",
    "manual": "Carga Manual",
    "sheets": "Google Sheets",
}

# ── Sidebar ────────────────────────────────────────────────────────────────────
try:
    all_projects = get_projects(report_date_str)
except Exception as e:
    st.error(f"Error al cargar lista de proyectos: {e}")
    st.stop()

project_ids = [p["project_id"] for p in all_projects]
project_names = {p["project_id"]: p["project_name"] for p in all_projects}
saved_id = st.session_state.get("selected_project_id", project_ids[0] if project_ids else None)
default_idx = project_ids.index(saved_id) if saved_id in project_ids else 0

with st.sidebar:
    st.markdown("### Proyecto")
    selected_id = st.selectbox(
        "Proyecto",
        options=project_ids,
        format_func=lambda pid: project_names.get(pid, pid),
        index=default_idx,
        label_visibility="collapsed",
    )
    st.session_state.selected_project_id = selected_id
    st.divider()
    render_step_indicator(st.session_state.get("process_step", 1))
    st.divider()
    if st.button("Volver a Bandeja", use_container_width=True):
        st.switch_page("pages/1_Bandeja.py")

if not selected_id:
    st.info("Selecciona un proyecto desde la Bandeja o el menu lateral.")
    st.stop()

# ── Datos del proyecto ─────────────────────────────────────────────────────────
try:
    status = get_project_status(selected_id, report_date_str)
except Exception as e:
    st.error(f"Error al cargar estado del proyecto: {e}")
    st.stop()

cfg = STATUS_CONFIG.get(status["status"], {})
is_alert = status["status"] == "ALERT"
is_review = status.get("human_approval_required", False)

c_estado = cfg.get("color", "#ccc")
c_texto = cfg.get("text_color", BRAND["avena"])
c_rojo = BRAND["alerta_rojo"]
c_purpura = BRAND["purpura_energico"]
c_naranja = BRAND["warning_naranja"]
c_profundo = BRAND["purpura_profundo"]
c_avena = BRAND["avena"]

# ── Banner de alerta (siempre visible, encima de tabs) ─────────────────────────
if is_alert:
    st.markdown(
        f"<div style='background:{c_rojo}; color:{c_avena}; padding:14px 20px; "
        f"border-radius:8px; font-size:1.05em; font-weight:700; margin-bottom:14px;'>"
        f"{cfg.get('icon','')} ALERTA CRITICA &mdash; "
        f"Requiere atencion inmediata antes de generar el reporte XM."
        f"</div>",
        unsafe_allow_html=True,
    )
elif is_review:
    st.markdown(
        f"<div style='background:{c_naranja}; color:{c_avena}; padding:12px 20px; "
        f"border-radius:8px; font-weight:600; margin-bottom:14px;'>"
        f"{cfg.get('icon','')} Requiere revision y aprobacion del operador."
        f"</div>",
        unsafe_allow_html=True,
    )

# ── Header del proyecto (siempre visible) ──────────────────────────────────────
col_nombre, col_estado = st.columns([3, 1])
with col_nombre:
    st.markdown(
        f"<h2 style='color:{c_profundo}; margin-bottom:2px;'>"
        f"{status.get('project_name', selected_id)}</h2>"
        f"<p style='color:#888; margin-top:0;'>Reporte: {REPORT_DATE.strftime('%d/%m/%Y')}</p>",
        unsafe_allow_html=True,
    )
with col_estado:
    conf = status.get("confidence")
    conf_str = f"{conf * 100:.0f}%" if conf is not None else "N/D"
    st.markdown(
        f"<div style='text-align:center; padding:14px; border-radius:8px; "
        f"background:{c_estado}; color:{c_texto}; margin-top:6px;'>"
        f"<strong>{cfg.get('label', status['status'])}</strong><br/>"
        f"<small>Confianza: {conf_str}</small>"
        f"</div>",
        unsafe_allow_html=True,
    )

st.divider()

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_res, tab_graf, tab_hora, tab_raw = st.tabs(
    ["Resumen", "Graficas", "Tabla Horaria", "Datos Raw"]
)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1: RESUMEN
# ══════════════════════════════════════════════════════════════════════════════
with tab_res:
    m_total = status.get("meter_total", 0)
    i_total = status.get("inverters_total", 0)
    desv = status.get("deviation_pct", 0)
    limite = status.get("allowed_loss_pct", 2.0)
    excede = desv > limite

    st.markdown("#### Comparacion de fuentes")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Medidor (kWh)", f"{m_total:,.1f}")
    with col2:
        st.metric(
            "Inversores (kWh)",
            f"{i_total:,.1f}",
            delta=f"{i_total - m_total:+,.1f} vs medidor",
            delta_color="inverse",
        )
    with col3:
        st.metric(
            "Desviacion",
            f"{desv:.2f}%",
            delta=f"Limite: {limite:.1f}%",
            delta_color="inverse" if excede else "off",
        )

    barra_fill = min(desv / max(limite * 2, 0.01), 1.0) * 100
    barra_color = c_rojo if excede else c_purpura
    label_desv = "EXCEDE EL LIMITE" if excede else "Dentro del rango"
    st.markdown(
        f"<div style='background:#e0e0e0; border-radius:6px; height:22px; "
        f"margin:10px 0 4px 0; overflow:hidden;'>"
        f"<div style='width:{barra_fill:.1f}%; background:{barra_color}; height:100%; "
        f"display:flex; align-items:center; padding-left:10px; "
        f"color:white; font-size:0.78em; font-weight:700;'>"
        f"{desv:.2f}% &mdash; {label_desv}"
        f"</div></div>"
        f"<small style='color:#999;'>Limite permitido: {limite:.1f}%</small>",
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown("#### Recomendacion del sistema")

    rec = status.get("recommended_action", "Sin recomendacion.")
    st.markdown(
        f"<div style='background:{c_estado}18; border-left:4px solid {c_estado}; "
        f"padding:12px 16px; border-radius:0 8px 8px 0; margin-bottom:10px;'>"
        f"<strong>{rec}</strong></div>",
        unsafe_allow_html=True,
    )
    explicacion = status.get("explanation", "")
    if explicacion:
        with st.expander("Ver explicacion detallada"):
            st.write(explicacion)

    src_actual = status.get("source_used", "N/D")
    src_sugerida = status.get("suggested_source", "")
    col_src, col_sug = st.columns(2)
    with col_src:
        st.markdown(f"**Fuente actual:** `{SOURCE_LABELS.get(src_actual, src_actual)}`")
    with col_sug:
        if src_sugerida:
            st.markdown(f"**Fuente sugerida:** `{SOURCE_LABELS.get(src_sugerida, src_sugerida)}`")

    st.divider()
    st.markdown("#### Acciones del operador")

    nota = st.text_input(
        "Nota",
        placeholder="Observacion antes de actuar (opcional)...",
        key="nota_operador",
    )

    if "modo_cambio_fuente" not in st.session_state:
        st.session_state.modo_cambio_fuente = False

    col_a, col_b, col_c, col_d = st.columns(4)
    fuente_target = src_sugerida or src_actual

    with col_a:
        if st.button(
            f"Aprobar {SOURCE_LABELS.get(fuente_target, fuente_target)}",
            type="primary",
            use_container_width=True,
            disabled=not (is_review or is_alert),
        ):
            result = approve_source(selected_id, report_date_str, fuente_target, nota)
            if result.get("status") == "approved":
                st.success("Fuente aprobada. Proyecto listo para XM.")
            else:
                st.error("Error al registrar la aprobacion.")

    with col_b:
        if st.button("Cambiar fuente", use_container_width=True):
            st.session_state.modo_cambio_fuente = not st.session_state.modo_cambio_fuente

    with col_c:
        if st.button("Reintentar consulta", use_container_width=True):
            with st.spinner("Reintentando..."):
                result = retry_fetch(selected_id, report_date_str)
            if result.get("status") == "ok":
                nueva = result.get("new_source", "")
                st.success(f"Nueva fuente: {SOURCE_LABELS.get(nueva, nueva)}")
            else:
                st.warning(result.get("message", "Reintento completado."))

    with col_d:
        if st.button("Marcar manual", use_container_width=True):
            result = mark_manual(selected_id, report_date_str, nota)
            if result.get("status") == "marked_manual":
                st.session_state.selected_project_id = selected_id
                st.switch_page("pages/4_Carga_Manual.py")
            else:
                st.error("Error al marcar el proyecto.")

    if st.session_state.modo_cambio_fuente:
        st.markdown("---")
        st.markdown("**Nueva fuente:**")
        col_sel, col_conf, col_cancel = st.columns([2, 1, 1])
        with col_sel:
            nueva_fuente = st.selectbox(
                "Fuente",
                options=list(SOURCE_LABELS.keys()),
                format_func=lambda k: SOURCE_LABELS[k],
                label_visibility="collapsed",
            )
        with col_conf:
            if st.button("Confirmar", type="primary", use_container_width=True):
                result = approve_source(selected_id, report_date_str, nueva_fuente, nota)
                if result.get("status") == "approved":
                    st.success(f"Fuente cambiada a '{SOURCE_LABELS[nueva_fuente]}'.")
                    st.session_state.modo_cambio_fuente = False
                else:
                    st.error("Error al cambiar la fuente.")
        with col_cancel:
            if st.button("Cancelar", use_container_width=True):
                st.session_state.modo_cambio_fuente = False

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2: GRAFICAS
# ══════════════════════════════════════════════════════════════════════════════
with tab_graf:
    try:
        chart = get_chart_data(selected_id, report_date_str)
    except Exception as e:
        st.error(f"Error al cargar datos de grafica: {e}")
        st.stop()

    horas = chart["hours"]

    # Grafica 1: Generacion — Quoia vs Fusion Solar vs Medidor
    fig_gen = go.Figure()
    fig_gen.add_trace(go.Scatter(
        x=horas, y=chart["meter_kwh"],
        name="Medidor", mode="lines",
        line=dict(color=CHART_COLORS["medidor"], width=2.5, dash="dot"),
        fill=None,
    ))
    fig_gen.add_trace(go.Scatter(
        x=horas, y=chart["quoia_kwh"],
        name="Quoia", mode="lines",
        line=dict(color=CHART_COLORS["quoia"], width=2),
        fill="tozeroy",
        fillcolor=CHART_COLORS["quoia"] + "18",
    ))
    fig_gen.add_trace(go.Scatter(
        x=horas, y=chart["fusion_kwh"],
        name="Fusion Solar", mode="lines",
        line=dict(color=CHART_COLORS["fusion_solar"], width=2),
        fill="tozeroy",
        fillcolor=CHART_COLORS["fusion_solar"] + "18",
    ))

    # Marcar horas con mayor diferencia entre fuentes
    diffs = [abs(q - f) for q, f in zip(chart["quoia_kwh"], chart["fusion_kwh"])]
    threshold = max(diffs) * 0.5 if diffs else 0
    alert_hours = [h for h, d in zip(horas, diffs) if d > threshold and d > 0]
    alert_vals = [max(chart["quoia_kwh"][h], chart["fusion_kwh"][h]) for h in alert_hours]

    if alert_hours:
        fig_gen.add_trace(go.Scatter(
            x=alert_hours, y=alert_vals,
            name="Diferencia alta",
            mode="markers",
            marker=dict(color=CHART_COLORS["anomalia"], size=10, symbol="triangle-up"),
        ))

    fig_gen.update_layout(
        title="Generacion horaria — Quoia vs Fusion Solar vs Medidor",
        xaxis_title="Hora",
        yaxis_title="kWh",
        xaxis=dict(tickmode="linear", tick0=0, dtick=1),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=0, r=0, t=40, b=0),
        height=320,
    )
    st.plotly_chart(fig_gen, use_container_width=True)

    # Grafica 2: Consumo horario
    fig_con = go.Figure()
    fig_con.add_trace(go.Scatter(
        x=horas, y=chart["consumption_kwh"],
        name="Consumo",
        mode="lines",
        line=dict(color=CHART_COLORS["consumo"], width=2),
        fill="tozeroy",
        fillcolor=CHART_COLORS["consumo"] + "20",
    ))
    fig_con.update_layout(
        title="Consumo horario",
        xaxis_title="Hora",
        yaxis_title="kWh",
        xaxis=dict(tickmode="linear", tick0=0, dtick=1),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=40, b=0),
        height=200,
    )
    st.plotly_chart(fig_con, use_container_width=True)

    if st.button("Ver analisis completo en Graficas", use_container_width=False):
        st.session_state.chart_project_id = selected_id
        st.switch_page("pages/3_Graficas.py")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3: TABLA HORARIA
# ══════════════════════════════════════════════════════════════════════════════
with tab_hora:
    try:
        chart_h = get_chart_data(selected_id, report_date_str)
    except Exception as e:
        st.error(f"Error: {e}")
        st.stop()

    rows_hora = []
    for h in chart_h["hours"]:
        q = chart_h["quoia_kwh"][h]
        f = chart_h["fusion_kwh"][h]
        m = chart_h["meter_kwh"][h]
        c = chart_h["consumption_kwh"][h]
        dif_qf = ((q - f) / f * 100) if f > 0 else None
        dif_qm = ((q - m) / m * 100) if m > 0 else None
        rows_hora.append({
            "Hora": f"{h:02d}:00",
            "Quoia kWh": round(q, 2),
            "Fusion kWh": round(f, 2),
            "Medidor kWh": round(m, 2),
            "Consumo kWh": round(c, 3),
            "Dif Q-F %": round(dif_qf, 2) if dif_qf is not None else None,
            "Dif Q-M %": round(dif_qm, 2) if dif_qm is not None else None,
        })

    df_hora = pd.DataFrame(rows_hora)
    limite = status.get("allowed_loss_pct", 2.0)

    def color_dif(val):
        if val is None or pd.isna(val):
            return "color: #aaa;"
        if abs(val) > limite:
            return f"color: {BRAND['alerta_rojo']}; font-weight:700;"
        return f"color: {BRAND['purpura_energico']};"

    styled = (
        df_hora.style
        .applymap(color_dif, subset=["Dif Q-F %", "Dif Q-M %"])
        .format({
            "Quoia kWh": "{:.2f}",
            "Fusion kWh": "{:.2f}",
            "Medidor kWh": "{:.2f}",
            "Consumo kWh": "{:.3f}",
            "Dif Q-F %": lambda v: f"{v:.2f}%" if v is not None and not pd.isna(v) else "—",
            "Dif Q-M %": lambda v: f"{v:.2f}%" if v is not None and not pd.isna(v) else "—",
        })
    )

    st.caption(f"Limite de desviacion permitido: {limite:.1f}% — celdas en rojo indican exceso.")
    st.dataframe(styled, use_container_width=True, height=600)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4: DATOS RAW
# ══════════════════════════════════════════════════════════════════════════════
with tab_raw:
    try:
        raw = get_raw_data(selected_id, report_date_str)
    except Exception as e:
        st.error(f"Error al cargar datos raw: {e}")
        st.stop()

    src_raw = raw.get("source", "N/D")
    st.caption(
        f"Fuente: `{SOURCE_LABELS.get(src_raw, src_raw)}` &nbsp;|&nbsp; "
        f"Proyecto: `{selected_id}` &nbsp;|&nbsp; "
        f"Fecha: `{raw.get('date', report_date_str)}`"
    )

    df_raw = pd.DataFrame(raw.get("rows", []))
    if not df_raw.empty:
        st.dataframe(df_raw, use_container_width=True, height=600)
    else:
        st.info("Sin datos raw disponibles para este proyecto.")
