# Calidad y cobertura de Siniestros V3

El dataset cubre **105 meses**, de enero de 2018 a septiembre de 2026. Incluye **12 códigos históricos**, **1,155 filas institución-mes** y **1,841 registros fuente** del ramo, de los cuales 1,155 son Nacional y 686 Extranjera. Los datasets tienen claves de salida únicas. Se verificó que los 105 agregados de cada clase sean exactamente la suma de sus contribuyentes elegibles.

| Control | Nacional | Extranjera |
|---|---:|---:|
| Saldos fuente duplicados en la clave | 0 | 0 |
| Movimientos negativos preservados | 19 | 71 |
| Registros bloqueados por falta de saldo previo del mismo código y moneda | 1 | 7 |
| Códigos con meses faltantes entre su primera y última observación | 0 | 5 |
| Meses de mercado con cobertura parcial respecto a reportantes del mes anterior o por bloqueos | 1 | 12 |
| Códigos con al menos 48 observaciones consecutivas utilizables hasta septiembre de 2026 | 11 | 5 |

El umbral descriptivo de **48 meses consecutivos hasta el último corte** se adoptó para evaluar disponibilidad de historia estacional de cara a V3, en línea con el mínimo de entrenamiento de V2, que evaluaba el mercado. Aún falta validar la idoneidad predictiva de cada serie. El filtro por Extranjera mide historia utilizable en la unidad publicada, pendiente de confirmación.

- **Nacional.** Cumplen 0601, 0603, 0604, 0606, 0608, 0609, 0612, 0613, 0615, 0617 y 0618. El código histórico 0616 termina antes del corte y se conserva separado de 0618. El primer registro Nacional de 0618 carece de predecesor de ese código.
- **Extranjera.** Cumplen 0604, 0608, 0609, 0613 y 0618. Presentan huecos internos 0606, 0608, 0609, 0615 y 0616. Los meses exactos, las rachas y los códigos sin observaciones de esta clase están en el [CSV de cobertura](data/institution_coverage.csv).
- **Cambios de etiqueta.** Tres institución-mes llevan la bandera de cambio de nombre dentro del mismo código. Los nombres históricos y los códigos de la fuente se conservan.
- **Octubre.** Cero filas del 31 de octubre en el recurso oficial y cero dentro del ramo. La prueba de octubre comprueba la regla con datos sintéticos de test; los datasets entregados solo contienen observaciones oficiales.
- **Agregación.** El mercado usa contribuyentes elegibles de cada clase para cada mes. `missing_since_prior_month`, `blocked_codes` y las banderas identifican cambios de cobertura. El agregado puede representar un subconjunto del mercado para un mes y clase. `combined_monthly_HNL` queda vacío mientras siga pendiente la [validación monetaria](moneda.md).

La base está preparada para diseñar los experimentos V3 en Nacional, con cobertura explícita. Extranjera queda disponible para análisis de calidad y exploración provisional. La validación de su unidad y del tratamiento cambiario sigue pendiente antes de modelar un total combinado de mercado en HNL. [Reporte reproducible de calidad](data/quality.json)
