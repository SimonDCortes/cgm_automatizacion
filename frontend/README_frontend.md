# CGM Automatizacion — Frontend

Consola de operador local para automatizar y semiautomatizar reportes
energeticos hacia XM para proyectos solares.

## Requisitos

- Python 3.11
- Dependencias:

```bash
pip install streamlit plotly pandas openpyxl requests
```

## Ejecucion

```bash
# Desde la raiz del repositorio:
streamlit run frontend/app.py

# O desde dentro de frontend/:
cd frontend
streamlit run app.py
```

La aplicacion abre en `http://localhost:8501`.

## Estructura

```
frontend/
├── app.py                      # Entrada principal — home y sidebar global
├── .streamlit/
│   └── config.toml             # Tema de marca CGM (colores, fuente)
├── pages/
│   ├── 1_Bandeja.py            # Bandeja diaria — lista de proyectos del dia
│   ├── 2_Revision_Proyecto.py  # Detalle del proyecto y acciones del operador
│   ├── 3_Graficas.py           # Graficas horarias detalladas con Plotly
│   ├── 4_Carga_Manual.py       # Subida y validacion de archivos manuales
│   ├── 5_Reportes_XM.py        # Generacion y descarga del reporte XM
│   └── 6_Historial.py          # Auditoria de decisiones del operador
├── services/
│   └── api.py                  # Contratos con backend + mocks + paleta visual
└── utils/
    └── file_parser.py          # Parser y validador de archivos CSV/Excel
```

## Modo mock

Todos los endpoints del backend estan en `frontend/services/api.py`.
Mientras el backend no este disponible, `MOCK_MODE = True` retorna datos simulados.

Para activar el backend real:

```python
# En frontend/services/api.py
MOCK_MODE = False
BASE_URL = "http://localhost:8000"
```

## Fecha de reporte

La fecha de reporte es **siempre el dia anterior** (hoy - 1 dia).
No hay selector de fecha para el operador. Si se necesita reprocesar
una fecha anterior, cambiar `REPORT_DATE` temporalmente en `app.py`.

## Paleta de marca

Definida en `services/api.py` como `BRAND`:

| Clave | Hex | Uso |
|-------|-----|-----|
| `purpura_energico` | `#915BD8` | Primary, botones, AUTO_RECOVERED |
| `avena` | `#FDFAF7` | Fondo principal |
| `purpura_profundo` | `#2C2039` | Texto, MANUAL_REQUIRED |
| `amarillo_solar` | `#F6FF72` | AUTO_OK, pasos completados |
| `warning_naranja` | `#E8920A` | REQUIERE_REVISION_HUMANA |
| `alerta_rojo` | `#E04040` | ALERT, errores criticos |

## Estados visuales

| Estado | Color | Significado |
|--------|-------|-------------|
| `AUTO_OK` | Amarillo Solar | Sistema resolvio automaticamente |
| `AUTO_RECOVERED` | Purpura Energico | Sistema cambio fuente automaticamente |
| `REQUIERE_REVISION_HUMANA` | Naranja | Operador debe aprobar |
| `MANUAL_REQUIRED` | Purpura Profundo | Datos deben cargarse manualmente |
| `ALERT` | Rojo | Desviacion critica, accion inmediata |

## Indicador de pasos

El proceso diario tiene 4 pasos visibles en el sidebar de todas las pantallas:

```
[1 Procesar] → [2 Revisar] → [3 Confirmar] → [4 Subir]
```

Se actualiza en `st.session_state.process_step` (0-3).

## Navegacion entre pantallas

La navegacion usa `st.switch_page()` con `st.session_state` para pasar contexto:

| Variable | Uso |
|----------|-----|
| `selected_project_id` | Proyecto activo en Revision |
| `chart_project_id` | Proyecto activo en Graficas |
| `process_step` | Paso actual del proceso diario |
| `xm_report_id` | ID del reporte XM generado |

## Contratos con backend

Todos los endpoints estan en `services/api.py`. Los pendientes de implementacion
estan marcados con `[MOCK]` en el docstring de cada funcion.

| Endpoint | Metodo | Estado |
|----------|--------|--------|
| `/projects` | GET | PENDIENTE |
| `/projects/pending-review` | GET | PENDIENTE |
| `/status/{project_id}` | GET | PENDIENTE |
| `/chart/{project_id}` | GET | PENDIENTE |
| `/projects/{project_id}/raw-data` | GET | PENDIENTE |
| `/run/daily` | POST | PENDIENTE |
| `/projects/{project_id}/retry-fetch` | POST | PENDIENTE |
| `/projects/{project_id}/approve-source` | POST | PENDIENTE |
| `/projects/{project_id}/mark-manual` | POST | PENDIENTE |
| `/manual-upload` | POST | PENDIENTE |
| `/reports/xm/generate` | POST | PENDIENTE |
| `/reports/xm/preview/{report_id}` | GET | PENDIENTE — nuevo contrato |
| `/reports/xm/download/{report_id}` | GET | PENDIENTE |
| `/history` | GET | PENDIENTE — nuevo contrato |

## Formato de archivo de carga manual

```csv
project_id,date,hour,generation_kwh,consumption_kwh
proj_sol_001,2026-03-05,6,12.5,0.0
proj_sol_001,2026-03-05,7,45.3,0.0
...
```

Validaciones aplicadas en `utils/file_parser.py`:
- Columnas requeridas presentes
- Tipos numericos correctos
- Horas entre 0 y 23
- Una sola fecha por archivo
- Sin filas duplicadas (project_id + date + hour)
- Advertencia si faltan horas
- Advertencia si generacion = 0 en horas solares (6h-18h)

## Dependencias con backend pendientes de definir

1. `GET /reports/xm/preview/{report_id}` — curva agregada pre-envio con `anomaly_hours`
2. `GET /history` — historial de decisiones del operador

Ambos endpoints tienen mocks funcionales hasta que el backend los implemente.

## Rama de trabajo

```
feature/frontend-console
```
