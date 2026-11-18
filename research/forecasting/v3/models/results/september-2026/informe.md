# Forecast V3 · modelos por aseguradora y mercado

Corrida local **2026-11-18T09:00:48.090876-06:00** · corte observado **30 de septiembre de 2026**.
Snapshot **cnbs-20261118T024723051050Z-aff0f5a280c1** · recepción UTC 2026-11-18T02:47:23.051050+00:00 · [manifiesto](manifest.json).

## 1. Pronósticos individuales y selección de modelos

MAE de evaluación en millones de la unidad de cada serie. La n cuenta pares origen–período; distintos horizontes pueden compartir el período. La selección usa el desarrollo comparable. Los resultados de evaluación se conservan fuera de la selección.

| Serie | Código | Aseguradora | Modelo seleccionado al corte | Puntos futuros de 7 | MAE evaluación | n | Regla de selección |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Nacional | 0601 | SEGUROS DAVIVIENDA | trend_seasonality | 7 | 6.29 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0603 | MAPFRE SEGUROS | trend_seasonality | 7 | 3.15 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0604 | FICOHSA SEGUROS | seasonal_naive | 7 | 3.42 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0606 | SEGUROS CONTINENTAL | sarima | 7 | 1.48 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0608 | SEGUROS ATLANTIDA | trend_seasonality | 7 | 3.00 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0609 | CREFISA | holt_winters | 7 | 2.30 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0612 | SEGUROS EQUIDAD, S.A. | trend_seasonality | 7 | 0.81 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0613 | SEGUROS DEL PAIS | seasonal_naive | 7 | 8.45 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0615 | SEGUROS LAFISE | seasonal_naive | 7 | 2.16 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0617 | ASRURAL HN | trend_seasonality | 7 | 3.54 | 126 | DEVELOPMENT_MATCHED_MAE |
| Nacional | 0618 | ASSA CIA. DE SEGUROS | seasonal_naive | 7 | 0.76 | 126 | FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT |

**Nacional**: 11 códigos con uno o más puntos y 11 con los siete horizontes.

| Serie | Código | Aseguradora | Modelo seleccionado al corte | Puntos futuros de 7 | MAE evaluación | n | Regla de selección |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Extranjera | 0604 | FICOHSA SEGUROS | trend_seasonality | 7 | 1.53 | 126 | DEVELOPMENT_MATCHED_MAE |
| Extranjera | 0608 | SEGUROS ATLANTIDA | seasonal_naive | 7 | 1.03 | 126 | FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT |
| Extranjera | 0609 | CREFISA | seasonal_naive | 7 | 0.36 | 28 | FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT |
| Extranjera | 0613 | SEGUROS DEL PAIS | seasonal_naive | 7 | 5.31 | 126 | DEVELOPMENT_MATCHED_MAE |
| Extranjera | 0618 | ASSA CIA. DE SEGUROS | seasonal_naive | 7 | 0.85 | 126 | FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT |

**Extranjera**: 5 códigos con uno o más puntos y 5 con los siete horizontes.

| Serie | Código | Aseguradora | Modelo seleccionado al corte | Puntos futuros de 7 | MAE evaluación | n | Regla de selección |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Combinado | 0604 | FICOHSA SEGUROS | trend_seasonality | 7 | 2.47 | 126 | DEVELOPMENT_MATCHED_MAE |
| Combinado | 0608 | SEGUROS ATLANTIDA | seasonal_naive | 7 | 2.77 | 126 | FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT |
| Combinado | 0609 | CREFISA | seasonal_naive | 7 | 1.92 | 28 | FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT |
| Combinado | 0613 | SEGUROS DEL PAIS | seasonal_naive | 7 | 8.12 | 126 | DEVELOPMENT_MATCHED_MAE |
| Combinado | 0618 | ASSA CIA. DE SEGUROS | seasonal_naive | 7 | 1.28 | 126 | FIXED_NAIVE_INSUFFICIENT_DEVELOPMENT |

