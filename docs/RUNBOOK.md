# Operación local

Ejecuta los comandos desde la raíz del worktree que contiene el resumen ejecutivo. Comprueba primero `git status -sb`, `git worktree list` y [SESSION_HANDOFF.md](../SESSION_HANDOFF.md). Se requiere Docker Compose para servir la aplicación. El dashboard histórico base requiere sus artefactos retenidos en `data/processed/`.

## Actualizar Siniestros de la CNBS

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=actuarial-engine python3 -m research.forecasting.v3.monitoring.update
```

La primera consulta en un registro nuevo requiere `--baseline` con el directorio del snapshot exacto de septiembre de 2026 fijado por V3. Usa la [guía de inicialización y recibos](forecast-v3-monitoring.md#ejecutar). Conserva `.local/forecast-v3-monitoring/` al mover el entorno. Guarda allí los recibos y las evaluaciones locales, fuera de Git. El CLI imprime el último corte oficial, SHA-256, cambios y estado de evaluación.

## Levantar y verificar

```sh
DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-uncertainty up -d
DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-uncertainty ps
curl -fsS 'http://127.0.0.1:3305/api/forecast/v3/executive?month=2026-10'
```

Agrega `--build` al primer comando si las imágenes faltan o cambió el código. Abre el [resumen ejecutivo](http://127.0.0.1:3305/research/forecast-v3/resumen-ejecutivo) en Chrome. El mes y la escala se aplican a las cuatro tablas. Después de actualizar solo el registro CNBS, recarga la página. Para cortes posteriores al período del resumen agosto–octubre, consulta **Forecast V3 → Seguimiento de pronósticos**.

## Pruebas y otros procedimientos

```sh
DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-uncertainty exec -T app \
  pytest -q tests/test_forecast_monitoring_local.py tests/test_forecast_dashboard.py tests/test_institution_validation.py
cd frontend
npm test
npm run typecheck
DASHBOARD_TEST_URL=http://127.0.0.1:3305 npx playwright test tests/forecast-executive.spec.ts --workers=1
```

Ejecuta las pruebas frontend desde el host con Node compatible con Next.js, Python y los artefactos locales requeridos. La prueba de navegación usa Chrome instalado. La [guía del dashboard base](dashboard-demo.md) enlaza procedimientos del demo original. Para reproducir investigaciones en un directorio nuevo, usa las guías enlazadas en el [registro de modelos](MODEL_REGISTRY.md).
