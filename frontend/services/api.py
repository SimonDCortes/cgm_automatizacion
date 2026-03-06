"""
CGM Automatizacion — Capa de servicio frontend.

Todos los contratos con backend estan definidos aqui.
Cada funcion esta marcada con [MOCK] mientras el backend no este disponible.

Para activar el backend real: cambiar MOCK_MODE = False
y asegurarse de que BASE_URL apunte al servidor local.
"""
import math
import random
from typing import Optional

import requests

# ── Configuracion ──────────────────────────────────────────────────────────────
BASE_URL = "http://localhost:8000"

# [MOCK] Cambiar a False cuando el backend este disponible
MOCK_MODE = True

# ── Paleta de marca CGM ────────────────────────────────────────────────────────
BRAND = {
    "purpura_energico": "#915BD8",
    "avena":            "#FDFAF7",
    "purpura_profundo": "#2C2039",
    "amarillo_solar":   "#F6FF72",
    # Colores funcionales sin equivalente en marca (senales criticas de operacion)
    "alerta_rojo":      "#E04040",
    "warning_naranja":  "#E8920A",
}

# ── Paleta visual de estados ───────────────────────────────────────────────────
# Usado por todas las paginas para mantener consistencia visual.
# Regla: usar marca donde sea posible; conservar rojo/naranja solo para estados criticos.
STATUS_CONFIG: dict[str, dict] = {
    "AUTO_OK": {
        "color": BRAND["amarillo_solar"],   # Amarillo Solar — positivo, solar
        "text_color": BRAND["purpura_profundo"],
        "icon": "[OK]",
        "label": "Auto OK",
    },
    "AUTO_RECOVERED": {
        "color": BRAND["purpura_energico"], # Purpura Energico — resolucion exitosa de marca
        "text_color": BRAND["avena"],
        "icon": "[REC]",
        "label": "Auto Recuperado",
    },
    "REQUIERE_REVISION_HUMANA": {
        "color": BRAND["warning_naranja"],  # Naranja funcional — advertencia estandar
        "text_color": BRAND["avena"],
        "icon": "[REV]",
        "label": "Requiere Revision",
    },
    "MANUAL_REQUIRED": {
        "color": BRAND["purpura_profundo"], # Purpura Profundo — pendiente de accion manual
        "text_color": BRAND["avena"],
        "icon": "[MAN]",
        "label": "Manual Requerido",
    },
    "ALERT": {
        "color": BRAND["alerta_rojo"],      # Rojo funcional — senal critica operativa
        "text_color": BRAND["avena"],
        "icon": "[!!!]",
        "label": "Alerta",
    },
}


# ── Colores para graficas Plotly (visibles sobre fondo Avena #FDFAF7) ─────────
CHART_COLORS = {
    "medidor":      BRAND["purpura_profundo"],  # #2C2039 — referencia de verdad
    "quoia":        BRAND["purpura_energico"],  # #915BD8 — fuente Quoia
    "fusion_solar": BRAND["warning_naranja"],   # #E8920A — fuente Fusion Solar
    "consumo":      BRAND["alerta_rojo"],       # #E04040 — consumo nocturno
    "anomalia":     BRAND["alerta_rojo"],       # #E04040 — marcadores de pico
    "generacion":   BRAND["purpura_energico"],  # #915BD8 — generacion agregada
}

# ── Indicador de proceso diario ────────────────────────────────────────────────
PROCESS_STEPS = ["Procesar", "Revisar", "Confirmar", "Subir"]


def render_step_indicator(current_step: int = 0) -> None:
    """
    Renderiza el indicador de pasos del proceso diario en el sidebar.
    Llamar dentro de un bloque `with st.sidebar:`.

    Pasos:
      0 = Procesar  — proceso no iniciado
      1 = Revisar   — proyectos en revision
      2 = Confirmar — reporte XM pendiente de confirmar
      3 = Subir     — completado
    """
    import streamlit as st

    st.markdown(
        "<small style='color:#888; font-weight:700; letter-spacing:0.05em; "
        "text-transform:uppercase;'>Proceso del dia</small>",
        unsafe_allow_html=True,
    )
    for i, step_name in enumerate(PROCESS_STEPS):
        done = i < current_step
        active = i == current_step

        if done:
            dot_bg, dot_fg = BRAND["amarillo_solar"], BRAND["purpura_profundo"]
            icon, label_color, weight = "✓", "#888", "400"
        elif active:
            dot_bg, dot_fg = BRAND["purpura_energico"], BRAND["avena"]
            icon, label_color, weight = str(i + 1), BRAND["purpura_energico"], "700"
        else:
            dot_bg, dot_fg = "#ddd", "#aaa"
            icon, label_color, weight = str(i + 1), "#bbb", "400"

        connector_bg = BRAND["amarillo_solar"] if done else "#e0e0e0"
        connector = (
            f"<div style='margin-left:9px; width:2px; height:8px; background:{connector_bg};'></div>"
            if i < len(PROCESS_STEPS) - 1
            else ""
        )
        st.markdown(
            f"<div style='display:flex; align-items:center; gap:8px; margin:2px 0;'>"
            f"<div style='width:20px; height:20px; border-radius:50%; background:{dot_bg}; "
            f"flex-shrink:0; display:flex; align-items:center; justify-content:center; "
            f"font-size:9px; font-weight:700; color:{dot_fg};'>{icon}</div>"
            f"<span style='font-size:11px; color:{label_color}; font-weight:{weight};'>"
            f"{step_name}</span></div>{connector}",
            unsafe_allow_html=True,
        )


