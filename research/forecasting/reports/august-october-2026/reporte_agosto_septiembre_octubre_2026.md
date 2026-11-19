# Pronósticos de siniestros de Vehículos Automotores

Honduras · agosto, septiembre y octubre de 2026

## Resumen ejecutivo

- **Agosto y septiembre** tienen observaciones oficiales retenidas. **Octubre** queda pendiente en el reporte. La última consulta retenida fue el 18/11/2026 a las 11:31 en Honduras. Su último cierre disponible fue el 2026-09-30.
- **Agosto.** El archivo V1 congeló un punto fuera de la muestra de ajuste. La cifra de agosto ya estaba en el snapshot de entrada antes de ejecutar el modelo. Se clasifica como retrospectivo.
- **Septiembre.** V1 se ejecutó después del cierre. El snapshot y el corte de ajuste excluyeron septiembre. Es un pronóstico original verificable sin el objetivo en los insumos. La fecha de primera publicación no quedó acreditada.
- **Octubre.** V1 es el pronóstico original generado antes del cierre del mes. V3 también congeló estimaciones con octubre excluido de los insumos, pero las produjo en noviembre, después del cierre. Son estimaciones originales poscierre. El error de ambas versiones queda pendiente.
- **Aseguradoras.** V1 pronosticó únicamente Mercado Nacional. V2 estudió la robustez de V1 sin emitir nuevos puntos para estos meses. V3 inicia su serie original en octubre, con 11 códigos en Nacional y 5 tanto en Extranjera como en Combinado provisional. Códigos con las tres series disponibles en octubre en reporting_cutoff: 0604, 0608, 0609, 0613, 0618. Los resultados retrospectivos de agosto y septiembre se entregan aparte.
- **Error de V1 en Mercado Nacional.** En septiembre, Tendencia + estacionalidad se desvió L 632,554.43, frente a L 30,914,159.70 del presupuesto anual (97.95% menos error). En agosto, el resultado retrospectivo se desvió L 2,144,485.24, frente a L 17,359,277.85 (87.65% menos error).

## Mercado reportado CNBS · tabla de presentación

Nacional en millones de HNL. Extranjera en millones de la unidad publicada. Combinado en millones de HNL equivalente provisional. La observación de mercado suma todos los contribuyentes elegibles de cada clase.

| Mes | Versión | Pron. Nacional | Obs. Nacional | Pron. Extranjera | Obs. Extranjera | Pron. Combinado | Obs. Combinado | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Agosto | V1 | 157.40 | 155.26 | NO DISPONIBLE | 10.21 | NO DISPONIBLE | 165.46 | Retrospectivo |
| Septiembre | V1 | 155.10 | 154.46 | NO DISPONIBLE | 14.27 | NO DISPONIBLE | 168.73 | Validado con snapshot |
| Octubre | V1 | 153.86 | Pendiente | NO DISPONIBLE | Pendiente | NO DISPONIBLE | Pendiente | Pendiente |
| Octubre | V3 | 156.30 | Pendiente | 19.31 | Pendiente | 173.78 | Pendiente | Pendiente |

## Mercado reportado CNBS · cifras a centavos

Los CSV conservan los decimales de los artefactos. «Pendiente» indica que los snapshots retenidos carecen del mes oficial. «NO DISPONIBLE» indica ausencia de pronóstico en la versión.

| Mes | Versión | Pron. Nacional | Obs. Nacional | Pron. Extranjera | Obs. Extranjera | Pron. Combinado | Obs. Combinado | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Agosto | V1 | 157,402,825.05 | 155,258,339.81 | NO DISPONIBLE | 10,206,110.15 | NO DISPONIBLE | 165,464,449.96 | Retrospectivo |
| Septiembre | V1 | 155,095,398.40 | 154,462,843.97 | NO DISPONIBLE | 14,265,140.62 | NO DISPONIBLE | 168,727,984.59 | Validado con snapshot |
| Octubre | V1 | 153,857,033.44 | Pendiente | NO DISPONIBLE | Pendiente | NO DISPONIBLE | Pendiente | Pendiente |
| Octubre | V3 | 156,301,899.03 | Pendiente | 19,311,004.14 | Pendiente | 173,778,055.27 | Pendiente | Pendiente |

