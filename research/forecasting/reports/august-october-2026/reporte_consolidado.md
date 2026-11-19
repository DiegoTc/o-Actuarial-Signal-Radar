# Siniestros de Vehículos Automotores en Honduras

## Pronóstico ejecutivo de agosto a octubre de 2026

Agosto y septiembre usan resultados **RETROSPECTIVE_BACKTEST** de V3 con origen simulado en julio. Se calcularon después de los meses evaluados. Octubre usa **V3_ORIGINAL_POSCIERRE**, estimaciones congeladas el 18 de noviembre con corte en septiembre. El snapshot oficial retenido cierra el 30 de septiembre. Los observados y errores de octubre quedan pendientes.

Escenario **reporting_cutoff**. Nacional en HNL, Extranjera en la unidad publicada por CNBS y Combinado en **PROVISIONAL_HNL_EQUIVALENT**. Se suman los importes publicados sin conversión cambiaria. Los CSV incluyen columnas en millones de la unidad correspondiente. El total recomendado usa el combinado directo cuando existe y, para una aseguradora, admite la suma si ambos componentes están disponibles. Una fila parcial conserva el pronóstico de la clase disponible. «—» indica dato ausente.

El observado combinado de cada aseguradora exige ambas clases. El observado de mercado suma los agregados completos por clase. El error porcentual es el error absoluto dividido por el valor absoluto observado. Los errores usan los valores de origen y se redondean al presentar. El código 0616 corresponde a un registro histórico fuera de la cobertura de septiembre. Los demás códigos figuran en ese corte CNBS.

### Agosto de 2026

**RETROSPECTIVE_BACKTEST** · Mercado directo **170,499,867.90** (170.50 millones). Observado **165,464,449.96**.

| Código y aseguradora | Total recomendado | Observado combinado | Desvío absoluto | Error % | Nacional | Extranjera | Combinado directo | Suma de componentes | Modelo del total | Cobertura |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **MERCADO** · Mercado reportado CNBS | 170,499,867.90 | 165,464,449.96 | 5,035,417.94 | 3.04 | 157,402,825.05 | 16,432,727.93 | 170,499,867.90 | 173,835,552.98 | Tendencia + estacionalidad | Mercado reportado |
| **0601** · SEGUROS DAVIVIENDA | — | — | — | — | 20,669,629.34 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0603** · MAPFRE SEGUROS | — | — | — | — | 24,282,421.20 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0604** · FICOHSA SEGUROS | 29,167,822.32 | 27,346,143.45 | 1,821,678.87 | 6.66 | 20,406,233.61 | 5,200,790.61 | 29,167,822.32 | 25,607,024.22 | Tendencia + estacionalidad | Completa |
| **0606** · SEGUROS CONTINENTAL | — | 13,678,193.41 | — | — | 10,442,482.00 | — | — | — | SARIMA (Nacional) | Parcial |
| **0608** · SEGUROS ATLANTIDA | 27,875,233.75 | 29,928,505.42 | 2,053,271.67 | 6.86 | 29,220,852.92 | 24,353.99 | 27,875,233.75 | 29,245,206.91 | Mismo mes del año anterior | Completa |
| **0609** · CREFISA | 15,198,058.26 | 11,438,516.45 | 3,759,541.81 | 32.87 | 12,150,943.39 | 457,137.87 | 15,198,058.26 | 12,608,081.26 | Mismo mes del año anterior | Completa |
| **0612** · SEGUROS EQUIDAD, S.A. | — | — | — | — | 2,623,704.83 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0613** · SEGUROS DEL PAIS | 5,502,971.78 | 24,792,772.06 | 19,289,800.28 | 77.80 | -6,323,157.42 | 11,826,129.20 | 5,502,971.78 | 5,502,971.78 | Mismo mes del año anterior | Completa |
| **0615** · SEGUROS LAFISE | — | 7,372,062.86 | — | — | 5,178,024.89 | — | — | — | Mismo mes del año anterior (Nacional) | Parcial |
| **0616** · ASSA | — | — | — | — | — | — | — | — | — | Sin pronóstico · Histórica · Sin observado combinado |
| **0617** · ASRURAL HN | — | — | — | — | 2,454,716.59 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0618** · ASSA CIA. DE SEGUROS | 799,559.39 | 2,157,213.76 | 1,357,654.37 | 62.94 | 645,645.51 | 153,913.88 | 799,559.39 | 799,559.39 | Mismo mes del año anterior | Completa |

