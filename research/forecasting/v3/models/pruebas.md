# Ejecuciones de validación

| Ejecución | Resultado | Registro exacto |
|---|---|---|
| Suite base en Docker con artefactos de soporte originales montados en solo lectura | **313 aprobadas** | [base.txt](validacion/base.txt) |
| Suites de investigación V1, V2, monitoreo, V3 Fase 1 y pruebas unitarias V3 Fase 2 | **145 aprobadas**, 1 prueba de artefactos ejecutada por separado, 36 avisos existentes de Matplotlib/NumPy | [research-and-unit.txt](validacion/research-and-unit.txt) |
| Validación del experimento publicado | **1 aprobada**, 8 pruebas unitarias ya ejecutadas | [published-artifacts.txt](validacion/published-artifacts.txt) |
| Instancias independientes de cálculo y conciliación del CSV jerárquico | **20 CSV iguales salvo la hora de ejecución real** y **1,906 agregados coherentes** con sus filas individuales | [reproduction-and-coherence.txt](validacion/reproduction-and-coherence.txt) |
| Conservación V1/V2, monitoreo y verificación de datos Fase 1 | **Aprobada** | [frozen-and-sources.txt](validacion/frozen-and-sources.txt) |

En conjunto son **459 pruebas aprobadas**, de las cuales **9** son nuevas de esta fase. Las pruebas cubren exclusión de datos futuros y revisión del rezago, valores negativos y faltantes, identidad institucional, selección con pares comparables, métricas con denominadores no válidos, reconciliación, intervalos y verificación de hashes congelados. El verificador del experimento recorre las predicciones exportadas y comprueba fechas, elegibilidad, intervalos, exclusiones y SHA-256.

Las pruebas utilizaron los entornos existentes de producción local y de investigación. La suite base no escribe los artefactos históricos.