**Combinado**: 5 códigos con uno o más puntos y 5 con los siete horizontes.

El protocolo eligió por MAE común de desarrollo, con preferencia por parsimonia dentro del 1%. Cuando faltó desarrollo comparable se aplicó Seasonal Naive como referencia predeclarada, sujeto a historia suficiente al origen. Un fallo del modelo seleccionado queda como exclusión explícita. Véanse [selección](model_selection.csv), [comparación individual pareada](institution_model_comparison.csv) y [pronósticos y exclusiones individuales](forecasts_by_institution.csv).

## 2. Mercado, comparación y coherencia

| Serie | Escenario | Modelo directo seleccionado | MAE directo de evaluación, millones | n | Método del mercado para los siete meses |
| --- | --- | --- | --- | --- | --- |
| Nacional | reporting_cutoff | trend_seasonality | 7.69 | 126 | top_down |
| Nacional | lag_aware | trend_seasonality | 8.92 | 126 | top_down |
| Extranjera | reporting_cutoff | seasonal_naive | 5.78 | 119 | direct |
| Extranjera | lag_aware | seasonal_naive | 5.78 | 119 | direct |
| Combinado | reporting_cutoff | trend_seasonality | 9.09 | 116 | direct |
| Combinado | lag_aware | seasonal_naive | 16.92 | 119 | direct |

Por definición, top-down conserva el punto directo del mercado. Distribuye por participación histórica de los últimos 12 meses elegibles de la cohorte del origen y exige al menos seis meses emparejados. Bottom-up exige un pronóstico elegible para cada integrante. La reconciliación promedia por igual los dos vectores coherentes. Para Combinado el árbol tiene hojas por aseguradora **y clase**. Una asignación individual de una sola clase queda marcada como parcial y se excluye de las métricas de serie combinada individual.

| Serie | Escenario | Método | MAE | RMSE | n | Meses distintos | Revisión media | Brecha máxima de coherencia |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Nacional | lag_aware | top_down | 8.92 | 14.70 | 126 | 18 | 1.19 | 0.00000003 |
| Nacional | lag_aware | bottom_up | 11.75 | 17.48 | 126 | 18 | 1.94 | 0.00000000 |
| Nacional | lag_aware | reconciled | 9.74 | 14.94 | 126 | 18 | 1.37 | 0.00000003 |
| Nacional | reporting_cutoff | top_down | 7.69 | 13.32 | 126 | 18 | 1.20 | 0.00000003 |
| Nacional | reporting_cutoff | bottom_up | 11.26 | 16.14 | 126 | 18 | 1.13 | 0.00000000 |
| Nacional | reporting_cutoff | reconciled | 9.16 | 13.89 | 126 | 18 | 1.01 | 0.00000003 |

En **Nacional / lag_aware**, el menor MAE de evaluación fue **top_down** en 18 meses distintos. El cambio del MAE reconciliado frente al directo fue **9.10%**. Es un resultado descriptivo de esta muestra.

En **Nacional / reporting_cutoff**, el menor MAE de evaluación fue **top_down** en 18 meses distintos. El cambio del MAE reconciliado frente al directo fue **19.06%**. Es un resultado descriptivo de esta muestra.

Para las **11** aseguradoras Nacional emparejadas (reporting_cutoff), el menor MAE correspondió a 8 con top-down, 1 con bottom-up y 2 con reconciliación.

Para las **11** aseguradoras Nacional emparejadas (lag_aware), el menor MAE correspondió a 8 con top-down, 1 con bottom-up y 2 con reconciliación.

El mercado representado es la cobertura publicada por la CNBS para cada clase. Un mes con un reportante previo que falta o con algún saldo bloqueado se excluye del total evaluable. La comparación entre enfoques exige la misma cohorte observada y fechas emparejadas. En los escenarios sin muestra común de tres métodos, la referencia de mercado es la estimación directa. Los agregados Combinado son **PROVISIONAL_HNL_EQUIVALENT**, sumados sobre dos paneles de reportantes cuya cobertura legal completa está sin verificar. El pronóstico directo de esa serie se ajusta por separado, por lo que sus puntos pueden diferir de sumar los pronósticos directos Nacional y Extranjera.