# ── Datos mock ─────────────────────────────────────────────────────────────────

def _mock_projects(report_date: str) -> list[dict]:
    """Datos simulados de proyectos. Reemplazar con GET /projects."""
    return [
        {
            "project_id": "proj_sol_001",
            "project_name": "Solar Caribe Norte",
            "date": report_date,
            "status": "AUTO_OK",
            "source_used": "quoia",
            "inverters_total": 4521.3,
            "meter_total": 4498.7,
            "deviation_pct": 0.50,
            "allowed_loss_pct": 2.0,
            "xm_ready": True,
            "human_approval_required": False,
            "confidence": 0.97,
            "recommended_action": "Datos consistentes. Listo para reporte XM.",
        },
        {
            "project_id": "proj_sol_002",
            "project_name": "Solar Llanos Centro",
            "date": report_date,
            "status": "REQUIERE_REVISION_HUMANA",
            "source_used": "quoia",
            "inverters_total": 3102.8,
            "meter_total": 3045.1,
            "deviation_pct": 1.86,
            "allowed_loss_pct": 2.0,
            "xm_ready": False,
            "human_approval_required": True,
            "confidence": 0.71,
            "recommended_action": "Cambiar fuente a Fusion Solar para reducir desviacion.",
        },
        {
            "project_id": "proj_sol_003",
            "project_name": "Solar Eje Cafetero",
            "date": report_date,
            "status": "ALERT",
            "source_used": "fusion_solar",
            "inverters_total": 1890.0,
            "meter_total": 1654.2,
            "deviation_pct": 12.45,
            "allowed_loss_pct": 2.0,
            "xm_ready": False,
            "human_approval_required": True,
            "confidence": 0.23,
            "recommended_action": (
                "Desviacion critica. Verificar medidor o inversores. "
                "Carga manual recomendada."
            ),
        },
        {
            "project_id": "proj_sol_004",
            "project_name": "Solar Sabana Sur",
            "date": report_date,
            "status": "AUTO_RECOVERED",
            "source_used": "fusion_solar",
            "inverters_total": 2340.5,
            "meter_total": 2318.9,
            "deviation_pct": 0.93,
            "allowed_loss_pct": 2.0,
            "xm_ready": True,
            "human_approval_required": False,
            "confidence": 0.88,
            "recommended_action": (
                "Fuente cambiada automaticamente a Fusion Solar. Datos aceptables."
            ),
        },
    ]


def _mock_status(project_id: str, report_date: str) -> dict:
    """Datos simulados de estado detallado. Reemplazar con GET /status/{id}."""
    projects = {p["project_id"]: p for p in _mock_projects(report_date)}
    p = projects.get(project_id, {})
    return {
        **p,
        "suggested_source": "fusion_solar",
        "explanation": (
            "La diferencia entre el medidor y los inversores supera el umbral "
            "permitido usando la fuente actual. Fusion Solar muestra mayor "
            "consistencia con el medidor en las horas de mayor generacion (10h-15h)."
        ),
    }


def _solar_curve(hours: list[int], scale: float, noise: float = 0.02, seed: int = 0) -> list[float]:
    """Genera una curva solar simulada para mock de graficas."""
    rng = random.Random(seed)
    result = []
    for h in hours:
        if 6 <= h <= 18:
            v = scale * math.sin(math.pi * (h - 6) / 12)
            v *= 1 + rng.uniform(-noise, noise)
        else:
            v = 0.0
        result.append(round(max(v, 0.0), 2))
    return result


def _mock_chart(project_id: str, report_date: str) -> dict:
    """Datos simulados de curvas horarias. Reemplazar con GET /chart/{id}."""
    seed = abs(hash(project_id)) % 10000
    hours = list(range(24))
    rng = random.Random(seed)
    quoia = _solar_curve(hours, scale=180, noise=0.02, seed=seed)
    fusion = _solar_curve(hours, scale=178, noise=0.015, seed=seed + 1)
    meter = _solar_curve(hours, scale=177, noise=0.01, seed=seed + 2)
    consumption = [
        round(rng.uniform(1.5, 4.0) if h > 5 else 0.3, 2) for h in hours
    ]
    return {
        "project_id": project_id,
        "date": report_date,
        "hours": hours,
        "quoia_kwh": quoia,
        "fusion_kwh": fusion,
        "meter_kwh": meter,
        "consumption_kwh": consumption,
    }


