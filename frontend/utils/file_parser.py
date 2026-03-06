"""
CGM Automatizacion — Parser y validador de archivos de carga manual.

Soporta CSV y Excel (.xlsx / .xls).
Formato esperado: project_id, date, hour, generation_kwh, consumption_kwh

Reglas de validacion:
  ERRORES (bloquean el envio):
    - Columnas requeridas ausentes
    - Valores no numericos en generation_kwh / consumption_kwh
    - Horas fuera del rango 0-23
    - Multiples fechas distintas en el mismo archivo

  ADVERTENCIAS (no bloquean, deben mostrarse al operador):
    - Fecha del archivo no coincide con la fecha de reporte esperada
    - Horas faltantes por proyecto (no se tienen las 24)
    - Filas duplicadas (mismo project_id + date + hour)
    - project_id no reconocido (si se pasa lista de proyectos validos)
    - Valores en cero en horas solares (6h-18h)
"""
from __future__ import annotations

import io
from typing import NamedTuple

import pandas as pd

# ── Constantes ─────────────────────────────────────────────────────────────────
REQUIRED_COLUMNS = {"project_id", "date", "hour", "generation_kwh", "consumption_kwh"}
VALID_HOURS = set(range(24))
SOLAR_HOURS = set(range(6, 19))   # horas donde se esperaria generacion solar


class ParseResult(NamedTuple):
    """Resultado de parsear y validar un archivo de carga manual."""
    ok: bool
    df: object           # pandas DataFrame con datos validos, o None si error critico
    errors: list[str]    # errores bloqueantes — impiden el envio
    warnings: list[str]  # advertencias — el operador debe revisar pero puede enviar


# ── Funcion principal ──────────────────────────────────────────────────────────