[Comparación de modelos del mercado](market_model_comparison.csv) · [comparación de enfoques](hierarchy_comparison_matched.csv) · [comparación por horizonte y nivel](hierarchy_metrics_by_horizon_matched.csv) · [cobertura y exclusiones](hierarchy_coverage_and_exclusions.csv) · [sensibilidad al retirar una contribución](hierarchy_sensitivity.csv).

## 3. Intervalos y métricas

Los intervalos del 80% y 95% son cuantiles empíricos de errores pasados con el mismo horizonte, modelo, serie y escenario. La calibración usa objetivos distintos de los de selección y evaluación. El filtro temporal exige que cada residuo ya sea elegible en esa decisión. Los intervalos del mercado usan su error agregado por origen, preservando la dependencia contemporánea de las contribuciones. Cuando hay menos de seis residuos elegibles se omiten los límites. La cobertura del 95% es especialmente sensible con esta muestra de a lo sumo 12 residuos por horizonte.

| Serie | Escenario | 80% observado | n con intervalo | 95% observado | n con intervalo | Pares evaluados |
| --- | --- | --- | --- | --- | --- | --- |
| Nacional | reporting_cutoff | 69.0% | 126 | 75.4% | 126 | 126 |
| Nacional | lag_aware | 64.3% | 126 | 73.0% | 126 | 126 |
| Extranjera | reporting_cutoff | 41.2% | 17 | 41.2% | 17 | 119 |
| Extranjera | lag_aware | 39.2% | 51 | 41.2% | 51 | 119 |
| Combinado | reporting_cutoff | 77.8% | 18 | 100.0% | 18 | 116 |
| Combinado | lag_aware | 45.1% | 51 | 62.7% | 51 | 119 |

Tabla de cobertura para los modelos directos seleccionados. Las coberturas de los métodos jerárquicos están en sus CSV. El error es pronóstico menos observado. WAPE y sesgo porcentual usan la suma de valores observados absolutos; el denominador debe ser válido. Sesgo absoluto es el valor absoluto del sesgo medio. Los negativos se conservan. Los orígenes solapados reducen la independencia.

[Errores por mes, fecha de decisión y aseguradora](backtest_predictions.csv) · [métricas por horizonte](metrics_by_horizon.csv) · [cobertura de intervalos](interval_coverage.csv).

## 4. Error y volatilidad de aseguradoras

La tabla de error compara modelos seleccionados solo dentro de cada serie y sobre la intersección exacta de pares origen–objetivo en evaluación. Se incluyen hasta tres aseguradoras con mayor MAE del escenario por corte observado. La volatilidad se mide por desviación estándar de las observaciones de cada serie, y el archivo adicional incluye desviación dividida por la media absoluta. Las longitudes y fechas de cobertura pueden diferir por institución.

| Serie | Código | MAE sobre pares comunes, millones | n | Código de mayor volatilidad absoluta (1–3) | Desviación, millones |
| --- | --- | --- | --- | --- | --- |
| Nacional | 0613 | 8.45 | 126 | 0604 | 8.27 |
| Nacional | 0601 | 6.29 | 126 | 0601 | 6.60 |
| Nacional | 0617 | 3.54 | 126 | 0613 | 6.21 |
| Extranjera | 0613 | 7.46 | 28 | 0613 | 3.11 |
| Extranjera | 0604 | 1.71 | 28 | 0604 | 2.07 |
| Extranjera | 0608 | 0.91 | 28 | 0606 | 1.59 |
| Combinado | 0613 | 11.89 | 28 | 0604 | 9.70 |
| Combinado | 0608 | 2.82 | 28 | 0613 | 6.81 |
| Combinado | 0604 | 2.46 | 28 | 0608 | 6.11 |

[Serie por institución, faltantes y volatilidad](coverage_and_volatility.csv) · [métricas seleccionadas](metrics_selected_models.csv).