def _mock_xm_preview(report_id: str, report_date: str) -> dict:
    """Datos simulados de preview agregado pre-envio. Reemplazar con GET /reports/xm/preview/{id}."""
    hours = list(range(24))
    total_gen = []
    rng = random.Random(42)
    for h in hours:
        if 6 <= h <= 18:
            v = 4 * 180 * math.sin(math.pi * (h - 6) / 12) * rng.uniform(0.97, 1.03)
        else:
            v = 0.0
        total_gen.append(round(max(v, 0.0), 2))

    # Inyectar anomalia en hora 14 para que el operador la detecte visualmente
    total_gen[14] = round(total_gen[14] * 0.45, 2)

    total_con = [
        round(rng.uniform(6.0, 14.0) if h > 5 else 1.2, 2) for h in hours
    ]
    return {
        "report_id": report_id,
        "date": report_date,
        "hours": hours,
        "total_generation_kwh": total_gen,
        "total_consumption_kwh": total_con,
        "projects_included": ["proj_sol_001", "proj_sol_004"],
        "anomaly_hours": [14],
    }


def _mock_history(report_date: str) -> list[dict]:
    """Datos simulados de historial de decisiones. Reemplazar con GET /history."""
    return [
        {
            "project_id": "proj_sol_002",
            "project_name": "Solar Llanos Centro",
            "date": report_date,
            "recommended_action": "Cambiar fuente a Fusion Solar.",
            "human_decision": "approve_source",
            "approved_source": "fusion_solar",
            "note": "Fusion Solar consistente con medidor en horas pico.",
            "operator": "operador_1",
            "timestamp": f"{report_date}T09:32:00",
        },
        {
            "project_id": "proj_sol_003",
            "project_name": "Solar Eje Cafetero",
            "date": report_date,
            "recommended_action": "Carga manual recomendada.",
            "human_decision": "mark_manual",
            "approved_source": None,
            "note": "Se identifico falla en inversor 3. Datos manuales cargados.",
            "operator": "operador_1",
            "timestamp": f"{report_date}T10:15:00",
        },
    ]


# ── Funciones de API ───────────────────────────────────────────────────────────

def get_projects(report_date: str) -> list[dict]:
    """
    GET /projects
    [MOCK] Retorna todos los proyectos para la fecha dada.
    """
    if MOCK_MODE:
        return _mock_projects(report_date)
    resp = requests.get(f"{BASE_URL}/projects", params={"date": report_date}, timeout=10)
    resp.raise_for_status()
    return resp.json()


def get_projects_pending_review(report_date: str) -> list[dict]:
    """
    GET /projects/pending-review?date=YYYY-MM-DD
    [MOCK] Retorna proyectos que requieren aprobacion humana.
    """
    if MOCK_MODE:
        return [p for p in _mock_projects(report_date) if p["human_approval_required"]]
    resp = requests.get(
        f"{BASE_URL}/projects/pending-review", params={"date": report_date}, timeout=10
    )
    resp.raise_for_status()
    return resp.json()


def get_project_status(project_id: str, report_date: str) -> dict:
    """
    GET /status/{project_id}?date=YYYY-MM-DD
    [MOCK] Retorna estado detallado de un proyecto.
    """
    if MOCK_MODE:
        return _mock_status(project_id, report_date)
    resp = requests.get(
        f"{BASE_URL}/status/{project_id}", params={"date": report_date}, timeout=10
    )
    resp.raise_for_status()
    return resp.json()


def get_chart_data(project_id: str, report_date: str) -> dict:
    """
    GET /chart/{project_id}?date=YYYY-MM-DD
    [MOCK] Retorna curvas horarias de un proyecto.
    """
    if MOCK_MODE:
        return _mock_chart(project_id, report_date)
    resp = requests.get(
        f"{BASE_URL}/chart/{project_id}", params={"date": report_date}, timeout=10
    )
    resp.raise_for_status()
    return resp.json()