El observado de septiembre reproduce **L 154,462,843.97** Nacional, **14,265,140.62** Extranjera y **168,727,984.59** Combinado provisional. Agosto y septiembre tienen 11 contribuyentes Nacional y 7 Extranjera, con cobertura completa del panel reportado de cada clase. En el combinado por aseguradora se exigen ambos componentes. Por ello la suma de las filas institucionales combinadas disponibles representa solo el subconjunto pareado. El combinado de mercado suma los dos totales completos.

## Comparación con el mismo mes del año anterior

Mercado Nacional en HNL, escenario reporting_cutoff. La mejora es el error absoluto de la referencia menos el error absoluto del modelo. Un valor negativo indica deterioro. Las filas distinguen la categoría temporal y no se promedian entre sí.

| Mes | Versión | Pronóstico | Mismo mes 2025 | Observado | Error abs. modelo | Error abs. referencia | Mejora vs. referencia | Categoría |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Agosto | V1 | 157,402,825.05 | 137,899,061.96 | 155,258,339.81 | 2,144,485.24 | 17,359,277.85 | 15,214,792.61 (87.65%) | Retrospectivo |
| Septiembre | V1 | 155,095,398.40 | 185,377,003.67 | 154,462,843.97 | 632,554.43 | 30,914,159.70 | 30,281,605.27 (97.95%) | Original verificable |
| Octubre | V1 | 153,857,033.44 | 129,280,243.25 | — | — | — | Pendiente | Original verificable |
| Octubre | V3 | 156,301,899.03 | 129,280,243.25 | — | — | — | Pendiente | Original verificable |

La referencia anual usa un mes objetivo de 2025 disponible antes del corte de ajuste. Para V1 su valor coincide a centavos con el Seasonal Naive congelado y con el snapshot original. Para V3 se usa el snapshot congelado en noviembre. Si el modelo seleccionado es Seasonal Naive, la tabla CSV lo identifica como la misma estimación, incluido Mercado Extranjera de octubre. El signo de la diferencia es pronóstico menos observado. El error porcentual es absoluto sobre el valor absoluto observado y queda vacío ante denominador cero.

## Desglose por aseguradora

Importes a centavos y códigos CNBS históricos preservados. El cuadro muestra las observaciones de agosto y septiembre y las estimaciones V3 de octubre bajo reporting_cutoff. Octubre queda sin observación en todas las filas. El CSV incluye también lag_aware y las filas sin pronóstico original para agosto y septiembre. V1/V2 carecen de pronóstico individual.

### Nacional

| Código | Aseguradora | Agosto observado | Septiembre observado | Octubre pronóstico | Modelo de octubre |
| --- | --- | --- | --- | --- | --- |
| 0601 | SEGUROS DAVIVIENDA | 20,465,537.18 | 21,381,443.87 | 21,974,798.05 | Tendencia + estacionalidad |
| 0603 | MAPFRE SEGUROS | 19,756,652.88 | 22,485,182.76 | 23,563,164.04 | Tendencia + estacionalidad |
| 0604 | FICOHSA SEGUROS | 24,598,966.26 | 24,645,782.95 | 20,953,268.37 | Mismo mes del año anterior |
| 0606 | SEGUROS CONTINENTAL | 13,558,256.70 | 11,452,173.20 | 10,405,708.26 | SARIMA |
| 0608 | SEGUROS ATLANTIDA | 29,453,475.91 | 25,670,956.86 | 30,931,070.51 | Tendencia + estacionalidad |
| 0609 | CREFISA | 11,214,130.00 | 12,506,964.87 | 11,359,333.67 | Holt-Winters amortiguado |
| 0612 | SEGUROS EQUIDAD, S.A. | 3,499,341.66 | 3,333,454.08 | 2,653,467.51 | Tendencia + estacionalidad |
| 0613 | SEGUROS DEL PAIS | 19,129,608.03 | 12,411,365.23 | 11,183,931.30 | Mismo mes del año anterior |
| 0615 | SEGUROS LAFISE | 7,171,694.85 | 12,732,151.00 | 6,370,956.18 | Mismo mes del año anterior |
| 0616 | ASSA | — | — | NO DISPONIBLE | — |
| 0617 | ASRURAL HN | 5,029,510.83 | 6,500,411.20 | 2,741,932.29 | Tendencia + estacionalidad |
| 0618 | ASSA CIA. DE SEGUROS | 1,381,165.51 | 1,342,957.95 | 1,412,276.12 | Mismo mes del año anterior |