La suma de las **5** aseguradoras con total disponible es **78,543,645.50**. El pronóstico directo supera esa suma en **91,956,222.40**. El corte de referencia incluye 11 contribuyentes en Nacional y 7 en Extranjera. La suma individual cubre solo el subconjunto con total disponible y el pronóstico directo se estima de forma independiente.

[CSV de agosto](resumen_ejecutivo_agosto_2026.csv)

### Septiembre de 2026

**RETROSPECTIVE_BACKTEST** · Mercado directo **174,573,557.45** (174.57 millones). Observado **168,727,984.59**.

| Código y aseguradora | Total recomendado | Observado combinado | Desvío absoluto | Error % | Nacional | Extranjera | Combinado directo | Suma de componentes | Modelo del total | Cobertura |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **MERCADO** · Mercado reportado CNBS | 174,573,557.45 | 168,727,984.59 | 5,845,572.86 | 3.46 | 155,743,692.24 | -200,017.43 | 174,573,557.45 | 155,543,674.81 | Tendencia + estacionalidad | Mercado reportado |
| **0601** · SEGUROS DAVIVIENDA | — | — | — | — | 22,039,262.10 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0603** · MAPFRE SEGUROS | — | — | — | — | 19,447,401.07 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0604** · FICOHSA SEGUROS | 29,696,243.69 | 31,938,262.52 | 2,242,018.83 | 7.02 | 24,317,618.23 | 5,395,130.44 | 29,696,243.69 | 29,712,748.67 | Tendencia + estacionalidad | Completa |
| **0606** · SEGUROS CONTINENTAL | — | 11,599,123.39 | — | — | 8,890,526.74 | — | — | — | SARIMA (Nacional) | Parcial |
| **0608** · SEGUROS ATLANTIDA | 25,519,769.36 | 27,837,118.91 | 2,317,349.55 | 8.32 | 29,327,083.99 | 1,086,200.70 | 25,519,769.36 | 30,413,284.69 | Mismo mes del año anterior | Completa |
| **0609** · CREFISA | 11,237,300.32 | 12,931,496.00 | 1,694,195.68 | 13.10 | 11,924,475.54 | 504,477.83 | 11,237,300.32 | 12,428,953.37 | Mismo mes del año anterior | Completa |
| **0612** · SEGUROS EQUIDAD, S.A. | — | — | — | — | 2,704,437.12 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0613** · SEGUROS DEL PAIS | 35,089,925.25 | 15,008,908.41 | 20,081,016.84 | 133.79 | 42,646,708.86 | -7,556,783.61 | 35,089,925.25 | 35,089,925.25 | Mismo mes del año anterior | Completa |
| **0615** · SEGUROS LAFISE | — | 13,261,308.96 | — | — | 6,820,947.79 | — | — | — | Mismo mes del año anterior (Nacional) | Parcial |
| **0616** · ASSA | — | — | — | — | — | — | — | — | — | Sin pronóstico · Histórica · Sin observado combinado |
| **0617** · ASRURAL HN | — | — | — | — | 2,975,756.18 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial · Sin observado combinado |
| **0618** · ASSA CIA. DE SEGUROS | 3,160,396.42 | 2,451,274.49 | 709,121.93 | 28.93 | 1,680,123.20 | 1,480,273.22 | 3,160,396.42 | 3,160,396.42 | Mismo mes del año anterior | Completa |

La suma de las **5** aseguradoras con total disponible es **104,703,635.04**. El pronóstico directo supera esa suma en **69,869,922.41**. El corte de referencia incluye 11 contribuyentes en Nacional y 7 en Extranjera. La suma individual cubre solo el subconjunto con total disponible y el pronóstico directo se estima de forma independiente.

[CSV de septiembre](resumen_ejecutivo_septiembre_2026.csv)

### Octubre de 2026

