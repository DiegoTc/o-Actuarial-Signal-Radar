# Fase 6 · Validación de pronósticos por aseguradora

Siniestros mensuales de Vehículos Automotores en el panel publicado por la CNBS. Agosto y septiembre son backtests V3 con origen simulado en julio de 2026. Octubre es la estimación original V3 congelada el 18 de noviembre, después del cierre de octubre y con insumos hasta septiembre. La última observación retenida corresponde al 30 de septiembre de 2026. Se mantiene el escenario ejecutivo `reporting_cutoff`.

## Pronóstico mensual y mercado

Nacional en HNL, Extranjera en la unidad publicada y Combinado en `PROVISIONAL_HNL_EQUIVALENT`. Los CSV incluyen importes a centavos y en millones de la unidad indicada. Se conserva el signo de los movimientos contables. El porcentaje es el error absoluto dividido por el absoluto observado, si es distinto de cero.

### Agosto de 2026

**RETROSPECTIVE_BACKTEST**. Directo de mercado menos suma de las **5** instituciones con total (**78,543,645.50**) da **91,956,222.40**. Universo reportado de referencia con 11 contribuyentes Nacional y 7 Extranjera. Códigos del panel sin total completo: 0601, 0603, 0606, 0612, 0615, 0617. Las estimaciones directa e individuales se producen por separado.