## 5. Octubre de 2026 a abril de 2027

Importes en millones. Nacional usa HNL, Extranjera usa la unidad publicada y Combinado usa HNL equivalente provisional. El escenario de rezago usa la decisión simulada al cierre de septiembre y la última observación mensual permitida por la política original. Cada CSV conserva nombre, código, origen, último mes elegible, fecha de captura del snapshot, intervalos y estado temporal real.

| Mes | Nacional | Extranjera | Combinado provisional | Relación con la fecha de ejecución |
| --- | --- | --- | --- | --- |
| 2026-10-31 | 156.30 | 19.31 | 173.78 | RETROSPECTIVE_COMPLETED_AT_EXECUTION |
| 2026-11-30 | 161.43 | 7.94 | 173.55 | TARGET_MONTH_IN_PROGRESS_AT_EXECUTION |
| 2026-12-31 | 164.72 | 20.78 | 187.33 | FUTURE_TARGET_AT_EXECUTION |
| 2027-01-31 | 157.09 | 18.93 | 170.74 | FUTURE_TARGET_AT_EXECUTION |
| 2027-02-28 | 152.84 | 0.80 | 165.17 | FUTURE_TARGET_AT_EXECUTION |
| 2027-03-31 | 155.47 | 11.41 | 168.98 | FUTURE_TARGET_AT_EXECUTION |
| 2027-04-30 | 157.86 | 13.69 | 167.59 | FUTURE_TARGET_AT_EXECUTION |

[Mercado con ambos escenarios e intervalos](market_forecasts.csv) · [alternativas directas](direct_market_forecasts.csv) · [pronósticos individuales por mes](forecasts_by_institution.csv) · [pronósticos jerárquicos](hierarchy_predictions.csv).

## 6. Limitaciones e integración

- La historia proviene de una versión retenida a septiembre de 2026. El rezago simula elegibilidad y no prueba que los saldos de esa versión fueran los que estaban disponibles en cada fecha histórica.
- Desarrollo usa objetivos de enero de 2022 a marzo de 2023, calibración de julio de 2023 a junio de 2024, confirmación de octubre a diciembre de 2024 y evaluación de abril de 2025 a septiembre de 2026. Las fechas fuera de esas ventanas se purgan del proceso de evaluación.
- Nacional y Extranjera conservan su unidad por separado. El cálculo combinado supone equivalencia y no aplica una conversión. Una serie individual combinada requiere ambos componentes observados. El agregado provisional exige totales completos para los paneles publicados de ambas clases en el mes.
- Un período ya cerrado a la fecha real de ejecución es un ejercicio retrospectivo. La corrida de octubre de 2026 a abril de 2027 permaneció fija al corte del experimento.
- Para integrar V3 al dashboard se necesita un adaptador de artefactos con esquema y hashes, controles para clase y escenario, etiquetas de unidad, cobertura e intervalos faltantes, y una prueba visual con datos reales. La publicación de un total HNL validado requiere confirmación monetaria de la CNBS y criterios de cobertura del mercado.

Los resultados corresponden a importes contables mensuales derivados. Los valores negativos, cambios de etiqueta y faltantes quedan en la evidencia. Los pronósticos y métodos congelados de V1/V2 siguen identificados como estudios separados.

## 7. Figuras

- [Nacional por institución](figuras/instituciones_nacional.png) · [Extranjera por institución](figuras/instituciones_extranjera.png) · [Combinado provisional por institución](figuras/instituciones_combinado_provisional.png)
- [Evolución de mercado](figuras/evolucion_mercado.png) · [Contribución en septiembre](figuras/contribuciones_septiembre.png)
- [Errores por horizonte](figuras/error_horizonte.png) · [Comparación de enfoques](figuras/comparacion_enfoques.png)

[Fichas del experimento](../../README.md) · [Protocolo](../../protocol.json) · [Pruebas](../../pruebas.md) · [Manifiesto](manifest.json).
