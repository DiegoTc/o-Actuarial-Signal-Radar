# Diccionario de datos CNBS y Forecast V3

La [referencia de datos](data-foundation-reference.md#source-schema-and-preparation-contract) mantiene el mapeo completo del CSV, tipos, validación y trazabilidad. El monitor usa el recurso oficial de [Siniestros](https://datos.cnbs.gob.hn/dataset/primas-y-siniestros/resource/b36f83a9-d763-41da-809b-7e379fac990f).

| Campo o concepto | Significado |
|---|---|
| `Fecha Reporte` / `report_date` | Fecha de cierre publicado. La fecha de descarga, la fecha de ejecución del modelo y la disponibilidad simulada son independientes. |
| `CodInstitucion`, `Institucion` | Código como texto con ceros iniciales y nombre publicado. El código integra la clave y se conserva aunque cambie el nombre. |
| `RamoPadre`, `Ramo` | Clasificación del recurso. V3 usa Seguros Generales / Vehículos Automotores. |
| `CodMoneda`, `Moneda` | Clase publicada. Nacional (`1`) se presenta en HNL. Extranjera (`2`) conserva la unidad publicada, cuya interpretación por fila sigue pendiente. |
| `Saldo` / `saldo_reported` | Importe contable acumulado publicado, parseado en Decimal. |
| `saldo_monthly_derived`, `national_monthly`, `foreign_monthly` | Movimiento mensual. Enero toma su saldo. De febrero a diciembre se resta el cierre mensual anterior de la misma clave y clase. Un antecedente ausente o ambiguo bloquea la derivación. Se conservan los negativos. |
| `paired_provisional` / `Combinado` | Suma aritmética de los dos componentes disponibles, rotulada `PROVISIONAL_HNL_EQUIVALENT`. El modelo combinado directo se ajustó a esa serie. El sistema no aplica una conversión adicional. |
| `point`, `observed`, `signed_error`, `absolute_error`, `error_pct` | Pronóstico congelado, movimiento observado, pronóstico menos observado, magnitud absoluta y porcentaje sobre el valor absoluto observado. El monitor deja el porcentaje vacío cuando el denominador es menor que 0,01 y excluye errores de pares no comparables. |
| `quality_flags`, `source_row`, `source_id`, `snapshot` | Banderas, ordinal y registro del origen y recibo de la consulta. Los faltantes quedan nulos o vacíos según el formato. |

La evidencia monetaria y las posibles reclasificaciones o reexpresiones cambiarias se detallan en la [auditoría de moneda V3](../research/forecasting/v3/moneda.md).
