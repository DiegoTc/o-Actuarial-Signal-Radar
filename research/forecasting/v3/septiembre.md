# Conciliación del 30 de septiembre de 2026

Fuente oficial de Siniestros, filtro exacto **Seguros Generales → Vehículos Automotores**, por código institucional y clase de moneda. El snapshot de septiembre ya registrado como `cnbs-2026-09-observed` y la nueva descarga V3 tienen el mismo SHA-256 completo, `aff0f5a280c116ce3562fe08037eaceceade3ef171fd15bd61087e24c07cc791`. El snapshot congelado del **3 de octubre** tiene SHA-256 `7b92116c301279b38fc2fa1c6d531e5a2d8000466f0a9bf716e1a51144e4e5c5` y aporta los saldos de agosto. Ese corte termina el 31 de agosto. [Recibos y hashes](data/provenance.json)

| Clase | Acumulado a agosto | Acumulado a septiembre | Diferencia de septiembre |
|---|---:|---:|---:|
| Nacional | 1,198,916,823.55 | 1,353,379,667.52 | 154,462,843.97 |
| Extranjera, unidad publicada | 85,236,191.60 | 99,501,332.22 | 14,265,140.62 |
| Suma aritmética, unidad combinada pendiente | 1,284,153,015.15 | 1,452,880,999.74 | **168,727,984.59** |

Las 11 claves Nacional y siete Extranjera de septiembre tienen el mismo código, clasificación y saldo previo elegible en agosto. A precisión de centavos, cada diferencia se reproduce a partir del par de registros indicado en [el CSV de conciliación](data/september_reconciliation.csv). Las filas documentan el saldo original, el saldo previo, la diferencia, la fecha, la clase, el identificador y el snapshot. El contraste entre la descarga nueva y el corte del 3 de octubre muestra **18 claves nuevas** dentro del ramo, todas de septiembre, **cero bajas y cero revisiones** de saldo o etiqueta en claves compartidas.

| Código | Aseguradora en septiembre | Saldo nacional | Movimiento nacional | Saldo extranjero | Movimiento extranjero |
|---|---|---:|---:|---:|---:|
| 0601 | Seguros Davivienda | 175,714,936.28 | 21,381,443.87 | — | — |
| 0603 | Mapfre Seguros | 209,373,826.89 | 22,485,182.76 | — | — |
| 0604 | Ficohsa Seguros | 218,811,596.91 | 24,645,782.95 | 48,481,799.55 | 7,292,479.57 |
| 0606 | Seguros Continental | 94,497,744.64 | 11,452,173.20 | 812,328.29 | 146,950.19 |
| 0608 | Seguros Atlántida | 251,809,287.18 | 25,670,956.86 | 12,246,549.37 | 2,166,162.05 |
| 0609 | Crefisa | 102,328,782.10 | 12,506,964.87 | 4,876,526.30 | 424,531.13 |
| 0612 | Seguros Equidad | 30,070,141.05 | 3,333,454.08 | — | — |
| 0613 | Seguros del País | 148,839,513.46 | 12,411,365.23 | 25,011,907.93 | 2,597,543.18 |
| 0615 | Seguros Lafise | 68,086,567.59 | 12,732,151.00 | 1,950,174.69 | 529,157.96 |
| 0617 | ASRURAL HN | 36,011,707.91 | 6,500,411.20 | — | — |
| 0618 | ASSA CIA. de Seguros | 17,835,563.51 | 1,342,957.95 | 6,122,046.09 | 1,108,316.54 |

## Diferencia con Excel

El acumulado indicado en la captura es **1,453,922,837.74**. Supera en **1,041,838.00** la suma de los saldos publicados para septiembre. El movimiento de la captura, **168,727,984.59**, coincide con la suma de los movimientos de ambas clases. Si las dos cifras de la captura provienen del mismo alcance y el movimiento se obtuvo por resta, el acumulado de agosto implícito en Excel sería **1,285,194,853.15**, también **1,041,838.00** por encima del agregado CNBS. La coincidencia del movimiento permite localizar la discrepancia en el nivel de los acumulados bajo ese supuesto.

La auditoría de las filas de agosto y septiembre por institución y moneda no encontró un saldo individual del ramo de **±1,041,838.00**. Los dos CSV con septiembre tienen los mismos bytes y agosto permanece igual entre los cortes conciliados. Se encontró una exportación local de Siniestros en Excel cuyo último mes es agosto, sin las cifras de la captura. El libro de la captura y sus fórmulas o filtros siguen pendientes. La causa exacta no puede atribuirse a una institución, clasificación o ajuste específico con la evidencia disponible. [Registros conciliados](data/september_reconciliation.csv) · [Identificación del Excel examinado](evidence.json)
