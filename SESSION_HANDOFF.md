# Estado de sesión · 2026-12-09 (Honduras)

## Rama y Git

- Worktree operativo `o-Actuarial-Signal-Radar-v3-uncertainty`, rama `research/claims-forecast-institution-validation`. La genealogía de datos, modelos, dashboard, monitoreo y auditoría está en el [historial](docs/CHANGELOG.md). Las ramas y worktrees anteriores conservan sus propios cortes.
- Commit de implementación `30f9c08` sobre `fcbded9`. La documentación y este handoff se registran en el commit siguiente. Ambos son locales. Sin push ni despliegue remoto.

## Verificado

- El [resumen ejecutivo local](http://127.0.0.1:3305/research/forecast-v3/resumen-ejecutivo) abre en octubre de 2026. Muestra cuatro tablas con mes y escala comunes. Agosto y septiembre conservan el backtest archivado. Octubre usa la evaluación verificada del monitor para los campos observados y errores. El desempeño histórico se conserva en la misma vista.
- El registro `.local/forecast-v3-monitoring/` contiene el corte oficial **2026-10-31**. El recibo `cnbs-20261210T030936855189Z-fa415d496664` corresponde a la descarga del 9 de diciembre en Honduras. Retuvo 17.853 filas, 204 nuevas, sin revisiones históricas detectadas. La evaluación contiene 48 comparaciones entre ambos escenarios. Esta sesión comprobó el recibo, los hashes y la vista con el registro existente.
- Se verificaron los bundles congelados y los hashes de los snapshots y evaluaciones retenidos. El código reutiliza los puntos archivados. El cambio se limita a la lectura de resultados y su presentación.
- El [Google Sheets de referencia](https://docs.google.com/spreadsheets/d/1dtBpxlRsP7eZ8lLSRj6rL2Mk53U175sqwTEU9i9Km58/edit) se consultó en modo lectura para identificar los cuatro bloques y las etiquetas de cobertura.

| Control de octubre en `reporting_cutoff` | Pronóstico | Observado | Error absoluto % |
|---|---:|---:|---:|
| Mercado Nacional, HNL | 156.301.899,03 | 167.492.374,49 | 6,68 % |
| Mercado combinado, HNL equivalente provisional | 173.778.055,27 | 181.636.551,22 | 4,33 % |
| Continental Nacional, HNL · PARCIAL | 10.405.708,26 | 11.336.422,53 | 8,21 % |
| Lafise Nacional, HNL · PARCIAL | 6.370.956,18 | 9.283.607,75 | 31,37 % |

Continental y Lafise tienen observado combinado de octubre. Sus campos de pronóstico y error combinados están vacíos según la [regla de cobertura](docs/DECISIONS.md).

## Pruebas y runtime

| Comprobación | Resultado |
|---|---|
| `DASHBOARD_LOCAL_PORT=3305 docker compose -p asr-forecast-v3-uncertainty exec -T app pytest -q` | 350 aprobadas |
| `npm test` y `npm run typecheck` desde `frontend/` | 27 aprobadas y TypeScript correcto |
| `DASHBOARD_TEST_URL=http://127.0.0.1:3305 npx playwright test tests/forecast-executive.spec.ts --workers=1` | 1 aprobada en Chrome. Validó valores de las cuatro tablas, 12 códigos en cada tabla institucional, cobertura parcial, escala, septiembre y ancho móvil. |
| Build Docker Compose y consulta local | API y frontend activos. Ruta ejecutiva HTTP 200. |

La validación corresponde al runtime local de Forecast V3. Las integraciones públicas y la inferencia en vivo quedan fuera de este registro de pruebas.

## Pendientes y siguiente paso

- Bloqueos operativos de esta entrega: ninguno observado. Sigue pendiente la confirmación documental de la unidad de Extranjera y del tratamiento cambiario por fila. El combinado conserva su calificación provisional.
- Próxima consulta mensual: ejecutar el [runbook](docs/RUNBOOK.md) y revisar la constancia y la evaluación en **Forecast V3 → Seguimiento de pronósticos**. El resumen ejecutivo se mantiene en agosto–octubre de 2026. Para reproducir el mismo estado local en otro worktree se necesita el registro retenido con sus recibos y hashes.
