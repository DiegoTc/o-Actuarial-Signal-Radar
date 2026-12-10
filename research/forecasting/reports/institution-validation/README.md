# Reproducción local de la Fase 6

Desde la raíz del repositorio:

```sh
PYTHONPATH=.:actuarial-engine python3 research/forecasting/reports/august-october-2026/validate_institutions.py --output /tmp/asr-fase-6
```

El generador comprueba los hashes de los artefactos congelados y requiere las dos vintages CNBS ya retenidas. El valor por defecto busca el CSV de octubre de 2026 en el directorio local del repositorio hermano y la vintage de noviembre en `.local/forecast-v3-monitoring/snapshots/`. Las rutas se pueden indicar con `--legacy-raw` y `--retained-raw`. Las dos entradas deben coincidir con los hashes del [manifiesto de auditoría anterior](../august-october-2026/manifest.json).

Omite `--output` para actualizar esta carpeta. El API local lee esos CSV y publica los resúmenes y comparaciones en **Forecast V3 → Resumen ejecutivo ago–oct 2026**. Los [resultados del reporte](reporte_fase_6.md) incluyen el detalle cuantitativo y la [interpretación para la Cámara](interpretacion.md). Las cifras del reporte ejecutivo anterior quedan archivadas en su carpeta original.
