"""
Pantalla 3 — Graficas horarias (analisis completo).
Vista dedicada para inspeccion profunda de curvas horarias.
Tabs:
  - Generacion:    Quoia vs Fusion Solar vs Medidor por proyecto
  - Consumo:       Consumo horario nocturno
  - Diferencias:   Barras de diferencia hora a hora
  - Multiproyecto: Generacion de todos los proyectos superpuesta
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, timedelta
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
from services.api import (
    get_projects,
    get_chart_data,
    STATUS_CONFIG,
    BRAND,
    CHART_COLORS,
    render_step_indicator,
)

st.set_page_config(page_title="Graficas — CGM", layout="wide")

REPORT_DATE = date.today() - timedelta(days=1)
report_date_str = str(REPORT_DATE)

MULTI_PALETTE = [
    BRAND["purpura_energico"],
    BRAND["warning_naranja"],
    BRAND["alerta_rojo"],
    "#38BDF8",
    "#4ADE80",
    "#F472B6",
    "#FACC15",
    "#FB923C",
    "#34D399",
    "#60A5FA",
]

# ── Sidebar ────────────────────────────────────────────────────────────────────
try:
    all_projects = get_projects(report_date_str)
except Exception as e:
    st.error(f"Error al cargar proyectos: {e}")
    st.stop()

project_ids = [p["project_id"] for p in all_projects]
project_names = {p["project_id"]: p["project_name"] for p in all_projects}

saved_id = st.session_state.get(
    "chart_project_id",
    st.session_state.get("selected_project_id", project_ids[0] if project_ids else None),
)
default_idx = project_ids.index(saved_id) if saved_id in project_ids else 0

with st.sidebar:
    st.markdown("### Graficas")
    selected_id = st.selectbox(
        "Proyecto",
        options=project_ids,
        format_func=lambda pid: project_names.get(pid, pid),
        index=default_idx,
        label_visibility="collapsed",
    )
    st.session_state.chart_project_id = selected_id
    st.divider()
    render_step_indicator(st.session_state.get("process_step", 1))
    st.divider()
    if st.button("Volver a Revision", use_container_width=True):
        st.session_state.selected_project_id = selected_id
        st.switch_page("pages/2_Revision_Proyecto.py")
    if st.button("Volver a Bandeja", use_container_width=True):
        st.switch_page("pages/1_Bandeja.py")

# ── Header ─────────────────────────────────────────────────────────────────────
proyecto_info = next((p for p in all_projects if p["project_id"] == selected_id), {})
status_key = proyecto_info.get("status", "AUTO_OK")
cfg = STATUS_CONFIG.get(status_key, {})

col_titulo, col_badge = st.columns([4, 1])
with col_titulo:
    profundo = BRAND["purpura_profundo"]
    st.markdown(
        f"<h2 style='color:{profundo}; margin-bottom:2px;'>"
        f"Graficas &mdash; {project_names.get(selected_id, selected_id)}</h2>"
        f"<p style='color:#888; margin-top:0;'>Reporte: {REPORT_DATE.strftime('%d/%m/%Y')}</p>",
        unsafe_allow_html=True,
    )
with col_badge:
    bg = cfg.get("color", "#ccc")
    fg = cfg.get("text_color", BRAND["avena"])
    st.markdown(
        f"<div style='text-align:center; padding:12px; border-radius:8px; "
        f"background:{bg}; color:{fg}; margin-top:8px;'>"
        f"<strong>{cfg.get('label', status_key)}</strong>"
        f"</div>",
        unsafe_allow_html=True,
    )

st.divider()

# ── Cargar datos ───────────────────────────────────────────────────────────────
try:
    chart = get_chart_data(selected_id, report_date_str)
except Exception as e:
    st.error(f"Error al cargar datos: {e}")
    st.stop()

horas = chart["hours"]
quoia = chart["quoia_kwh"]
fusion = chart["fusion_kwh"]
medidor = chart["meter_kwh"]
consumo = chart["consumption_kwh"]

# ── Tabs ───────────────────────────────────────────────────────────────────────
tab_gen, tab_con, tab_dif, tab_multi = st.tabs(
    ["Generacion", "Consumo", "Diferencias hora a hora", "Multi-proyecto"]
)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1: GENERACION
# ══════════════════════════════════════════════════════════════════════════════
with tab_gen:
    st.caption(
        f"Quoia total: **{sum(quoia):,.1f} kWh** &nbsp;|&nbsp; "
        f"Fusion total: **{sum(fusion):,.1f} kWh** &nbsp;|&nbsp; "
        f"Medidor total: **{sum(medidor):,.1f} kWh**"
    )

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=horas, y=medidor,
        name="Medidor (referencia)",
        mode="lines",
        line=dict(color=CHART_COLORS["medidor"], width=3, dash="dash"),
    ))
    fig.add_trace(go.Scatter(
        x=horas, y=quoia,
        name="Quoia Manager",
        mode="lines+markers",
        line=dict(color=CHART_COLORS["quoia"], width=2),
        marker=dict(size=4),
        fill="tozeroy",
        fillcolor=CHART_COLORS["quoia"] + "12",
    ))
    fig.add_trace(go.Scatter(
        x=horas, y=fusion,
        name="Fusion Solar",
        mode="lines+markers",
        line=dict(color=CHART_COLORS["fusion_solar"], width=2),
        marker=dict(size=4),
        fill="tozeroy",
        fillcolor=CHART_COLORS["fusion_solar"] + "12",
    ))

    diffs = [abs(q - f) for q, f in zip(quoia, fusion)]
    max_diff = max(diffs) if diffs else 0
    threshold = max_diff * 0.4 if max_diff > 0 else 0
    alert_h = [h for h, d in zip(horas, diffs) if d > threshold and d > 0]
    alert_v = [max(quoia[h], fusion[h]) * 1.05 for h in alert_h]

    if alert_h:
        fig.add_trace(go.Scatter(
            x=alert_h, y=alert_v,
            name="Divergencia alta",
            mode="markers",
            marker=dict(color=CHART_COLORS["anomalia"], size=12, symbol="triangle-up"),
        ))

    fig.update_layout(
        title="Curva de generacion horaria",
        xaxis_title="Hora del dia",
        yaxis_title="kWh",
        xaxis=dict(tickmode="linear", tick0=0, dtick=1, range=[-0.5, 23.5]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
        margin=dict(l=0, r=0, t=50, b=0),
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Diferencias totales del dia**")
    total_q = sum(quoia)
    total_f = sum(fusion)
    total_m = sum(medidor)
    col1, col2, col3 = st.columns(3)

    def diff_card(label, val, limite_pct=2.0):
        color = BRAND["alerta_rojo"] if abs(val) > limite_pct else BRAND["purpura_energico"]
        return (
            f"<div style='padding:10px; border-radius:8px; background:{color}18; "
            f"border-left:3px solid {color};'>"
            f"<small>{label}</small><br/>"
            f"<strong style='color:{color};'>{val:+.2f}%</strong>"
            f"</div>"
        )

    with col1:
        dif_qm = (total_q - total_m) / total_m * 100 if total_m > 0 else 0
        st.markdown(diff_card("Quoia vs Medidor", dif_qm), unsafe_allow_html=True)
    with col2:
        dif_fm = (total_f - total_m) / total_m * 100 if total_m > 0 else 0
        st.markdown(diff_card("Fusion vs Medidor", dif_fm), unsafe_allow_html=True)
    with col3:
        dif_qf = (total_q - total_f) / total_f * 100 if total_f > 0 else 0
        st.markdown(diff_card("Quoia vs Fusion", dif_qf, 1.0), unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2: CONSUMO
# ══════════════════════════════════════════════════════════════════════════════
with tab_con:
    st.caption(f"Consumo total del dia: **{sum(consumo):,.3f} kWh**")

    horas_dia = [h for h in horas if quoia[h] > 0 or fusion[h] > 0]

    fig_con = go.Figure()
    fig_con.add_trace(go.Scatter(
        x=horas, y=consumo,
        name="Consumo",
        mode="lines+markers",
        line=dict(color=CHART_COLORS["consumo"], width=2.5),
        marker=dict(size=5),
        fill="tozeroy",
        fillcolor=CHART_COLORS["consumo"] + "20",
    ))

    if horas_dia:
        fig_con.add_vrect(
            x0=min(horas_dia), x1=max(horas_dia),
            fillcolor=BRAND["amarillo_solar"] + "25",
            layer="below", line_width=0,
            annotation_text="Horas solares",
            annotation_position="top left",
            annotation_font_color="#999",
            annotation_font_size=10,
        )

    fig_con.update_layout(
        title="Consumo horario (kWh)",
        xaxis_title="Hora del dia",
        yaxis_title="kWh",
        xaxis=dict(tickmode="linear", tick0=0, dtick=1, range=[-0.5, 23.5]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
        margin=dict(l=0, r=0, t=50, b=0),
        height=350,
    )
    st.plotly_chart(fig_con, use_container_width=True)

    horas_noche = [h for h in horas if h not in horas_dia]
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Consumo total", f"{sum(consumo):,.3f} kWh")
    with col2:
        st.metric("Consumo nocturno", f"{sum(consumo[h] for h in horas_noche):,.3f} kWh")
    with col3:
        st.metric("Consumo en horas solares", f"{sum(consumo[h] for h in horas_dia):,.3f} kWh")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3: DIFERENCIAS HORA A HORA
# ══════════════════════════════════════════════════════════════════════════════
with tab_dif:
    st.caption(
        "Diferencia entre Quoia y Fusion Solar por hora. "
        "Barras rojas: horas con mayor divergencia relativa."
    )

    diffs_qf = [q - f for q, f in zip(quoia, fusion)]
    diffs_qm = [q - m for q, m in zip(quoia, medidor)]
    diffs_fm = [f - m for f, m in zip(fusion, medidor)]

    max_abs = max((abs(d) for d in diffs_qf), default=0)
    threshold_bar = max_abs * 0.4

    colors_bars = [
        BRAND["alerta_rojo"] if abs(d) > threshold_bar else BRAND["purpura_energico"]
        for d in diffs_qf
    ]

    fig_dif = make_subplots(
        rows=2, cols=1,
        subplot_titles=[
            "Diferencia Quoia - Fusion Solar por hora",
            "Diferencia Quoia - Medidor por hora",
        ],
        vertical_spacing=0.18,
    )

    fig_dif.add_trace(go.Bar(
        x=horas, y=diffs_qf,
        name="Quoia - Fusion",
        marker_color=colors_bars,
        hovertemplate="%{x}:00 &mdash; %{y:.3f} kWh<extra></extra>",
    ), row=1, col=1)

    fig_dif.add_trace(go.Bar(
        x=horas, y=diffs_qm,
        name="Quoia - Medidor",
        marker_color=BRAND["purpura_energico"] + "aa",
        hovertemplate="%{x}:00 &mdash; %{y:.3f} kWh<extra></extra>",
    ), row=2, col=1)

    fig_dif.add_hline(y=0, line_color="#ccc", line_width=1, row=1, col=1)
    fig_dif.add_hline(y=0, line_color="#ccc", line_width=1, row=2, col=1)

    fig_dif.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        margin=dict(l=0, r=0, t=50, b=0),
        height=500,
    )
    fig_dif.update_xaxes(tickmode="linear", tick0=0, dtick=1)
    st.plotly_chart(fig_dif, use_container_width=True)

    with st.expander("Ver tabla completa de diferencias"):
        df_dif = pd.DataFrame({
            "Hora": [f"{h:02d}:00" for h in horas],
            "Quoia kWh": [round(v, 2) for v in quoia],
            "Fusion kWh": [round(v, 2) for v in fusion],
            "Medidor kWh": [round(v, 2) for v in medidor],
            "Q - F": [round(d, 3) for d in diffs_qf],
            "Q - M": [round(d, 3) for d in diffs_qm],
            "F - M": [round(d, 3) for d in diffs_fm],
        })

        def color_cell(val):
            if pd.isna(val):
                return ""
            return (
                f"color:{BRAND['alerta_rojo']}; font-weight:700;"
                if abs(val) > threshold_bar
                else f"color:{BRAND['purpura_energico']};"
            )

        st.dataframe(
            df_dif.style.applymap(color_cell, subset=["Q - F", "Q - M", "F - M"]),
            use_container_width=True,
            height=500,
        )

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4: MULTI-PROYECTO
# ══════════════════════════════════════════════════════════════════════════════
with tab_multi:
    st.caption(
        "Generacion horaria de todos los proyectos superpuesta. "
        "Util para detectar comportamientos anomalos comparando plantas."
    )

    fig_multi = go.Figure()

    for i, pid in enumerate(project_ids):
        try:
            c_data = get_chart_data(pid, report_date_str)
        except Exception:
            continue
        color = MULTI_PALETTE[i % len(MULTI_PALETTE)]
        nombre = project_names.get(pid, pid)
        p_info = next((p for p in all_projects if p["project_id"] == pid), {})
        p_cfg = STATUS_CONFIG.get(p_info.get("status", "AUTO_OK"), {})

        fig_multi.add_trace(go.Scatter(
            x=c_data["hours"],
            y=c_data["quoia_kwh"],
            name=f"{nombre} {p_cfg.get('icon','')}",
            mode="lines",
            line=dict(color=color, width=2),
            fill="tozeroy",
            fillcolor=color + "10",
            hovertemplate=f"{nombre}<br>%{{x}}:00 — %{{y:.2f}} kWh<extra></extra>",
        ))

    fig_multi.update_layout(
        title="Generacion (Quoia) — todos los proyectos",
        xaxis_title="Hora del dia",
        yaxis_title="kWh",
        xaxis=dict(tickmode="linear", tick0=0, dtick=1, range=[-0.5, 23.5]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
        margin=dict(l=0, r=0, t=60, b=0),
        height=450,
    )
    st.plotly_chart(fig_multi, use_container_width=True)

    st.markdown("**Totales del dia por proyecto**")
    resumen_rows = []
    for pid in project_ids:
        try:
            c_data = get_chart_data(pid, report_date_str)
            p_info = next((p for p in all_projects if p["project_id"] == pid), {})
            resumen_rows.append({
                "Proyecto": project_names.get(pid, pid),
                "Estado": p_info.get("status", "N/D"),
                "Quoia kWh": round(sum(c_data["quoia_kwh"]), 2),
                "Fusion kWh": round(sum(c_data["fusion_kwh"]), 2),
                "Medidor kWh": round(sum(c_data["meter_kwh"]), 2),
                "Consumo kWh": round(sum(c_data["consumption_kwh"]), 3),
            })
        except Exception:
            continue

    st.dataframe(
        pd.DataFrame(resumen_rows),
        use_container_width=True,
        hide_index=True,
    )
