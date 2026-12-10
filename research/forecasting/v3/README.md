# Actuarial Signal Radar · Siniestros V3, fase 1

Base histórica de Vehículos Automotores para el mercado hondureño y sus aseguradoras. La rama parte de `research/claims-forecast-2026-2027` en `2cf6852`. El corte más reciente consultado el 17 de noviembre de 2026, hora de Honduras, es **30 de septiembre de 2026**. El recurso devolvió 17,649 filas y cero del 31 de octubre de 2026. Se descargó únicamente Siniestros.

| Entregable | Archivo |
|---|---|
| Auditoría de unidad, conversión y valoración | [Auditoría monetaria](moneda.md) |
| Septiembre, saldos por código y diferencia con Excel | [Informe](septiembre.md) · [filas trazables](data/september_reconciliation.csv) · [totales por snapshot](data/september_reconciliation.json) |
| Panel por institución | [institution_monthly.csv](data/institution_monthly.csv) |
| Agregado de contribuyentes del mercado por clase | [market_monthly.csv](data/market_monthly.csv) |
| Cobertura y continuidad por código y clase de moneda | [institution_coverage.csv](data/institution_coverage.csv) |
| Calidad y derivación por registro | [Informe](calidad.md) · [quality.json](data/quality.json) · [source_monthly_audit.csv](data/source_monthly_audit.csv) |
| Evidencia documental, recibos y hashes | [evidence.json](evidence.json) · [provenance.json](data/provenance.json) |
| Resultados de validación | [pruebas.md](pruebas.md) |

## Reutilización del proyecto

- **Adquisición.** `actuarial-engine/ingestion/cnbs.py` aporta los IDs y URL oficiales, la consulta HTTP, la política de redirección, la lectura estricta de CSV, las columnas y los hashes. `make download` invoca el descargador de dos recursos y actualiza sus copias operativas, por lo que V3 usa las funciones que ya implementan la adquisición para guardar únicamente Siniestros en un directorio nuevo por recibo. El original del 3 de octubre se contrastó en modo de lectura.
- **Preparación.** `preprocessing.prepare.prepare_rows` aporta el parsing de fechas, saldos en Decimal, preservación de códigos, ordinales de origen y banderas. `preprocessing.semantics.derive_rows` conserva intacta la derivación autorizada para Nacional y reutiliza `config/cnbs_semantics.json`.
- **Extranjera.** La política y el motor anteriores bloquean este alcance. V3 aplica por separado la diferencia dentro de la misma clave y clase declarada, con unidad original sin verificar y como derivación contable provisional. Reutiliza la resta exacta, la búsqueda del mes anterior y el esquema de clave. El panel preserva ambos importes por separado.
- **Forecast y monitoreo.** Los modelos V1/V2, su registro de monitoreo y su agregado de mercado están limitados al objetivo Nacional. El monitoreo vincula la evaluación a los pronósticos congelados del mercado. La serie V3 por código es una entrada para una fase posterior, que requerirá diseño y validación por institución. Esta fase solo prepara datos.

## Reproducción local

Desde la raíz del repositorio, con Python 3.12. Los bytes y recibos están en `.local/forecasting/v3/snapshots` y las copias documentales en `.local/forecasting/v3/evidence`. El manifiesto identifica cada fuente exacta. La descarga crea un ID nuevo. Para reproducir los resultados publicados se debe usar el snapshot exacto indicado aquí.

```bash
export PYTHONPATH=actuarial-engine
python -m research.forecasting.v3.sources
python -m research.forecasting.v3.build \
  --current .local/forecasting/v3/snapshots/cnbs-20261118T024723051050Z-aff0f5a280c1 \
  --september-reference .local/forecasting/v3/snapshots/cnbs-2026-09-observed \
  --baseline .local/forecasting/v3/snapshots/retained-2026-10-03 \
  --output .local/forecasting/v3/reproduction
python -m pytest -q research/forecasting/v3/test_v3.py
```

El directorio de salida debe ser nuevo. El CSV de auditoría vincula cada importe al ordinal de registro `source_row` contado desde uno después del encabezado, y a `source_id` cuando existe. `source_snapshot` referencia los recibos de procedencia. Los campos vacíos representan ausencia o bloqueo, con su estado documentado. Los importes del CSV conservan la precisión decimal del origen y los informes redondean a centavos.
