# Arquitectura

| Componente | Responsabilidad |
|---|---|
| `actuarial-engine/ingestion/` y `preprocessing/` | Adquisición CNBS, normalización, calidad y derivación contable. [Referencia](data-foundation-reference.md) |
| `actuarial-engine/statistical/`, `expected_behavior/` y `case_studies/` | Replay de señales, comportamiento esperado y selección de casos. Sus salidas locales están en `data/processed/`. |
| `research/forecasting/` | Bundles versionados V1/V2/V3, monitoreo y auditorías. Los manifiestos identifican insumos, protocolos y resultados congelados. |
| `actuarial-engine/dashboard/` | API Python. El adaptador Forecast valida los bundles. Los adaptadores locales leen monitoreo, calibración y resúmenes ejecutivos. |
| `frontend/` | Next.js. Docker Compose enlaza el frontend con la API. [Rutas y contratos de Forecast V3](forecast-v3-dashboard.md) |
| Investigación de casos | Evolus orquesta la consulta a AMD Token Factory y la validación de respuestas para revisión humana. [Metodología](investigation-methodology.md) |

## Flujo del resumen ejecutivo local

1. El CLI de monitor consulta Siniestros y su metadata en CNBS. Valida y retiene los bytes por SHA-256, calcula movimientos y cruza observaciones con puntos V3 congelados. Publica una evaluación nueva cuando hay cambios de interés. Los recibos, snapshots y versiones previas quedan en el registro local. [Contrato del monitor](forecast-v3-monitoring.md)
2. `GET /api/forecast/v3/executive?month=AAAA-MM` lee el resumen archivado. Agosto y septiembre conservan el backtest de julio. Para octubre superpone los campos de observado y error de la última evaluación verificada en el escenario `reporting_cutoff`. El endpoint también sirve el desempeño histórico mediante sus filtros propios.
3. La interfaz divide la misma respuesta en cuatro tablas que comparten mes y escala. Los endpoints de monitoreo, calibración y resumen ejecutivo están limitados al entorno local.

Para el despliegue de la demo original, consulta las guías de [Cloudflare](cloudflare-deployment.md) y [Railway](railway-deployment.md). Su historial de validación es independiente del runtime local.