### Extranjera

| Código | Aseguradora | Agosto observado | Septiembre observado | Octubre pronóstico | Modelo de octubre |
| --- | --- | --- | --- | --- | --- |
| 0601 | SEGUROS DAVIVIENDA | — | — | NO DISPONIBLE | — |
| 0603 | MAPFRE SEGUROS | — | — | NO DISPONIBLE | — |
| 0604 | FICOHSA SEGUROS | 2,747,177.19 | 7,292,479.57 | 7,034,757.95 | Tendencia + estacionalidad |
| 0606 | SEGUROS CONTINENTAL | 119,936.71 | 146,950.19 | NO DISPONIBLE | — |
| 0608 | SEGUROS ATLANTIDA | 475,029.51 | 2,166,162.05 | 960,034.15 | Mismo mes del año anterior |
| 0609 | CREFISA | 224,386.45 | 424,531.13 | -14,595.81 | Mismo mes del año anterior |
| 0612 | SEGUROS EQUIDAD, S.A. | — | — | NO DISPONIBLE | — |
| 0613 | SEGUROS DEL PAIS | 5,663,164.03 | 2,597,543.18 | 11,639,196.53 | Mismo mes del año anterior |
| 0615 | SEGUROS LAFISE | 200,368.01 | 529,157.96 | NO DISPONIBLE | — |
| 0616 | ASSA | — | — | NO DISPONIBLE | — |
| 0617 | ASRURAL HN | — | — | NO DISPONIBLE | — |
| 0618 | ASSA CIA. DE SEGUROS | 776,048.25 | 1,108,316.54 | -68,504.01 | Mismo mes del año anterior |

### Combinado provisional

| Código | Aseguradora | Agosto observado | Septiembre observado | Octubre pronóstico | Modelo de octubre |
| --- | --- | --- | --- | --- | --- |
| 0601 | SEGUROS DAVIVIENDA | — | — | NO DISPONIBLE | — |
| 0603 | MAPFRE SEGUROS | — | — | NO DISPONIBLE | — |
| 0604 | FICOHSA SEGUROS | 27,346,143.45 | 31,938,262.52 | 31,754,518.53 | Tendencia + estacionalidad |
| 0606 | SEGUROS CONTINENTAL | 13,678,193.41 | 11,599,123.39 | NO DISPONIBLE | — |
| 0608 | SEGUROS ATLANTIDA | 29,928,505.42 | 27,837,118.91 | 26,285,828.74 | Mismo mes del año anterior |
| 0609 | CREFISA | 11,438,516.45 | 12,931,496.00 | 7,722,798.47 | Mismo mes del año anterior |
| 0612 | SEGUROS EQUIDAD, S.A. | — | — | NO DISPONIBLE | — |
| 0613 | SEGUROS DEL PAIS | 24,792,772.06 | 15,008,908.41 | 22,823,127.83 | Mismo mes del año anterior |
| 0615 | SEGUROS LAFISE | 7,372,062.86 | 13,261,308.96 | NO DISPONIBLE | — |
| 0616 | ASSA | — | — | NO DISPONIBLE | — |
| 0617 | ASRURAL HN | — | — | NO DISPONIBLE | — |
| 0618 | ASSA CIA. DE SEGUROS | 2,157,213.76 | 2,451,274.49 | 1,343,772.11 | Mismo mes del año anterior |

