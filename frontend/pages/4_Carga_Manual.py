"""
Pantalla 4 — Carga manual de datos.
Permite subir Excel o CSV, valida estructura y contenido,
muestra preview con errores y advertencias, y envia al backend.

Flujo:
  1. Operador sube archivo CSV o Excel
  2. parse_file() valida inmediatamente sin recargar pagina
  3. Errores bloqueantes → no se puede enviar
  4. Advertencias → se muestran pero el operador puede enviar
  5. Preview del DataFrame antes de confirmar
  6. Envio al backend → POST /manual-upload
  7. Respuesta del backend mostrada (errores y advertencias del servidor)
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from datetime import date, timedelta
import streamlit as st
import pandas as pd
from services.api import (
    get_projects,
    manual_upload,
    BRAND,
    render_step_indicator,
)
from utils.file_parser import parse_file, generate_template_csv, REQUIRED_COLUMNS

st.set_page_config(page_title="Carga Manual — CGM", layout="wide")

REPORT_DATE = date.today() - timedelta(days=1)
report_date_str = str(REPORT_DATE)

c_purpura = BRAND["purpura_energico"]
c_naranja = BRAND["warning_naranja"]
c_rojo = BRAND["alerta_rojo"]
c_profundo = BRAND["purpura_profundo"]
c_avena = BRAND["avena"]
c_amarillo = BRAND["amarillo_solar"]

# ── Sidebar ────────────────────────────────────────────────────────────────────
try:
    all_projects = get_projects(report_date_str)
    known_ids = [p["project_id"] for p in all_projects]
    project_names = {p["project_id"]: p["project_name"] for p in all_projects}
except Exception:
    all_projects = []
    known_ids = []
    project_names = {}

with st.sidebar:
    st.markdown("### Carga Manual")

    # Contexto: si viene desde Revision de un proyecto especifico
    proyecto_contexto = st.session_state.get("selected_project_id")
    if proyecto_contexto and proyecto_contexto in project_names:
        nombre_ctx = project_names[proyecto_contexto]
        st.markdown(
            f"<div style='background:{c_purpura}18; border-left:3px solid {c_purpura}; "
            f"padding:8px 12px; border-radius:0 6px 6px 0; font-size:0.85em;'>"
            f"Cargando datos para:<br/><strong>{nombre_ctx}</strong></div>",
            unsafe_allow_html=True,
        )
        st.markdown("")

    st.divider()
    render_step_indicator(st.session_state.get("process_step", 1))
    st.divider()
    if st.button("Volver a Revision", use_container_width=True):
        st.switch_page("pages/2_Revision_Proyecto.py")
    if st.button("Ir a Bandeja", use_container_width=True):
        st.switch_page("pages/1_Bandeja.py")

# ── Header ─────────────────────────────────────────────────────────────────────
st.markdown(
    f"<h2 style='color:{c_profundo}; margin-bottom:2px;'>Carga manual de datos</h2>"
    f"<p style='color:#888; margin-top:0;'>Fecha de reporte: "
    f"<strong>{REPORT_DATE.strftime('%d/%m/%Y')}</strong></p>",
    unsafe_allow_html=True,
)

# ── Especificacion del formato ─────────────────────────────────────────────────
with st.expander("Ver formato requerido del archivo", expanded=False):
    col_esp, col_dl = st.columns([3, 1])
    with col_esp:
        st.markdown("**Columnas obligatorias:**")
        spec_rows = [
            ("project_id", "str", "ID del proyecto en el sistema", "proj_sol_001"),
            ("date", "str", "Fecha en formato YYYY-MM-DD", "2026-03-05"),
            ("hour", "int", "Hora del dia: 0 a 23", "14"),
            ("generation_kwh", "float", "Generacion en kWh (>= 0)", "45.32"),
            ("consumption_kwh", "float", "Consumo en kWh (>= 0)", "1.85"),
        ]
        df_spec = pd.DataFrame(spec_rows, columns=["Columna", "Tipo", "Descripcion", "Ejemplo"])
        st.dataframe(df_spec, use_container_width=True, hide_index=True)
        st.caption(
            "El archivo debe tener exactamente una fecha. "
            "Si hay multiples proyectos, incluirlos en el mismo archivo con su project_id."
        )
    with col_dl:
        st.markdown("**Descargar plantilla:**")
        template_bytes = generate_template_csv()
        st.download_button(
            label="Descargar CSV plantilla",
            data=template_bytes,
            file_name=f"plantilla_carga_{report_date_str}.csv",
            mime="text/csv",
            use_container_width=True,
        )

st.divider()

# ── Uploader ───────────────────────────────────────────────────────────────────
st.markdown("#### Subir archivo")

uploaded_file = st.file_uploader(
    "Seleccionar archivo CSV o Excel",
    type=["csv", "xlsx", "xls"],
    help="El archivo debe contener las columnas: " + ", ".join(sorted(REQUIRED_COLUMNS)),
    label_visibility="collapsed",
)

if uploaded_file is None:
    st.info(
        "Sube un archivo CSV o Excel con los datos de generacion y consumo. "
        "Usa la plantilla de arriba si necesitas el formato exacto."
    )
    st.stop()

# ── Parsear y validar inmediatamente ──────────────────────────────────────────
file_bytes = uploaded_file.read()
result = parse_file(
    file_bytes=file_bytes,
    filename=uploaded_file.name,
    report_date=report_date_str,
    known_project_ids=known_ids if known_ids else None,
)

st.divider()

# ── Mostrar errores ────────────────────────────────────────────────────────────
if result.errors:
    st.markdown(
        f"<div style='background:{c_rojo}18; border-left:4px solid {c_rojo}; "
        f"padding:14px 18px; border-radius:0 8px 8px 0; margin-bottom:12px;'>"
        f"<strong style='color:{c_rojo};'>Errores que bloquean el envio "
        f"({len(result.errors)})</strong></div>",
        unsafe_allow_html=True,
    )
    for err in result.errors:
        st.error(err)

# ── Mostrar advertencias ───────────────────────────────────────────────────────
if result.warnings:
    st.markdown(
        f"<div style='background:{c_naranja}18; border-left:4px solid {c_naranja}; "
        f"padding:14px 18px; border-radius:0 8px 8px 0; margin-bottom:12px;'>"
        f"<strong style='color:{c_naranja};'>Advertencias — revisar antes de enviar "
        f"({len(result.warnings)})</strong></div>",
        unsafe_allow_html=True,
    )
    for warn in result.warnings:
        st.warning(warn)

# Si no hay nada que mostrar y esta ok
if result.ok and not result.warnings:
    st.success("Archivo validado correctamente. Sin errores ni advertencias.")

# ── Preview del DataFrame ──────────────────────────────────────────────────────
if result.df is not None:
    st.markdown("#### Vista previa del archivo")

    df_preview = result.df.copy()
    n_rows = len(df_preview)
    n_projects = df_preview["project_id"].nunique() if "project_id" in df_preview.columns else 0

    col_m1, col_m2, col_m3, col_m4 = st.columns(4)
    with col_m1:
        st.metric("Filas totales", n_rows)
    with col_m2:
        st.metric("Proyectos", n_projects)
    with col_m3:
        if "generation_kwh" in df_preview.columns:
            st.metric("Generacion total", f"{df_preview['generation_kwh'].sum():,.2f} kWh")
    with col_m4:
        if "consumption_kwh" in df_preview.columns:
            st.metric("Consumo total", f"{df_preview['consumption_kwh'].sum():,.3f} kWh")

    st.markdown("")

    # Estilo condicional: marcar horas fuera de rango si quedaron (warnings)
    def highlight_row(row):
        styles = [""] * len(row)
        if "hour" in row.index:
            h = row["hour"]
            if not (0 <= int(h) <= 23):
                return [f"background-color:{c_rojo}30"] * len(row)
        if "generation_kwh" in row.index and "hour" in row.index:
            if 6 <= int(row["hour"]) <= 18 and float(row["generation_kwh"]) == 0:
                styles[list(row.index).index("generation_kwh")] = (
                    f"color:{c_naranja}; font-weight:700;"
                )
        return styles

    try:
        styled_preview = df_preview.style.apply(highlight_row, axis=1)
        st.dataframe(styled_preview, use_container_width=True, height=420)
    except Exception:
        st.dataframe(df_preview, use_container_width=True, height=420)

    st.caption(
        "Celdas en naranja: generacion en cero durante horas solares. "
        "Filas en rojo: horas fuera de rango."
    )

# ── Boton de envio ─────────────────────────────────────────────────────────────
st.divider()

if not result.ok:
    st.markdown(
        f"<div style='background:{c_rojo}12; border:1px solid {c_rojo}40; "
        f"border-radius:8px; padding:12px 16px; color:{c_rojo}; font-weight:600;'>"
        f"Corrige los errores antes de poder enviar el archivo."
        f"</div>",
        unsafe_allow_html=True,
    )
else:
    # Si hay advertencias, pedir confirmacion explicita
    if result.warnings:
        confirmar = st.checkbox(
            "Confirmo que he revisado las advertencias y quiero enviar el archivo.",
            value=False,
            key="confirmar_advertencias",
        )
    else:
        confirmar = True

    nota_envio = st.text_input(
        "Nota del operador (opcional)",
        placeholder="Motivo de la carga manual, observaciones...",
        key="nota_carga_manual",
    )

    col_btn, col_info = st.columns([1, 3])
    with col_btn:
        enviar = st.button(
            "Enviar al backend",
            type="primary",
            use_container_width=True,
            disabled=not confirmar,
        )
    with col_info:
        if result.warnings and not confirmar:
            st.caption("Activa la casilla de confirmacion para habilitar el envio.")

    if enviar:
        with st.spinner("Enviando archivo al backend..."):
            try:
                backend_result = manual_upload(file_bytes, uploaded_file.name)
            except Exception as exc:
                st.error(f"Error de conexion con el backend: {exc}")
                st.stop()

        # Mostrar respuesta del backend
        if backend_result.get("status") == "ok":
            st.success(
                f"Archivo enviado correctamente. "
                f"Filas aceptadas: **{backend_result.get('rows_accepted', '?')}**"
            )
            # Advertencias del servidor
            server_warnings = backend_result.get("warnings", [])
            for w in server_warnings:
                st.warning(f"[Backend] {w}")
            # Errores del servidor
            server_errors = backend_result.get("errors", [])
            for e in server_errors:
                st.error(f"[Backend] {e}")

            st.markdown(
                f"<div style='background:{c_purpura}12; border-left:3px solid {c_purpura}; "
                f"padding:10px 14px; border-radius:0 6px 6px 0; margin-top:12px;'>"
                f"Datos cargados. Vuelve a <strong>Revision de Proyecto</strong> "
                f"para confirmar el estado del proyecto."
                f"</div>",
                unsafe_allow_html=True,
            )
            if st.button("Ir a Revision de Proyecto"):
                st.switch_page("pages/2_Revision_Proyecto.py")
        else:
            st.error(
                f"El backend rechazo el archivo. "
                f"Errores: {backend_result.get('errors', ['Sin detalle.'])}"
            )
