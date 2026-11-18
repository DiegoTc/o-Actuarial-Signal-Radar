# Protocolo de calibración de intervalos V3

El experimento usa el snapshot congelado de septiembre de 2026. Las predicciones puntuales y el modelo seleccionado proceden de Fase 2. Cada calibración se hace dentro del mismo objetivo, código institucional, modelo, escenario y horizonte. Hasta un mes objetivo puede aportar siete errores de distintos orígenes. Cada horizonte se calibra por separado y esa correlación se tiene en cuenta al interpretar agregados.

## Ventanas y disponibilidad

| Uso | Meses objetivo |
|---|---|
| Desarrollo de parámetros | Enero de 2022 a marzo de 2023 |
| Construcción de intervalos | Julio de 2023 a junio de 2024 |
| Confirmación y regla de aceptación | Octubre a diciembre de 2024 |
| Evaluación final | Abril de 2025 a septiembre de 2026 |

Se conservaron las ventanas preexistentes y sus separaciones. Un residuo solo participa cuando su origen precede a la decisión y ha cerrado su propio mes objetivo. El método original exige que el dato esté disponible con el rezago simulado solo en lag_aware. Las alternativas exigen ese rezago en ambos escenarios. Un residuo de horizonte 7 necesita que transcurran los siete meses hasta su objetivo y después el rezago de publicación hasta el primer día del tercer mes siguiente. La regla de fechas simula cuándo se habría observado el error en el snapshot retenido. Confirmación y evaluación nunca aportan residuos a la calibración.

La reproducción usa los pares originales publicados en el experimento. Para la comparación nueva del mercado se exigen participantes y contribuyentes completos e iguales en la última observación permitida y en el objetivo, por clase monetaria, sin ausentes desde el período anterior. El combinado exige igualdad por separado para las dos clases. No se consolidan códigos ni se estiman los saldos ausentes. La suma de límites institucionales no interviene. El combinado es PROVISIONAL_HNL_EQUIVALENT y Extranjera conserva la unidad publicada pendiente de verificación.

## Métodos declarados

- **Original.** Límites firmados mediante cuantiles lineales 10/90 y 2.5/97.5, con al menos seis errores del horizonte. Se reproducen límites por decisión y estadísticas agregadas de Fase 2.
- **Conformal temporal.** Orden de errores absolutos con rango techo de (n+1) × nivel. Se requieren al menos ocho errores al 80% y 19 al 95% para que exista rango finito. La corrección de rango usual supone intercambiabilidad. La dependencia temporal, horizontes solapados y posibles cambios de distribución impiden trasladar una garantía de cobertura a estos resultados. Esta variante simple usa calibración ordenada, sin replicar EnbPI o SPCI. [Xu y Xie 2021](https://proceedings.mlr.press/v139/xu21h.html), [Xu y Xie 2023](https://proceedings.mlr.press/v202/xu23r.html).
- **Bootstrap por bloques.** Mediana de límites de 1.000 réplicas de bloques móviles mensuales no circulares, con semilla fija. Cada horizonte usa su secuencia propia. Se usan bloques de tres si hay al menos 10 pares adyacentes de desarrollo y autocorrelación de primer orden de 0.2 o más, y de dos en los demás casos. La ventana corta permite estimar dependencia local y obtener varias posiciones de inicio pese a la muestra pequeña. Requiere tres posiciones válidas y evita cruzar brechas. Remuestrear no añade información de cola. Se requieren ocho residuos al 80% y 40 al 95%, umbral exploratorio equivalente a un residuo esperado por cola extrema. El bootstrap reproduce la distribución histórica y puede seguir dando bandas estrechas.
- **Escalamiento adaptativo.** Normaliza residuos firmados con la mediana móvil de errores absolutos ya observables. El desarrollo elige entre 4, 6 u 8 meses mediante pérdida absoluta de predicción de escala en al menos ocho casos comunes, con cuatro como respaldo. La escala de cada residuo excluye su propia observación y usa al menos cuatro errores anteriores. Los cuantiles normalizados se estiman en calibración y se multiplican por la escala disponible en la decisión. Se mantienen los umbrales ocho y 40 y un mínimo de escala de 0.01 para evitar división por cero. Los valores negativos permanecen en puntos, errores y límites.

## Evaluación y selección

La regla de confirmación requiere al menos tres meses objetivo y 12 pares comunes, 80% de disponibilidad, cobertura de al menos el nominal menos 10 puntos porcentuales, mejora de Winkler de al menos 5% y amplitud media de hasta 125% de la original. Las dos últimas reglas impiden premiar amplitudes excesivas y mejoras triviales. Se reporta estabilidad por horizonte en la evaluación final sin reajustar candidatos. La regla es un filtro exploratorio y confirmar una mejora requiere evidencia independiente adicional.

Cada informe conserva tres muestras. La original reproduce Fase 2. La muestra comparable incluye todas las decisiones con observación y cohorte válida, para medir disponibilidad y omisiones. Las comparaciones emparejadas usan exactamente los mismos pares origen–objetivo para ambos métodos o para todos los que tengan intervalos en común. La puntuación de Winkler es la amplitud más 2/alfa por el exceso de la observación sobre el límite correspondiente. Menor es mejor. [Gneiting y Raftery 2007](https://sites.stat.washington.edu/raftery/Research/PDF/Gneiting2007jasa.pdf).

Se distingue entre pares, meses, orígenes y errores de calibración por horizonte. Se remuestrean vectores completos de errores de un mes objetivo con bloques de 3 y 6 meses (1.000 réplicas) para sensibilidad de cobertura y de la diferencia de Winkler. H1 se analiza también por separado. Los rangos percentiles son diagnósticos y dependen de los pocos bloques observados. La sensibilidad de cuantiles omite un residuo por turno. Ningún análisis se usa para volver a seleccionar puntos ni para reclamar significancia.

## Reproducir localmente

```bash
python -m pip install -r research/forecasting/requirements.txt
python -m research.forecasting.v3.uncertainty.run --output /tmp/forecast-v3-intervals-repro
DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-uncertainty up -d --build
```

La ruta de salida debe ser nueva. El comando de estudio requiere los CSV congelados del repositorio. El dashboard sirve la edición versionada mediante un GET local y valida sus hashes. En `http://127.0.0.1:3305/research/forecast-v3`, seleccionar **Calibración de intervalos**. [Informe y resultados](results/september-2026-intervals-v1/informe.md).
