# Siniestros V3 · Fase 2 de modelos

Experimento local sobre el commit de datos `b6cb24e` y el corte **2026-09-30**. El [protocolo](protocol.json) se fijó antes de correr los modelos. La [Fase 1](../README.md) describe el origen, la validación monetaria y las exclusiones contables.

## Resultados

- [Informe de investigación](results/september-2026/informe.md)
- [Pronósticos por aseguradora](results/september-2026/forecasts_by_institution.csv) y [mercado](results/september-2026/market_forecasts.csv)
- [Manifiesto](results/september-2026/manifest.json)
- [Pruebas](pruebas.md)

## Reproducción

Python 3.12 con las dependencias existentes de investigación. El argumento de evidencia apunta a la copia de Fase 1 con los tres snapshots originales bajo `.local/forecasting/v3/snapshots`. Cada archivo se verifica por SHA-256. Este proyecto conserva intacta la metodología histórica y no necesita consultar la red para reproducir la corrida.

```bash
export PYTHONPATH=actuarial-engine
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python -m research.forecasting.v3.models.run \
  --evidence-root /ruta/al/worktree-de-fase-1 \
  --workers 6 --output .local/forecasting/v3/model-reproduction
```

La fecha real y las etiquetas de futuro cambian en una nueva ejecución. El manifiesto declara dependencias, hashes de insumos y salidas, código y protocolo. Los ajustes numéricos pueden variar según el entorno de cómputo. Los fallos y las advertencias del optimizador se exportan con su origen. La salida exige un directorio nuevo.

## Series y modelos

- Nacional mantiene HNL. Extranjera conserva la unidad publicada. Combinado suma ambos componentes cuando existen y lleva `PROVISIONAL_HNL_EQUIVALENT`. El archivo [experimental_observations.csv](results/september-2026/experimental_observations.csv) conserva columnas separadas y las banderas de Fase 1.
- Las series individuales requieren 48 meses elegibles consecutivos al final del corte de entrenamiento. El agregado conserva los huecos cuando falta una contribución reportada. En el mercado, SARIMA admite dichos huecos en su modelo de observación con estado espacial. Seasonal Naive y la estacionalidad aditiva usan las fechas reales de observaciones elegibles. Holt-Winters requiere una ventana contigua. Los meses faltantes carecen de valor imputado.
- Se aplican las especificaciones de V1 para Seasonal Naive, Holt-Winters aditivo amortiguado y SARIMA `(0,1,1)(0,1,1)[12]`. La cuarta especificación usa los componentes de V2 para mediana móvil de 12 meses y efectos estacionales aditivos estimados a partir de innovaciones anteriores de hasta seis años.
- Un origen de decisión por corte observado admite datos hasta el cierre mensual. La variante con rezago aplica a esa fecha el helper existente de disponibilidad, que asigna cada observación al primer día del tercer mes siguiente. Septiembre como origen simulado deja **junio de 2026** como último mes posible en esa variante. El horizonte se cuenta desde la decisión y el CSV informa también los pasos desde el cierre efectivo del entrenamiento.
- Los campos vacíos de los CSV representan cantidades no disponibles. Los intervalos tienen estado explícito. Las cantidades provisionales y las estimaciones emitidas después del período llevan su clasificación.
