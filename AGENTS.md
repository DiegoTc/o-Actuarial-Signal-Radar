# Instrucciones para Actuarial Signal Radar

1. Al iniciar, lee [SESSION_HANDOFF.md](SESSION_HANDOFF.md), [README.md](README.md) y el [índice documental](docs/README.md). Consulta los documentos técnicos enlazados que correspondan a la tarea.
2. Antes de editar, comprueba la raíz y el worktree, la rama, HEAD, `git status`, los cambios existentes y el estado real de los servicios y datos afectados. Revisa los commits y scripts pertinentes. Preserva los cambios ajenos y evita confundir los distintos worktrees.
3. Preserva los pronósticos, manifiestos, snapshots y demás resultados congelados. Para una actualización mensual usa el monitor de [RUNBOOK.md](docs/RUNBOOK.md). Cualquier reproducción autorizada debe usar los insumos exactos y un directorio de salida nuevo.
4. Ejecuta las pruebas pertinentes y registra comandos, resultados, omisiones y fallos. Comprueba en el runtime el flujo que cambió, incluido Chrome si se modifica el dashboard.
5. Actualiza solo las páginas de documentación afectadas. Enlaza la fuente canónica y conserva los informes históricos con su fecha y alcance.
6. Al terminar cada tarea, actualiza `SESSION_HANDOFF.md` con rama, commit de implementación, cambios, pruebas, runtime, pendientes, bloqueos, siguiente paso y estado de commit/push. Distingue lo visto en esta sesión de lo registrado anteriormente.
7. Distingue hechos verificados, hipótesis y propuestas. Cita archivos, commits o recibos que respalden los resultados. Distingue corte, fecha de ejecución y disponibilidad simulada.
8. Mantén el alcance. Evita nuevas fases, modelos, ajustes, predicciones o decisiones arquitectónicas salvo que la tarea los requiera. Mantén los códigos, nulos, negativos, unidades y reglas de cobertura del proyecto.
9. Nunca expongas secretos en código, documentación, Git ni salidas. Usa los ejemplos de variables y archivos locales ignorados. Conserva fuera de Git los datos crudos, recibos operativos, credenciales y artefactos locales ignorados.
10. Si se solicita un perfil de Chrome, verifica su ventana con las herramientas de escritorio. Distingue el perfil de Chrome de la cuenta o rol de AWS. Antes de ejecutar AWS CLI, presenta el comando, perfil/cuenta, región y si consulta o modifica recursos. Espera confirmación explícita y solicita aprobación técnica si hacen falta permisos adicionales.
