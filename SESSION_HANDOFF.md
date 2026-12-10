# Estado de sesión · 2026-12-09 (Honduras)

## Rama y Git

- Rama principal: `main` en `DiegoTc/o-Actuarial-Signal-Radar`. Worktree operativo en esta máquina: `o-Actuarial-Signal-Radar-integrated`. El [runbook](docs/RUNBOOK.md) funciona desde un checkout de `main` con los insumos locales retenidos.
- GitHub confirmó en `main` el merge `0bbb706` y el runbook independiente `dd55d8d`. El merge preserva V1/V2, los commits de datos, modelos, dashboard, monitoreo e incertidumbre V3, y la validación institucional hasta `9a098f5`. El resumen con cuatro tablas se implementó en `30f9c08`.
- Publicación por push normal. GitHub informó que `main` carecía de protección activa y de reglas efectivas. Este registro documenta la verificación del merge publicado. Los commits anteriores siguen accesibles y los worktrees se conservaron.

## Verificado

- El [resumen ejecutivo local](http://127.0.0.1:3305/research/forecast-v3/resumen-ejecutivo) abre en octubre de 2026. Muestra cuatro tablas con mes y escala comunes. Agosto y septiembre conservan el backtest archivado. Octubre usa la evaluación verificada del monitor para los campos observados y errores. El desempeño histórico se conserva en la misma vista.
- El registro `.local/forecast-v3-monitoring/` contiene el corte oficial **2026-10-31**. El recibo `cnbs-20261210T030936855189Z-fa415d496664` corresponde a la descarga del 9 de diciembre en Honduras. Retuvo 17.853 filas, 204 nuevas, sin revisiones históricas detectadas. La evaluación contiene 48 comparaciones entre ambos escenarios. La consulta de integración `cnbs-20261210T033106716132Z-fa415d496664` devolvió bytes idénticos y reutilizó la evaluación de octubre.
- Se verificaron 130 archivos de salida contra sus manifiestos, los bundles del API y los hashes de los dos snapshots y evaluaciones retenidos. El código reutiliza los puntos archivados. El cambio se limita a la lectura de resultados y su presentación.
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
| `DASHBOARD_LOCAL_PORT=3306 docker compose -p asr-forecast-v3-integrated exec -T app pytest -q` | 350 aprobadas en el stack de integración |
| `npm ci`, `npm test` y `npm run typecheck` desde `frontend/` | 27 aprobadas y TypeScript correcto |
| `DASHBOARD_TEST_URL=http://127.0.0.1:3306 RUN_LIVE_VALIDATION=0 npx playwright test --workers=2` | Chrome: 23 aprobadas, 2 pruebas en vivo omitidas |
| Repetición en el puerto 3305 de `forecast-executive.spec.ts` y `forecast-monitoring.spec.ts` | Chrome: 3 aprobadas |
| `node --test cloudflare/tests/production-gateway.test.mjs` | 5 aprobadas |
| Build Docker Compose y consulta local | API y frontend integrados activos como `asr-forecast-v3-integrated` en el puerto 3305. Ruta ejecutiva HTTP 200. |

La validación corresponde al runtime local de Forecast V3. Las integraciones públicas y la inferencia en vivo quedan fuera de este registro de pruebas.

## Pendientes y siguiente paso

- Bloqueos operativos de esta entrega: ninguno observado. Sigue pendiente la confirmación documental de la unidad de Extranjera y del tratamiento cambiario por fila. El combinado conserva su calificación provisional.
- El worktree anterior `o-Actuarial-Signal-Radar` conserva cambios sin commit del visor experimental y la validación SARIMA. Su HEAD sí es ancestro de `main`. Los borradores quedan pendientes de revisión separada.
- La auditoría de dependencias de producción reportó Next.js con severidad moderada. La integración mantuvo el lockfile existente.
- Próxima consulta mensual: ejecutar el [runbook](docs/RUNBOOK.md) y revisar la constancia y la evaluación en **Forecast V3 → Seguimiento de pronósticos**. El resumen ejecutivo se mantiene en agosto–octubre de 2026. Para reproducir el mismo estado local en otro worktree se necesita el registro retenido con sus recibos y hashes.