def get_raw_data(project_id: str, report_date: str) -> dict:
    """
    GET /projects/{project_id}/raw-data?date=YYYY-MM-DD
    [MOCK] Retorna datos crudos hora a hora de un proyecto.
    """
    if MOCK_MODE:
        chart = _mock_chart(project_id, report_date)
        rows = [
            {"hour": h, "generation_kwh": g, "consumption_kwh": c}
            for h, g, c in zip(
                chart["hours"], chart["quoia_kwh"], chart["consumption_kwh"]
            )
        ]
        return {
            "project_id": project_id,
            "date": report_date,
            "source": "quoia",
            "rows": rows,
        }
    resp = requests.get(
        f"{BASE_URL}/projects/{project_id}/raw-data",
        params={"date": report_date},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def run_daily(report_date: str) -> dict:
    """
    POST /run/daily?date=YYYY-MM-DD
    [MOCK] Inicia el proceso automatico del dia.
    """
    if MOCK_MODE:
        return {
            "status": "started",
            "date": report_date,
            "message": "Proceso iniciado [MOCK]",
        }
    resp = requests.post(
        f"{BASE_URL}/run/daily", params={"date": report_date}, timeout=30
    )
    resp.raise_for_status()
    return resp.json()


def retry_fetch(project_id: str, report_date: str) -> dict:
    """
    POST /projects/{project_id}/retry-fetch?date=YYYY-MM-DD
    [MOCK] Reintenta la consulta de datos para un proyecto.
    """
    if MOCK_MODE:
        return {
            "status": "ok",
            "new_source": "fusion_solar",
            "message": "Reintento exitoso [MOCK]",
        }
    resp = requests.post(
        f"{BASE_URL}/projects/{project_id}/retry-fetch",
        params={"date": report_date},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def approve_source(
    project_id: str,
    report_date: str,
    approved_source: str,
    note: str = "",
) -> dict:
    """
    POST /projects/{project_id}/approve-source
    [MOCK] Aprueba la fuente de datos para un proyecto.
    """
    if MOCK_MODE:
        return {"status": "approved", "project_id": project_id}
    resp = requests.post(
        f"{BASE_URL}/projects/{project_id}/approve-source",
        json={"date": report_date, "approved_source": approved_source, "note": note},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def mark_manual(project_id: str, report_date: str, note: str = "") -> dict:
    """
    POST /projects/{project_id}/mark-manual
    [MOCK] Marca un proyecto para carga manual de datos.
    """
    if MOCK_MODE:
        return {"status": "marked_manual", "project_id": project_id}
    resp = requests.post(
        f"{BASE_URL}/projects/{project_id}/mark-manual",
        json={"date": report_date, "note": note},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def manual_upload(file_bytes: bytes, filename: str) -> dict:
    """
    POST /manual-upload
    [MOCK] Envia archivo de datos manuales al backend.
    """
    if MOCK_MODE:
        return {
            "status": "ok",
            "rows_accepted": 24,
            "errors": [],
            "warnings": ["Horas 2 y 3 con valores en cero — verificar si es correcto."],
        }
    resp = requests.post(
        f"{BASE_URL}/manual-upload",
        files={"file": (filename, file_bytes)},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def generate_xm_report(report_date: str) -> dict:
    """
    POST /reports/xm/generate?date=YYYY-MM-DD
    [MOCK] Genera el reporte XM para la fecha dada.
    """
    if MOCK_MODE:
        return {
            "report_id": "mock-report-uuid-001",
            "status": "ready",
            "projects_included": 2,
        }
    resp = requests.post(
        f"{BASE_URL}/reports/xm/generate", params={"date": report_date}, timeout=60
    )
    resp.raise_for_status()
    return resp.json()


def get_xm_preview(report_id: str, report_date: str) -> dict:
    """
    GET /reports/xm/preview/{report_id}
    [MOCK] Retorna la curva agregada pre-envio para verificacion visual.
    DEPENDENCIA BACKEND: endpoint pendiente de implementacion.
    """
    if MOCK_MODE:
        return _mock_xm_preview(report_id, report_date)
    resp = requests.get(
        f"{BASE_URL}/reports/xm/preview/{report_id}", timeout=10
    )
    resp.raise_for_status()
    return resp.json()


def download_xm_report(report_id: str) -> Optional[bytes]:
    """
    GET /reports/xm/download/{report_id}
    [MOCK] Descarga el ZIP del reporte XM. Retorna None en modo mock.
    """
    if MOCK_MODE:
        return None  # Sin ZIP real disponible en mock
    resp = requests.get(
        f"{BASE_URL}/reports/xm/download/{report_id}", timeout=60
    )
    resp.raise_for_status()
    return resp.content


def get_history(report_date: str) -> list[dict]:
    """
    GET /history?date=YYYY-MM-DD
    [MOCK] Retorna historial de decisiones del operador.
    DEPENDENCIA BACKEND: endpoint pendiente de definicion en contrato.
    """
    if MOCK_MODE:
        return _mock_history(report_date)
    resp = requests.get(
        f"{BASE_URL}/history", params={"date": report_date}, timeout=10
    )
    resp.raise_for_status()
    return resp.json()
