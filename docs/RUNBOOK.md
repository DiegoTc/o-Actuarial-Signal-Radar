# Operación local

Ejecuta los comandos desde la raíz de un checkout de `main`. Comprueba primero `git status -sb` y [SESSION_HANDOFF.md](../SESSION_HANDOFF.md). Se requiere Docker Compose para servir la aplicación. Los bundles congelados vienen con Git. El dashboard histórico base requiere sus artefactos retenidos en `data/processed/`. Consulta el [pipeline original](../README.md#run-the-complete-pipeline) si necesitas preparar ese dashboard desde las fuentes.

## Actualizar Siniestros de la CNBS

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=actuarial-engine python3 -m research.forecasting.v3.monitoring.update
```

Para recuperar el estado exacto de octubre en un checkout nuevo, restaura una copia del registro retenido en `.local/forecast-v3-monitoring/`, con `state.json`, `snapshots/`, `versions/` y `checks/`. El registro y los insumos operativos permanecen fuera de Git.

Para inicializar un registro nuevo, usa el directorio de la copia conservada del snapshot de septiembre de 2026. El CLI valida los tres archivos `siniestros.csv`, `receipt.json` y `dataset.metadata.json` contra los hashes y la fecha del [manifiesto V3](../research/forecasting/v3/models/results/september-2026/manifest.json).

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=actuarial-engine python3 -m research.forecasting.v3.monitoring.update \
  --baseline /ruta/al/snapshot-retenido-de-septiembre
```

La consulta procesa el cierre que CNBS sirve en ese momento. Para reproducir el estado de octubre, usa el registro retenido. El CLI imprime el último corte oficial, SHA-256, cambios y estado de evaluación. [Criterios y recibos del monitor](forecast-v3-monitoring.md#registro-y-criterios)

## Levantar y verificar

```sh
DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-integrated up -d
DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-integrated ps
curl -fsS 'http://127.0.0.1:3305/api/forecast/v3/executive?month=2026-10'
```

Agrega `--build` al primer comando si las imágenes faltan o cambió el código. Abre el [resumen ejecutivo](http://127.0.0.1:3305/research/forecast-v3/resumen-ejecutivo) en Chrome. El mes y la escala se aplican a las cuatro tablas. Después de actualizar solo el registro CNBS, recarga la página. Para cortes posteriores al período del resumen agosto–octubre, consulta **Forecast V3 → Seguimiento de pronósticos**.

## Pruebas y otros procedimientos

```sh
DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-integrated exec -T app \
  pytest -q tests/test_forecast_monitoring_local.py tests/test_forecast_dashboard.py tests/test_institution_validation.py
cd frontend
npm test
npm run typecheck
DASHBOARD_TEST_URL=http://127.0.0.1:3305 npx playwright test tests/forecast-executive.spec.ts --workers=1
```

Ejecuta las pruebas frontend desde el host con Node compatible con Next.js, Python y los artefactos locales requeridos. La prueba de navegación usa Chrome instalado. La [guía del dashboard base](dashboard-demo.md) enlaza procedimientos del demo original. Para reproducir investigaciones en un directorio nuevo, usa las guías enlazadas en el [registro de modelos](MODEL_REGISTRY.md).