def parse_file(
    file_bytes: bytes,
    filename: str,
    report_date: str | None = None,
    known_project_ids: list[str] | None = None,
) -> ParseResult:
    """
    Parsea un archivo CSV o Excel y valida su estructura y contenido.

    Args:
        file_bytes:          Contenido binario del archivo subido.
        filename:            Nombre del archivo (usado para detectar formato).
        report_date:         Fecha de reporte esperada en formato YYYY-MM-DD.
                             Si se pasa, se valida que el archivo coincida.
        known_project_ids:   Lista de project_ids validos del sistema.
                             Si se pasa, se advierte si el archivo contiene IDs desconocidos.

    Returns:
        ParseResult con ok, df, errors y warnings.
    """
    errors: list[str] = []
    warnings: list[str] = []
    df: pd.DataFrame | None = None

    # ── 1. Parsear el archivo ──────────────────────────────────────────────────
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        if ext == "csv":
            df = pd.read_csv(io.BytesIO(file_bytes))
        elif ext in ("xlsx", "xls"):
            df = pd.read_excel(io.BytesIO(file_bytes))
        else:
            return ParseResult(
                ok=False, df=None,
                errors=[f"Formato no soportado: '.{ext}'. Usar CSV o Excel (.xlsx)."],
                warnings=[],
            )
    except Exception as exc:
        return ParseResult(
            ok=False, df=None,
            errors=[f"No se pudo leer el archivo: {exc}"],
            warnings=[],
        )

    if df.empty:
        return ParseResult(
            ok=False, df=None,
            errors=["El archivo esta vacio."],
            warnings=[],
        )

    # ── 2. Normalizar nombres de columnas ──────────────────────────────────────
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]

    # ── 3. Columnas requeridas ─────────────────────────────────────────────────
    present = set(df.columns)
    missing_cols = REQUIRED_COLUMNS - present
    if missing_cols:
        errors.append(
            f"Columnas requeridas ausentes: {', '.join(sorted(missing_cols))}. "
            f"Se encontraron: {', '.join(sorted(present))}."
        )
        return ParseResult(ok=False, df=df, errors=errors, warnings=warnings)

    # ── 4. Convertir tipos ─────────────────────────────────────────────────────
    # hour → entero
    try:
        df["hour"] = pd.to_numeric(df["hour"], errors="raise").astype(int)
    except Exception:
        errors.append(
            "La columna 'hour' contiene valores no numericos. "
            "Debe contener enteros entre 0 y 23."
        )

    # generation_kwh → float
    try:
        df["generation_kwh"] = pd.to_numeric(df["generation_kwh"], errors="raise")
    except Exception:
        errors.append(
            "La columna 'generation_kwh' contiene valores no numericos."
        )

    # consumption_kwh → float
    try:
        df["consumption_kwh"] = pd.to_numeric(df["consumption_kwh"], errors="raise")
    except Exception:
        errors.append(
            "La columna 'consumption_kwh' contiene valores no numericos."
        )

    if errors:
        return ParseResult(ok=False, df=df, errors=errors, warnings=warnings)

    # ── 5. Validar rango de horas ──────────────────────────────────────────────
    horas_invalidas = df[~df["hour"].isin(VALID_HOURS)]["hour"].unique().tolist()
    if horas_invalidas:
        errors.append(
            f"Horas fuera del rango permitido (0-23): {sorted(horas_invalidas)}."
        )

    # ── 6. Validar consistencia de fechas ──────────────────────────────────────
    fechas_unicas = df["date"].astype(str).str.strip().unique().tolist()
    if len(fechas_unicas) > 1:
        errors.append(
            f"El archivo contiene multiples fechas: {fechas_unicas}. "
            f"Cada archivo debe corresponder a una sola fecha."
        )
    elif report_date and len(fechas_unicas) == 1:
        fecha_archivo = fechas_unicas[0]
        if fecha_archivo != report_date:
            warnings.append(
                f"La fecha del archivo ({fecha_archivo}) no coincide con "
                f"la fecha de reporte esperada ({report_date}). "
                f"Verificar antes de enviar."
            )

    if errors:
        return ParseResult(ok=False, df=df, errors=errors, warnings=warnings)

    # ── 7. Duplicados ──────────────────────────────────────────────────────────
    dup_mask = df.duplicated(subset=["project_id", "date", "hour"], keep=False)
    n_dups = dup_mask.sum()
    if n_dups > 0:
        dup_info = (
            df[dup_mask][["project_id", "date", "hour"]]
            .drop_duplicates()
            .head(5)
            .to_dict("records")
        )
        dup_str = "; ".join(
            f"proyecto={r['project_id']} hora={r['hour']}" for r in dup_info
        )
        warnings.append(
            f"Se encontraron {n_dups} filas duplicadas "
            f"(mismo project_id + date + hour): {dup_str}."
            f"{' Y mas...' if len(dup_info) == 5 else ''}"
        )

    # ── 8. Horas faltantes por proyecto ───────────────────────────────────────
    for pid, grupo in df.groupby("project_id"):
        horas_presentes = set(grupo["hour"].tolist())
        faltantes = sorted(VALID_HOURS - horas_presentes)
        if faltantes:
            warnings.append(
                f"Proyecto '{pid}': faltan las horas {faltantes} "
                f"({len(faltantes)} de 24)."
            )

    # ── 9. Proyectos desconocidos ──────────────────────────────────────────────
    if known_project_ids:
        pids_archivo = set(df["project_id"].astype(str).unique())
        pids_desconocidos = pids_archivo - set(known_project_ids)
        if pids_desconocidos:
            warnings.append(
                f"project_id no reconocidos en el sistema: "
                f"{sorted(pids_desconocidos)}. Verificar que el ID sea correcto."
            )

    # ── 10. Ceros en horas solares ─────────────────────────────────────────────
    horas_solar_df = df[df["hour"].isin(SOLAR_HOURS)]
    ceros_gen = horas_solar_df[horas_solar_df["generation_kwh"] == 0]
    if not ceros_gen.empty:
        horas_con_cero = sorted(ceros_gen["hour"].unique().tolist())
        warnings.append(
            f"Generacion en cero durante horas solares: {horas_con_cero}. "
            f"Verificar si es correcto (falla de planta o datos faltantes)."
        )

    return ParseResult(ok=True, df=df, errors=errors, warnings=warnings)


def generate_template_csv() -> bytes:
    """
    Genera un CSV de plantilla con el formato correcto para carga manual.
    Incluye 3 filas de ejemplo para facilitar el llenado del operador.
    """
    template_df = pd.DataFrame([
        {
            "project_id": "proj_sol_001",
            "date": "2026-03-05",
            "hour": h,
            "generation_kwh": round(max(0, 180 * __import__("math").sin(
                __import__("math").pi * (h - 6) / 12
            )), 2) if 6 <= h <= 18 else 0.0,
            "consumption_kwh": round(1.5 + (h % 3) * 0.3, 3) if h < 6 or h > 18 else 0.0,
        }
        for h in range(24)
    ])
    return template_df.to_csv(index=False).encode("utf-8")