**V3_ORIGINAL_POSCIERRE** · Mercado directo **173,778,055.27** (173.78 millones). Observado **Pendiente**.

| Código y aseguradora | Total recomendado | Observado combinado | Desvío absoluto | Error % | Nacional | Extranjera | Combinado directo | Suma de componentes | Modelo del total | Cobertura |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **MERCADO** · Mercado reportado CNBS | 173,778,055.27 | Pendiente | Pendiente | Pendiente | 156,301,899.03 | 19,311,004.14 | 173,778,055.27 | 175,612,903.17 | Tendencia + estacionalidad | Mercado reportado |
| **0601** · SEGUROS DAVIVIENDA | — | Pendiente | Pendiente | Pendiente | 21,974,798.05 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial |
| **0603** · MAPFRE SEGUROS | — | Pendiente | Pendiente | Pendiente | 23,563,164.04 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial |
| **0604** · FICOHSA SEGUROS | 31,754,518.53 | Pendiente | Pendiente | Pendiente | 20,953,268.37 | 7,034,757.95 | 31,754,518.53 | 27,988,026.32 | Tendencia + estacionalidad | Completa |
| **0606** · SEGUROS CONTINENTAL | — | Pendiente | Pendiente | Pendiente | 10,405,708.26 | — | — | — | SARIMA (Nacional) | Parcial |
| **0608** · SEGUROS ATLANTIDA | 26,285,828.74 | Pendiente | Pendiente | Pendiente | 30,931,070.51 | 960,034.15 | 26,285,828.74 | 31,891,104.66 | Mismo mes del año anterior | Completa |
| **0609** · CREFISA | 7,722,798.47 | Pendiente | Pendiente | Pendiente | 11,359,333.67 | -14,595.81 | 7,722,798.47 | 11,344,737.86 | Mismo mes del año anterior | Completa |
| **0612** · SEGUROS EQUIDAD, S.A. | — | Pendiente | Pendiente | Pendiente | 2,653,467.51 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial |
| **0613** · SEGUROS DEL PAIS | 22,823,127.83 | Pendiente | Pendiente | Pendiente | 11,183,931.30 | 11,639,196.53 | 22,823,127.83 | 22,823,127.83 | Mismo mes del año anterior | Completa |
| **0615** · SEGUROS LAFISE | — | Pendiente | Pendiente | Pendiente | 6,370,956.18 | — | — | — | Mismo mes del año anterior (Nacional) | Parcial |
| **0616** · ASSA | — | Pendiente | Pendiente | Pendiente | — | — | — | — | — | Sin pronóstico · Histórica |
| **0617** · ASRURAL HN | — | Pendiente | Pendiente | Pendiente | 2,741,932.29 | — | — | — | Tendencia + estacionalidad (Nacional) | Parcial |
| **0618** · ASSA CIA. DE SEGUROS | 1,343,772.11 | Pendiente | Pendiente | Pendiente | 1,412,276.12 | -68,504.01 | 1,343,772.11 | 1,343,772.11 | Mismo mes del año anterior | Completa |

La suma de las **5** aseguradoras con total disponible es **89,930,045.68**. El pronóstico directo supera esa suma en **83,848,009.59**. El corte de referencia incluye 11 contribuyentes en Nacional y 7 en Extranjera. La suma individual cubre solo el subconjunto con total disponible y el pronóstico directo se estima de forma independiente.

[CSV de octubre](resumen_ejecutivo_octubre_2026.csv)

## Validación y procedencia

- [Comparación por aseguradora, mercado y moneda](comparacion_pronostico_observado.csv) con diferencias firmadas, errores absolutos y porcentuales, modelos, banderas CNBS y filas fuente.
- [Backtests V3 auditados](backtest_retrospectivo.csv) y [reporte de auditoría](reporte_agosto_septiembre_octubre_2026.md).
- [Mercado V3 congelado](../../v3/models/results/september-2026/direct_market_forecasts.csv) y [aseguradoras V3 congeladas](../../v3/models/results/september-2026/forecasts_by_institution.csv).
- [Manifiesto de las observaciones y artefactos auditados](manifest.json).

Regeneración local desde este directorio con `python3 consolidate.py`.
