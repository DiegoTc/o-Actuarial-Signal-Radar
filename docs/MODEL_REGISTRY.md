# Registro de pronósticos congelados

Las fechas de ejecución provienen de los manifiestos de cada bundle. Git conserva la evolución del código y de esos artefactos por separado. Para lectura operativa, consulta [RUNBOOK.md](RUNBOOK.md).

| Versión | Corte y ejecución | Resultado conservado y límites |
|---|---|---|
| V1 · `39a67e6` | Corte 2026-07-31. Ejecución 2026-10-18 UTC. | Horizonte agosto de 2026 a febrero de 2027, mercado Nacional. Informe, comparación y predicciones por método. Dos orígenes de confirmación limitan la evidencia. [Bundle y manifiesto](../research/forecasting/results/2026-10-18-v1/) |
| V2 · `21f6bc3` | Conserva el ancla V1. Ejecución 2026-10-18 UTC. | Sensibilidad de tendencia y estacionalidad, comparación de intervalos en pares comunes y diagnóstico separado de influencia. Evaluación retrospectiva con orígenes solapados. [Protocolo y resultados](../research/forecasting/robustness/README.md) |
| V3 · `b6cb24e`, `3dcd381` | Corte 2026-09-30. Ejecución 2026-11-18 a las 09:00:48, hora de Honduras. | Mercado directo y aseguradoras, tres series y dos escenarios. Horizonte octubre de 2026 a abril de 2027 desde la decisión simulada. El punto de octubre se emitió después del cierre objetivo, antes de incorporar el observado retenido de octubre. [Informe, CSV y manifiesto](../research/forecasting/v3/models/results/september-2026/) |

V3 registra candidatos Seasonal Naive, Holt-Winters, SARIMA y tendencia con estacionalidad. El [protocolo de modelos](../research/forecasting/v3/models/README.md) documenta elegibilidad y fechas efectivas por escenario. La [calibración de intervalos](../research/forecasting/v3/uncertainty/README.md) tiene su propio bundle y conserva los puntos seleccionados. La [auditoría institucional](../research/forecasting/reports/institution-validation/README.md) compara errores históricos con Seasonal Naive en pares comunes.

La validez histórica estricta punto a punto sigue pendiente. Interpreta los errores según cobertura, ventana, escenario y fecha efectiva de ejecución. Las comparaciones de octubre en el resumen local usan `reporting_cutoff`.
