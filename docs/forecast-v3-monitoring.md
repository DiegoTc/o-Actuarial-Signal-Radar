# Forecast V3 · Actualización mensual y monitoreo local

El seguimiento compara la publicación oficial de **Siniestros** con la corrida V3 de corte septiembre de 2026. La consulta usa el recurso `b36f83a9-d763-41da-809b-7e379fac990f` y la metadata oficial del conjunto. [CNBS · recurso Siniestros](https://datos.cnbs.gob.hn/dataset/primas-y-siniestros/resource/b36f83a9-d763-41da-809b-7e379fac990f)

## Ejecutar

El [runbook de main](RUNBOOK.md#actualizar-siniestros-de-la-cnbs) describe la restauración del registro, la inicialización con el snapshot exacto de septiembre y las consultas siguientes. Usa Python con la zona horaria de Honduras disponible.

`--store` permite usar un registro aislado. El dashboard local lee `.local/forecast-v3-monitoring/`. Abre [Forecast V3](http://127.0.0.1:3305/research/forecast-v3) y elige **Seguimiento de pronósticos**. Refresca la página después de cada consulta.

## Registro y criterios

- `snapshots/<sha256>/` guarda los bytes de Siniestros, metadata y primer recibo por contenido. `checks/<id>/` conserva cada consulta exitosa y su comparación, incluso con bytes idénticos. `versions/<id>.json` conserva evaluaciones separadas y `state.json` publica en un solo paso el puntero y los hashes.
- Una descarga idéntica actualiza la constancia de consulta y reutiliza el snapshot y la versión vigente. Un cambio de orden o formato sin cambios de interés guarda evidencia de la descarga. El primer arranque genera una base de seguimiento local usando el snapshot congelado, con las observaciones pendientes marcadas.
- Las revisiones identifican fecha, código, clasificación monetaria y saldo anterior y actual. Una revisión de saldo en un mes puede cambiar su movimiento y el del mes siguiente. Cada versión guarda los cambios del período y de cobertura. Los códigos se mantienen separados y los faltantes quedan nulos.
- Para mercado se comparan los pronósticos directos congelados con importes oficiales de la misma cohorte de reportantes. Un cambio de composición o una contribución bloqueada excluye el cálculo de error. Los importes individuales combinados requieren ambos componentes. Combinado sigue siendo HNL equivalente provisional. Nacional conserva HNL y Extranjera conserva la unidad publicada. La valoración cambiaria puede influir en los movimientos de saldos acumulados.
- El error firmado es pronosticado menos observado. El porcentaje absoluto divide por el valor absoluto observado con umbral 0.01. La cobertura de intervalo se informa solo para límites disponibles. Los dos escenarios conservan sus puntos congelados y los resultados muestran por separado la recepción real y la elegibilidad bajo el rezago simulado.
- La interfaz solo lee el estado por `GET /api/forecast/v3/monitoring` en entorno local. Elegir CLI permite una consulta explícita con recibos verificables y evita incorporar un ejecutor o permisos de escritura al dashboard. El registro permanece en `.local/forecast-v3-monitoring`, excluido de Git.

## Pruebas locales

Usa los [comandos de prueba del runbook](RUNBOOK.md#pruebas-y-otros-procedimientos).

Las pruebas unitarias de actualización usan snapshots de prueba en directorios temporales. Playwright verifica el estado oficial local y usa una respuesta simulada únicamente para ejercitar la interfaz de errores y revisiones cuando todavía no hay resultados oficiales en el horizonte.

## Verificación histórica de entrega

La consulta oficial del **18 de noviembre de 2026 a las 11:31:41**, hora de Honduras, recibió 17,649 filas y mantuvo como último cierre el **30 de septiembre de 2026**. El SHA-256 coincidió con el retenido de septiembre. Se incorporaron cero observaciones, se detectaron cero revisiones y se conservó la versión base. De los pronósticos con valor, quedaron pendientes 42 de mercado y 294 por aseguradora, repartidos entre los dos escenarios.

Pasaron **336 pruebas de backend**, **27 unitarias frontend** y **20 de navegación en Chrome**. Las dos pruebas en vivo de AMD/Evolus se omitieron. Pasaron TypeScript, el build en Docker y la verificación de los resultados congelados V1/V2/V3. La captura oficial está en `.local/forecast-v3-monitoring/screenshots/seguimiento-mercado.png` y la consulta quedó registrada en `.local/forecast-v3-monitoring/checks/`.