## Auditoría de fechas y modelos

- V1 seleccionó **Tendencia + estacionalidad** y se ejecutó el 17/10/2026 a las 18:32 hora de Honduras. Su origen declarado es julio de 2026. El último mes de ajuste fue julio en reporting_cutoff y abril en lag_aware. El conjunto de información simulado del escenario principal lleva fecha 1 de octubre. El snapshot real se descargó el 3 de octubre y cerró en agosto.
- V3 se ejecutó el 18/11/2026 a las 09:00 hora de Honduras. Para octubre el origen declarado es septiembre, con último mes de ajuste septiembre bajo reporting_cutoff y junio bajo lag_aware. El mercado principal se pronostica directamente. Según clase y escenario, seleccionó tendencia más estacionalidad o Seasonal Naive. Por aseguradora también figuran Holt-Winters amortiguado y SARIMA.
- **Horizonte** cuenta meses desde el último dato elegible para el ajuste. El CSV incluye además el horizonte desde el origen declarado. La fecha de ejecución viene de cada artefacto. El rezago se simula y las fechas de descarga no acreditan la primera publicación ni una emisión externa.
- **Extranjera** conserva la unidad publicada. **Combinado** conserva PROVISIONAL_HNL_EQUIVALENT. La unidad de Extranjera y su tratamiento cambiario siguen pendientes de confirmación. Los negativos son movimientos contables retenidos. Los pronósticos del Combinado estiman una serie propia.

### Evidencia retrospectiva V3

Para comparación secundaria se extrajeron las filas congeladas de evaluación con origen declarado julio de 2026, los mismos objetivos y los modelos seleccionados en desarrollo. Es un backtest sobre un snapshot adquirido posteriormente. Los errores se reportan cuando existe observación comparable y quedan separados de los pronósticos originales.

| Mes | Serie de mercado | Modelo | Pronóstico | Observado | Error absoluto |
| --- | --- | --- | --- | --- | --- |
| Agosto | Nacional | Tendencia + estacionalidad | 157,402,825.05 | 155,258,339.81 | 2,144,485.24 |
| Septiembre | Nacional | Tendencia + estacionalidad | 155,743,692.24 | 154,462,843.97 | 1,280,848.27 |
| Agosto | Extranjera | Mismo mes del año anterior | 16,432,727.93 | 10,206,110.15 | 6,226,617.78 |
| Septiembre | Extranjera | Mismo mes del año anterior | -200,017.43 | 14,265,140.62 | 14,465,158.05 |
| Agosto | Combinado | Tendencia + estacionalidad | 170,499,867.90 | 165,464,449.96 | 5,035,417.94 |
| Septiembre | Combinado | Tendencia + estacionalidad | 174,573,557.45 | 168,727,984.59 | 5,845,572.86 |

El CSV secundario contiene 22 filas institución–mes Nacional, 10 Extranjera y 10 Combinado en reporting_cutoff. Incluye ambos escenarios.

## Archivos y procedencia

- [Pronósticos por aseguradora](pronosticos_por_aseguradora.csv) y [mercado](pronosticos_mercado.csv).
- [Comparación con el año anterior](comparacion_seasonal_naive.csv).
- [Inventario de los puntos congelados](inventario_pronosticos.csv) y [backtest secundario](backtest_retrospectivo.csv).
- [Manifiesto de insumos, snapshots, comprobaciones y entregables](manifest.json). Los CSV indican la ruta y fila original del pronóstico. Los importes observados se recalcularon con las reglas V3 desde Siniestros acumulado y se conciliaron con los paneles congelados.

El generador se ejecuta desde la raíz del repositorio con `PYTHONPATH=.:actuarial-engine python research/forecasting/reports/august-october-2026/generate.py --output /tmp/reporte-cnbs`. Requiere los snapshots locales identificados en el manifiesto y una ruta de salida nueva.