| Aseguradora | Nacional | Extranjera | Total elegible | Observado combinado | Error absoluto | Error % | Modelo | Cobertura | Tipo | Justificación |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MERCADO · Mercado reportado CNBS | 157,402,825.05 | 16,432,727.93 | 170,499,867.90 | 165,464,449.96 | 5,035,417.94 | 3.04 | Tendencia + estacionalidad | Mercado reportado | RETROSPECTIVE_BACKTEST | Pronóstico directo del universo CNBS por clase de moneda. |
| 0601 · SEGUROS DAVIVIENDA | 20,669,629.34 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0603 · MAPFRE SEGUROS | 24,282,421.20 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0604 · FICOHSA SEGUROS | 20,406,233.61 | 5,200,790.61 | 29,167,822.32 | 27,346,143.45 | 1,821,678.87 | 6.66 | Tendencia + estacionalidad | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0606 · SEGUROS CONTINENTAL | 10,442,482.00 | — | — | 13,678,193.41 | — | — | SARIMA (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Reporta Extranjera. Solo 28 meses utilizables consecutivos al corte de ajuste 2026-07-31. V3 exige 48 meses. |
| 0608 · SEGUROS ATLANTIDA | 29,220,852.92 | 24,353.99 | 27,875,233.75 | 29,928,505.42 | 2,053,271.67 | 6.86 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0609 · CREFISA | 12,150,943.39 | 457,137.87 | 15,198,058.26 | 11,438,516.45 | 3,759,541.81 | 32.87 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0612 · SEGUROS EQUIDAD, S.A. | 2,623,704.83 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0613 · SEGUROS DEL PAIS | -6,323,157.42 | 11,826,129.20 | 5,502,971.78 | 24,792,772.06 | 19,289,800.28 | 77.80 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0615 · SEGUROS LAFISE | 5,178,024.89 | — | — | 7,372,062.86 | — | — | Mismo mes del año anterior (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Reporta Extranjera. Solo 27 meses utilizables consecutivos al corte de ajuste 2026-07-31. V3 exige 48 meses. |
| 0616 · ASSA | — | — | — | — | — | — | — | Histórica | Sin pronóstico | Último registro del código en 2019-09-30. Código histórico del panel de Vehículos Automotores. |
| 0617 · ASRURAL HN | 2,454,716.59 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0618 · ASSA CIA. DE SEGUROS | 645,645.51 | 153,913.88 | 799,559.39 | 2,157,213.76 | 1,357,654.37 | 62.94 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |

[CSV mensual con las tres series](resumen_ejecutivo_agosto_2026.csv)

### Septiembre de 2026

**RETROSPECTIVE_BACKTEST**. Directo de mercado menos suma de las **5** instituciones con total (**104,703,635.04**) da **69,869,922.41**. Universo reportado de referencia con 11 contribuyentes Nacional y 7 Extranjera. Códigos del panel sin total completo: 0601, 0603, 0606, 0612, 0615, 0617. Las estimaciones directa e individuales se producen por separado.

| Aseguradora | Nacional | Extranjera | Total elegible | Observado combinado | Error absoluto | Error % | Modelo | Cobertura | Tipo | Justificación |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MERCADO · Mercado reportado CNBS | 155,743,692.24 | -200,017.43 | 174,573,557.45 | 168,727,984.59 | 5,845,572.86 | 3.46 | Tendencia + estacionalidad | Mercado reportado | RETROSPECTIVE_BACKTEST | Pronóstico directo del universo CNBS por clase de moneda. |
| 0601 · SEGUROS DAVIVIENDA | 22,039,262.10 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0603 · MAPFRE SEGUROS | 19,447,401.07 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0604 · FICOHSA SEGUROS | 24,317,618.23 | 5,395,130.44 | 29,696,243.69 | 31,938,262.52 | 2,242,018.83 | 7.02 | Tendencia + estacionalidad | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0606 · SEGUROS CONTINENTAL | 8,890,526.74 | — | — | 11,599,123.39 | — | — | SARIMA (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Reporta Extranjera. Solo 28 meses utilizables consecutivos al corte de ajuste 2026-07-31. V3 exige 48 meses. |
| 0608 · SEGUROS ATLANTIDA | 29,327,083.99 | 1,086,200.70 | 25,519,769.36 | 27,837,118.91 | 2,317,349.55 | 8.32 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0609 · CREFISA | 11,924,475.54 | 504,477.83 | 11,237,300.32 | 12,931,496.00 | 1,694,195.68 | 13.10 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0612 · SEGUROS EQUIDAD, S.A. | 2,704,437.12 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0613 · SEGUROS DEL PAIS | 42,646,708.86 | -7,556,783.61 | 35,089,925.25 | 15,008,908.41 | 20,081,016.84 | 133.79 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0615 · SEGUROS LAFISE | 6,820,947.79 | — | — | 13,261,308.96 | — | — | Mismo mes del año anterior (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Reporta Extranjera. Solo 27 meses utilizables consecutivos al corte de ajuste 2026-07-31. V3 exige 48 meses. |
| 0616 · ASSA | — | — | — | — | — | — | — | Histórica | Sin pronóstico | Último registro del código en 2019-09-30. Código histórico del panel de Vehículos Automotores. |
| 0617 · ASRURAL HN | 2,975,756.18 | — | — | — | — | — | Tendencia + estacionalidad (Nac.) | Parcial | RETROSPECTIVE_BACKTEST | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0618 · ASSA CIA. DE SEGUROS | 1,680,123.20 | 1,480,273.22 | 3,160,396.42 | 2,451,274.49 | 709,121.93 | 28.93 | Mismo mes del año anterior | Completa | RETROSPECTIVE_BACKTEST | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |

[CSV mensual con las tres series](resumen_ejecutivo_septiembre_2026.csv)

### Octubre de 2026

**V3_ORIGINAL_POSCIERRE**. Directo de mercado menos suma de las **5** instituciones con total (**89,930,045.68**) da **83,848,009.59**. Universo reportado de referencia con 11 contribuyentes Nacional y 7 Extranjera. Códigos del panel sin total completo: 0601, 0603, 0606, 0612, 0615, 0617. Las estimaciones directa e individuales se producen por separado.

| Aseguradora | Nacional | Extranjera | Total elegible | Observado combinado | Error absoluto | Error % | Modelo | Cobertura | Tipo | Justificación |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| MERCADO · Mercado reportado CNBS | 156,301,899.03 | 19,311,004.14 | 173,778,055.27 | Pendiente | Pendiente | Pendiente | Tendencia + estacionalidad | Mercado reportado | V3_ORIGINAL_POSCIERRE | Pronóstico directo del universo CNBS por clase de moneda. |
| 0601 · SEGUROS DAVIVIENDA | 21,974,798.05 | — | — | Pendiente | Pendiente | Pendiente | Tendencia + estacionalidad (Nac.) | Parcial | V3_ORIGINAL_POSCIERRE | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0603 · MAPFRE SEGUROS | 23,563,164.04 | — | — | Pendiente | Pendiente | Pendiente | Tendencia + estacionalidad (Nac.) | Parcial | V3_ORIGINAL_POSCIERRE | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0604 · FICOHSA SEGUROS | 20,953,268.37 | 7,034,757.95 | 31,754,518.53 | Pendiente | Pendiente | Pendiente | Tendencia + estacionalidad | Completa | V3_ORIGINAL_POSCIERRE | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0606 · SEGUROS CONTINENTAL | 10,405,708.26 | — | — | Pendiente | Pendiente | Pendiente | SARIMA (Nac.) | Parcial | V3_ORIGINAL_POSCIERRE | Reporta Extranjera. Solo 30 meses utilizables consecutivos al corte de ajuste 2026-09-30. V3 exige 48 meses. |
| 0608 · SEGUROS ATLANTIDA | 30,931,070.51 | 960,034.15 | 26,285,828.74 | Pendiente | Pendiente | Pendiente | Mismo mes del año anterior | Completa | V3_ORIGINAL_POSCIERRE | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0609 · CREFISA | 11,359,333.67 | -14,595.81 | 7,722,798.47 | Pendiente | Pendiente | Pendiente | Mismo mes del año anterior | Completa | V3_ORIGINAL_POSCIERRE | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0612 · SEGUROS EQUIDAD, S.A. | 2,653,467.51 | — | — | Pendiente | Pendiente | Pendiente | Tendencia + estacionalidad (Nac.) | Parcial | V3_ORIGINAL_POSCIERRE | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0613 · SEGUROS DEL PAIS | 11,183,931.30 | 11,639,196.53 | 22,823,127.83 | Pendiente | Pendiente | Pendiente | Mismo mes del año anterior | Completa | V3_ORIGINAL_POSCIERRE | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |
| 0615 · SEGUROS LAFISE | 6,370,956.18 | — | — | Pendiente | Pendiente | Pendiente | Mismo mes del año anterior (Nac.) | Parcial | V3_ORIGINAL_POSCIERRE | Reporta Extranjera. Solo 29 meses utilizables consecutivos al corte de ajuste 2026-09-30. V3 exige 48 meses. |
| 0616 · ASSA | — | — | — | Pendiente | Pendiente | Pendiente | — | Histórica | Sin pronóstico | Último registro del código en 2019-09-30. Código histórico del panel de Vehículos Automotores. |
| 0617 · ASRURAL HN | 2,741,932.29 | — | — | Pendiente | Pendiente | Pendiente | Tendencia + estacionalidad (Nac.) | Parcial | V3_ORIGINAL_POSCIERRE | Sin filas Extranjera en el historial observable. Falta documentación que confirme que Nacional agota el alcance publicado. |
| 0618 · ASSA CIA. DE SEGUROS | 1,412,276.12 | -68,504.01 | 1,343,772.11 | Pendiente | Pendiente | Pendiente | Mismo mes del año anterior | Completa | V3_ORIGINAL_POSCIERRE | Ambas clases tienen pronósticos elegibles. El total recomendado usa la serie combinada directa V3. |

[CSV mensual con las tres series](resumen_ejecutivo_octubre_2026.csv)

## Cobertura y política

La auditoría contiene 105 meses por código, de enero de 2018 a septiembre de 2026. Una fila publicada puede ser utilizable, negativa o bloqueada. Los meses sin fila se conservan vacíos, incluso dentro de una secuencia de reportes. El código histórico se identifica por su trayectoria en este panel.

- `COMPLETE_BOTH_CURRENCIES` exige dos pronósticos elegibles. El total recomendado usa el combinado directo V3 de una serie pareada. Para estas cinco aseguradoras también se publica la suma de componentes como contraste, con una estimación independiente por clase.
- `NATIONAL_ONLY_CONFIRMED` exige documentación verificable de la CNBS o de la institución que delimite el alcance publicado de Vehículos Automotores a Nacional para el código, fechas y clase examinados. El expediente retenido carece de esa documentación para los seis casos parciales.
- `PARTIAL_COVERAGE` conserva un componente elegible cuando falta otro. El combinado permanece vacío.
- `INSUFFICIENT_HISTORY` identifica una institución activa sin componentes elegibles para el horizonte. V3 exige 48 meses utilizables consecutivos hasta el corte indicado. Una falla de modelo o un insumo bloqueado se documenta por separado en el estado de la fuente.
- `HISTORICAL_INACTIVE` identifica un código histórico sin registros en los períodos analizados. 0616 termina en septiembre de 2019. 0618 empieza en octubre de 2019 y conserva su propia serie.

| Código | Aseguradora | Perfil Extranjera | Extr. reportados / utilizables | Bloqueados | Meses de brecha interna | Tramo utilizable al corte |
| --- | --- | --- | --- | --- | --- | --- |
| 0601 | SEGUROS DAVIVIENDA | SIN_REGISTROS_EXTRANJERA | 0 / 0 | 0 | — | 0 |
| 0603 | MAPFRE SEGUROS | SIN_REGISTROS_EXTRANJERA | 0 / 0 | 0 | — | 0 |
| 0604 | FICOHSA SEGUROS | REPORTA_AMBAS_CLASES | 105 / 105 | 0 | — | 105 |
| 0606 | SEGUROS CONTINENTAL | REPORTA_AMBAS_CLASES | 62 / 60 | 2 | 2024-02-29 | 30 |
| 0608 | SEGUROS ATLANTIDA | REPORTA_AMBAS_CLASES | 104 / 103 | 1 | 2019-05-31 | 87 |
| 0609 | CREFISA | REPORTA_AMBAS_CLASES | 104 / 103 | 1 | 2022-01-31 | 55 |
| 0612 | SEGUROS EQUIDAD, S.A. | SIN_REGISTROS_EXTRANJERA | 0 / 0 | 0 | — | 0 |
| 0613 | SEGUROS DEL PAIS | REPORTA_AMBAS_CLASES | 105 / 105 | 0 | — | 105 |
| 0615 | SEGUROS LAFISE | REPORTA_AMBAS_CLASES | 102 / 101 | 1 | 2024-01-31;2024-02-29;2024-03-31 | 29 |
| 0616 | ASSA | EXTRANJERA_DEJO_DE_REPORTARSE | 20 / 19 | 1 | 2019-01-31 | 0 |
| 0617 | ASRURAL HN | SIN_REGISTROS_EXTRANJERA | 0 / 0 | 0 | — | 0 |
| 0618 | ASSA CIA. DE SEGUROS | REPORTA_AMBAS_CLASES | 84 / 83 | 1 | — | 83 |

Los cinco totales elegibles corresponden a **0604, 0608, 0609, 0613 y 0618**. **0606 Continental** y **0615 Lafise** son candidatos a un total de ambas clases si en el futuro reúnen historia consecutiva elegible y superan la validación histórica. Su tramo actual es de 30 y 29 meses, respectivamente. **0601, 0603, 0612 y 0617** podrían calificar como Nacional confirmado si se aporta una delimitación documentada del alcance. Los seis siguen parciales al corte retenido.

[Cobertura por código](cobertura_institucional.csv) · [Auditoría mensual de cobertura](cobertura_mensual_2018_2026.csv) · [Filas originales CNBS y derivación de movimientos](../../v3/data/source_monthly_audit.csv)

## Diagnóstico de agosto y septiembre

El signo del error es pronóstico menos observado. La referencia se toma del mismo mes de 2025 dentro del corte elegible. Las columnas de variación detallan observado 2026 menos 2025 por clase.

| Código | Mes | Seleccionado | Observado | Error firmado | Error absoluto | Referencia anual | Δ Nacional interanual | Δ Extranjera interanual | Z robusto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0613 | agosto | Mismo mes del año anterior | 24,792,772.06 | -19,289,800.28 | 19,289,800.28 | 5,502,971.78 | 25,452,765.45 | -6,162,965.17 | 1.26 |
| 0613 | septiembre | Mismo mes del año anterior | 15,008,908.41 | 20,081,016.84 | 20,081,016.84 | 35,089,925.25 | -30,235,343.63 | 10,154,326.79 | -0.75 |
| 0609 | agosto | Mismo mes del año anterior | 11,438,516.45 | 3,759,541.81 | 3,759,541.81 | 15,198,058.26 | -3,526,790.39 | -232,751.42 | 0.27 |
| 0609 | septiembre | Mismo mes del año anterior | 12,931,496.00 | -1,694,195.68 | 1,694,195.68 | 11,237,300.32 | 1,774,142.38 | -79,946.70 | 0.91 |
| 0618 | agosto | Mismo mes del año anterior | 2,157,213.76 | -1,357,654.37 | 1,357,654.37 | 799,559.39 | 735,520.00 | 622,134.37 | -0.27 |
| 0618 | septiembre | Mismo mes del año anterior | 2,451,274.49 | 709,121.93 | 709,121.93 | 3,160,396.42 | -337,165.25 | -371,956.68 | -0.08 |
| 0604 | agosto | Tendencia + estacionalidad | 27,346,143.45 | 1,821,678.87 | 1,821,678.87 | 24,046,537.65 | 4,192,732.65 | -893,126.85 | 0.07 |
| 0604 | septiembre | Tendencia + estacionalidad | 31,938,262.52 | -2,242,018.83 | 2,242,018.83 | 28,078,546.48 | 328,164.72 | 3,531,551.32 | 2.17 |
| 0608 | agosto | Mismo mes del año anterior | 29,928,505.42 | -2,053,271.67 | 2,053,271.67 | 27,875,233.75 | 1,602,596.15 | 450,675.52 | 1.05 |
| 0608 | septiembre | Mismo mes del año anterior | 27,837,118.91 | -2,317,349.55 | 2,317,349.55 | 25,519,769.36 | 1,237,388.20 | 1,079,961.35 | -0.01 |

### Nacional · auditoría de todos los códigos

| Código | Mes | Modelo | Pronóstico | Observado | Error firmado | Error absoluto | Referencia | Mejora vs. referencia | Z robusto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0601 | agosto | Tendencia + estacionalidad | 20,669,629.34 | 20,465,537.18 | 204,092.16 | 204,092.16 | 38,556,771.42 | 17,887,142.08 | -0.36 |
| 0603 | agosto | Tendencia + estacionalidad | 24,282,421.20 | 19,756,652.88 | 4,525,768.32 | 4,525,768.32 | 24,358,606.16 | 76,184.96 | -0.91 |
| 0604 | agosto | Mismo mes del año anterior | 20,406,233.61 | 24,598,966.26 | -4,192,732.65 | 4,192,732.65 | 20,406,233.61 | 0.00 | 0.38 |
| 0606 | agosto | SARIMA | 10,442,482.00 | 13,558,256.70 | -3,115,774.70 | 3,115,774.70 | 9,818,563.85 | 623,918.15 | 4.41 |
| 0608 | agosto | Tendencia + estacionalidad | 29,220,852.92 | 29,453,475.91 | -232,622.99 | 232,622.99 | 27,850,879.76 | 1,369,973.16 | 1.27 |
| 0609 | agosto | Holt-Winters amortiguado | 12,150,943.39 | 11,214,130.00 | 936,813.39 | 936,813.39 | 14,740,920.39 | 2,589,977.00 | 0.21 |
| 0612 | agosto | Tendencia + estacionalidad | 2,623,704.83 | 3,499,341.66 | -875,636.83 | 875,636.83 | 1,949,212.08 | 674,492.75 | 1.31 |
| 0613 | agosto | Mismo mes del año anterior | -6,323,157.42 | 19,129,608.03 | -25,452,765.45 | 25,452,765.45 | -6,323,157.42 | 0.00 | 1.36 |
| 0615 | agosto | Mismo mes del año anterior | 5,178,024.89 | 7,171,694.85 | -1,993,669.96 | 1,993,669.96 | 5,178,024.89 | 0.00 | 1.13 |
| 0616 | agosto | — | — | — | — | — | — | — | — |
| 0617 | agosto | Tendencia + estacionalidad | 2,454,716.59 | 5,029,510.83 | -2,574,794.24 | 2,574,794.24 | 717,361.71 | 1,737,354.88 | 1.07 |
| 0618 | agosto | Mismo mes del año anterior | 645,645.51 | 1,381,165.51 | -735,520.00 | 735,520.00 | 645,645.51 | 0.00 | -0.36 |
| 0601 | septiembre | Tendencia + estacionalidad | 22,039,262.10 | 21,381,443.87 | 657,818.23 | 657,818.23 | 26,972,982.43 | 4,933,720.33 | -0.16 |
| 0603 | septiembre | Tendencia + estacionalidad | 19,447,401.07 | 22,485,182.76 | -3,037,781.69 | 3,037,781.69 | 19,943,625.93 | -496,224.86 | -0.03 |
| 0604 | septiembre | Mismo mes del año anterior | 24,317,618.23 | 24,645,782.95 | -328,164.72 | 328,164.72 | 24,317,618.23 | 0.00 | 0.20 |
| 0606 | septiembre | SARIMA | 8,890,526.74 | 11,452,173.20 | -2,561,646.46 | 2,561,646.46 | 6,623,094.20 | 2,267,432.54 | 2.28 |
| 0608 | septiembre | Tendencia + estacionalidad | 29,327,083.99 | 25,670,956.86 | 3,656,127.13 | 3,656,127.13 | 24,433,568.66 | -2,418,738.93 | -0.37 |
| 0609 | septiembre | Holt-Winters amortiguado | 11,924,475.54 | 12,506,964.87 | -582,489.33 | 582,489.33 | 10,732,822.49 | 1,191,653.05 | 0.82 |
| 0612 | septiembre | Tendencia + estacionalidad | 2,704,437.12 | 3,333,454.08 | -629,016.96 | 629,016.96 | 2,126,067.06 | 578,370.06 | 0.90 |
| 0613 | septiembre | Mismo mes del año anterior | 42,646,708.86 | 12,411,365.23 | 30,235,343.63 | 30,235,343.63 | 42,646,708.86 | 0.00 | -0.89 |
| 0615 | septiembre | Mismo mes del año anterior | 6,820,947.79 | 12,732,151.00 | -5,911,203.21 | 5,911,203.21 | 6,820,947.79 | 0.00 | 5.55 |
| 0616 | septiembre | — | — | — | — | — | — | — | — |
| 0617 | septiembre | Tendencia + estacionalidad | 2,975,756.18 | 6,500,411.20 | -3,524,655.02 | 3,524,655.02 | 19,079,444.82 | 9,054,378.60 | 1.89 |
| 0618 | septiembre | Mismo mes del año anterior | 1,680,123.20 | 1,342,957.95 | 337,165.25 | 337,165.25 | 1,680,123.20 | 0.00 | -0.41 |

Las dos vintages CNBS distintas retenidas incluyen 18 filas nuevas de Vehículos Automotores en septiembre. El comparador de claves y saldos encontró 0 tipos de cambio para los meses hasta agosto. Julio y agosto coinciden entre las vintages. Para septiembre solo hay una versión de los importes entre las vintages distintas disponibles. Los archivos permiten identificar cambios de importes y limitan cualquier atribución de revisiones anteriores, causas operativas o cambios persistentes.

El diagnóstico compara la mediana y la desviación estándar poblacional de dos ventanas previas de 12 meses con al menos seis valores cada una. El Z robusto usa mediana y MAD de hasta 24 meses previos, con al menos 12 valores y MAD positiva. Se marca como atípico `|Z| ≥ 3.5`. Estas son comparaciones descriptivas, sin inferencia causal ni selección de modelos.

[Casos mensuales con horizontes, origen, referencia, negativos y filas fuente](diagnostico_mensual.csv) · [Cambios entre vintages CNBS](vintages_autos.csv)

## Desempeño presupuestario por horizonte

El conjunto histórico usa únicamente filas de evaluación V3 con objetivo entre abril de 2025 y julio de 2026. Agosto y septiembre se publican en un bloque aparte. Cada comparación exige igualdad de institución, serie, escenario, origen, objetivo, horizonte y corte de ajuste, y exige que el valor del mismo mes del año anterior esté disponible dentro del corte. La elección congelada se hizo en el bloque de desarrollo o aplicó el fallback predefinido. La auditoría conserva la selección y sus fechas. La disponibilidad por origen es simulada a partir del snapshot retenido. Las vintages disponibles no permiten reconstruir la fecha de primera publicación de cada fila.

El MAE y el sesgo usan pares idénticos. La mejora es MAE de Seasonal Naive menos MAE del seleccionado. El WAPE usa la suma de valores absolutos observados y un denominador mínimo de 0.01. Las victorias son pares con menor error absoluto sobre todos los pares, incluidos empates. Se considera empate una diferencia menor o igual a 0.0000001 en la unidad de origen. Los horizontes corresponden a meses desde el origen simulado. El rezago simulado y los pasos efectivos desde el ajuste figuran por separado en el CSV.

[Métricas por clase, horizonte, período y escenario](metricas_historicas.csv) · [Pares y filas fuente](pares_historicos.csv) · [Selección congelada V3](../../v3/models/results/september-2026/model_selection.csv)

| Código | Serie | Modelo | n h1 | n h2 | Mejora MAE h1 | Mejora MAE h2 | Horizontes con mejora | Lectura exploratoria |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0601 | Nacional | Tendencia + estacionalidad | 16 | 16 | 1,908,667.33 | 1,696,932.30 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0603 | Nacional | Tendencia + estacionalidad | 16 | 16 | 887,712.95 | 681,994.49 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0604 | Combinado | Tendencia + estacionalidad | 16 | 16 | 1,341,317.71 | 1,273,770.57 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0604 | Extranjera | Tendencia + estacionalidad | 16 | 16 | 351,113.41 | 257,132.02 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0604 | Nacional | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0606 | Nacional | SARIMA | 16 | 16 | 308,286.29 | 236,925.73 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0608 | Combinado | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0608 | Extranjera | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0608 | Nacional | Tendencia + estacionalidad | 16 | 16 | 170,730.36 | 327,025.65 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0609 | Combinado | Mismo mes del año anterior | 5 | 4 | 0.00 | 0.00 | — | EVIDENCIA_INSUFICIENTE |
| 0609 | Extranjera | Mismo mes del año anterior | 5 | 4 | 0.00 | 0.00 | — | EVIDENCIA_INSUFICIENTE |
| 0609 | Nacional | Holt-Winters amortiguado | 16 | 16 | 751,561.81 | 719,426.49 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0612 | Nacional | Tendencia + estacionalidad | 16 | 16 | 147,727.26 | 155,547.94 | 1, 2, 3, 4, 5, 6, 7 | MODELO_MEJORA_EN_H1_Y_H2 |
| 0613 | Combinado | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0613 | Extranjera | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0613 | Nacional | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0615 | Nacional | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0617 | Nacional | Tendencia + estacionalidad | 16 | 16 | 22,197.01 | -24,566.14 | 1, 3, 4, 5, 6, 7 | CONTRASTAR_CON_REFERENCIA |
| 0618 | Combinado | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0618 | Extranjera | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |
| 0618 | Nacional | Mismo mes del año anterior | 16 | 16 | 0.00 | 0.00 | — | REFERENCIA_ESTACIONAL_EVALUADA |

El criterio exploratorio exige 12 meses objetivo distintos en cada horizonte corto h1 y h2. Si el seleccionado es Seasonal Naive, se presenta como referencia evaluada. Si otro modelo mejora en ambos horizontes, puede mostrarse el modelo junto con la referencia. Con resultados mixtos o peores se recomienda contrastar y conservar la referencia como ancla. El filtro es descriptivo, sensible al escenario y a muestras superpuestas en horizontes largos. No estima significancia ni aptitud para compromisos presupuestarios.

[Elegibilidad presupuestaria exploratoria y sensibilidad al rezago](presupuesto_exploratorio.csv)

## Contraste de procedimientos para el combinado

En las filas con cobertura completa, el directo estima el historial pareado y la suma usa los pronósticos separados. La columna Nacional conserva su alcance específico. El contraste presenta el efecto de la estrategia sin cambiar el método por su resultado en estos dos casos.

| Código | Mes | Nacional | Directo combinado | Suma de componentes | Directo menos suma |
| --- | --- | --- | --- | --- | --- |
| 0604 | agosto | 20,406,233.61 | 29,167,822.32 | 25,607,024.22 | 3,560,798.10 |
| 0608 | agosto | 29,220,852.92 | 27,875,233.75 | 29,245,206.91 | -1,369,973.16 |
| 0609 | agosto | 12,150,943.39 | 15,198,058.26 | 12,608,081.26 | 2,589,977.00 |
| 0613 | agosto | -6,323,157.42 | 5,502,971.78 | 5,502,971.78 | 0.00 |
| 0618 | agosto | 645,645.51 | 799,559.39 | 799,559.39 | 0.00 |
| 0604 | septiembre | 24,317,618.23 | 29,696,243.69 | 29,712,748.67 | -16,504.98 |
| 0608 | septiembre | 29,327,083.99 | 25,519,769.36 | 30,413,284.69 | -4,893,515.33 |
| 0609 | septiembre | 11,924,475.54 | 11,237,300.32 | 12,428,953.37 | -1,191,653.05 |
| 0613 | septiembre | 42,646,708.86 | 35,089,925.25 | 35,089,925.25 | 0.00 |
| 0618 | septiembre | 1,680,123.20 | 3,160,396.42 | 3,160,396.42 | 0.00 |
| 0604 | octubre | 20,953,268.37 | 31,754,518.53 | 27,988,026.32 | 3,766,492.21 |
| 0608 | octubre | 30,931,070.51 | 26,285,828.74 | 31,891,104.66 | -5,605,275.92 |
| 0609 | octubre | 11,359,333.67 | 7,722,798.47 | 11,344,737.86 | -3,621,939.39 |
| 0613 | octubre | 11,183,931.30 | 22,823,127.83 | 22,823,127.83 | 0.00 |
| 0618 | octubre | 1,412,276.12 | 1,343,772.11 | 1,343,772.11 | 0.00 |

## Lectura para la Cámara de Aseguradoras

[Interpretación de los errores, alcance presupuestario y límites](interpretacion.md)

El manifiesto de la Fase 6 conserva los hashes de insumos y entregables. La auditoría del reporte anterior y los artefactos de V1/V2/V3 se verifican antes de generar resultados. La generación es local y no ejecuta ajustes.

[Manifiesto de Fase 6](manifest.json) · [Auditoría anterior](../august-october-2026/manifest.json) · [Instrucciones de reproducción](README.md)
