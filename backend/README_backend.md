# CGM Automatización - Backend

Backend orquestador construido en **FastAPI** para la descarga, normalización y reporte manual/automático de consumos y generaciones de energía solar hacia **XM**.

## Estructura del Proyecto

El sistema está diseñado para un equipo de 3 personas trabajando en paralelo. Esta rama (`feature/backend-integraciones`) contiene:

1. **Modelos y Contratos (`schemas.py`, `models.py`)**: 
   Usa una capa Pydantic rigurosa (contrato `HourlySeries` de 24 posiciones obligatorias) acoplada a persistencia local SQLite.
2. **Capa Externa / Mocks (`services/`):** 
   Mientras no existan detalles reales de las APIs, Quoia Manager y Fusion Solar están simulados, aislando a la app de dependencias bloqueantes externas.
3. **Persistencia (Repository Pattern):**
   Las reglas de guardado, marcados manuales o aprobaciones de los operadores (`routes.py`) interactúan limpiamente usando SQLAlchemy a través de `services/repository.py`.
4. **Agendamiento Diario (`jobs/daily_job.py`):**
   El sistema híbrido depende de que la automatización recolecte los datos diariamente. `APScheduler` arranca cada vez que se levanta la app y aglomera las lecturas diariamente a las 06:00 AM.

## Empezando Localmente

### 1. Activar entorno virtual
```bash
python -m venv venv
# Windows
.\venv\Scripts\activate
# Mac/Linux
source venv/bin/activate
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Levantar la aplicación
```bash
cd backend
uvicorn app.main:app --reload
```

## Puntos de Integración (Swagger)
Abre **[http://localhost:8000/docs](http://localhost:8000/docs)** en el navegador. Encontrarás:

- `GET /projects`: Lista los proyectos cacheados.
- `GET /projects/pending-review`: Bandeja de entrada del operador.
- `GET /projects/{id}/raw-data`: Gráficas en crudo de todas las APIs.
- `POST /projects/{id}/approve-source`: Elegir origen de datos final para XM.
- `POST /reports/xm/generate`: Ensamblar paquete XM diario.

## Testing Integrales y Unitarios
Para ejecutar la suite de pruebas (es obligatorio tener `pytest` en el entorno):
```bash
cd backend
python -m pytest tests/
```
