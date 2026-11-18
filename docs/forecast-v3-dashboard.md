# Forecast V3 en el dashboard

La sección [Forecast V3](http://127.0.0.1:3303/research/forecast-v3) presenta los resultados guardados de la fase 2. La [vista de Forecast original](http://127.0.0.1:3303/research/forecast) conserva el horizonte Nacional de agosto de 2026 a febrero de 2027, su monitoreo archivado y los documentos originales de metodología V1/V2. Esta rama incluye una vista de solo lectura de esos artefactos. El visor anterior de investigación, con sus importaciones locales opcionales, queda en su propia copia de trabajo.

## API y artefactos

Todos los endpoints son GET. Las respuestas públicas contienen `schema_version: 1`. Railway usa la misma autenticación que el resto de la API y Cloudflare hace el transporte autenticado desde el Worker.

| Ruta | Parámetros | Respuesta |
|---|---|---|
| `/api/forecast/v3/metadata` | — | Snapshot, SHA-256, fecha de ejecución, corte, siete períodos y estado metodológico |
| `/api/forecast/v3/market` | `series`, `scenario` | Observado, pronóstico directo, intervalos, evaluación, calidad y cobertura |
| `/api/forecast/v3/institutions` | — | Códigos CNBS, nombres y rango histórico |
| `/api/forecast/v3/institution` | `code` obligatorio, `series`, `scenario` | Observado, modelo y elegibilidad, pronósticos, intervalos y métricas |
| `/api/forecast/v3/comparison` | `series`, `scenario` | Métricas jerárquicas de evaluación en la misma muestra o estado sin comparación |
| `/api/forecast/legacy` | `model`, `scenario` | Forecast V1, monitoreo archivado y comparación de robustez V2 |

`series` acepta `Nacional`, `Extranjera`, `Combinado`. `scenario` acepta `reporting_cutoff` y `lag_aware`. Los valores por defecto son Nacional y Reporting cutoff. Un filtro inválido devuelve 400, un código inexistente 404 y un artefacto ausente o alterado 503. La API preserva los nulos, los importes negativos y los cortes de entrenamiento del experimento.

El adaptador ancla el SHA-256 de los manifiestos y comprueba los hashes de cada archivo registrado antes de servirlo. En V3 usa `experimental_observations.csv`, `direct_market_forecasts.csv`, `forecasts_by_institution.csv`, `metrics_selected_models.csv`, `coverage_and_volatility.csv`, `model_selection.csv`, `hierarchy_comparison_matched.csv` y `hierarchy_coverage_and_exclusions.csv`. El mercado principal sale del CSV **directo**. Las métricas de intervalos de la vista corresponden al modelo, escenario y serie elegidos. El adaptador usa la biblioteca estándar de Python y herramientas de lectura. Los CSV extensos de backtesting y de predicciones jerárquicas individuales no hacen falta para servir estas vistas.

## Validación local

Desde la raíz de este worktree. Para el dashboard base se necesitan los archivos históricos guardados de `data/processed`, excluidos de Git. Si faltan, copia el contenido desde la copia de trabajo original que ya servía el dashboard. Los artefactos de Forecast se incluyen en la rama.

```sh
mkdir -p data/processed
cp -R /ruta/al/Actuarial-Signal-Radar/data/processed/. data/processed/
DASHBOARD_LOCAL_PORT=3303 docker compose -p asr-forecast-v3 up -d --build
DASHBOARD_LOCAL_PORT=3303 docker compose -p asr-forecast-v3 run --rm app pytest -q
curl -fsS 'http://127.0.0.1:3303/api/forecast/v3/market?series=Nacional&scenario=lag_aware'
cd frontend
npm ci
npm run typecheck
npm test
DASHBOARD_TEST_URL=http://127.0.0.1:3303 RUN_LIVE_VALIDATION=0 npx playwright test --workers=2
```

Abre `/research/forecast-v3` en el puerto local. Prueba Nacional y Lag-aware, el código histórico 0616, la advertencia de Combinado y la comparación jerárquica Nacional. Las pruebas de navegador usan el binario de Chrome indicado en la configuración de Playwright y guardan cuatro capturas en `.local/forecast-v3/screenshots`.

## Resultado de la verificación local

| Verificación | Resultado |
|---|---|
| Pytest en Docker | 330 aprobadas, incluidas 17 de Forecast |
| Pruebas unitarias frontend y typecheck | 27 aprobadas y TypeScript correcto |
| Chrome / Playwright con la API local | 18 aprobadas, 2 pruebas de integración en vivo omitidas. Incluye el gráfico y su tooltip, las vistas móvil y escritorio, los filtros, los nulos y el original V1/V2. |
| Pasarelas Cloudflare | 9 pruebas aprobadas |
| Builds | Next.js en Docker, imagen del bundle de Railway y bundle local de OpenNext aprobados |
| Imagen Railway en local | Endpoint de salud correcto. Rutas de Forecast autenticadas y verificadas. Bibliotecas estadísticas ausentes de la imagen de servicio. |
| Integridad de investigación | Coinciden todos los hashes de los resultados V3 y las referencias congeladas V1/V2. |

Capturas locales: `mercado-nacional.png`, `aseguradora-movil.png`, `comparacion-nacional.png` y `combinado-provisional.png` en `.local/forecast-v3/screenshots`.

## Preparación y rollback de producción

**Railway primero.** El generador normalmente usado valida Forecast y copia únicamente el conjunto permitido a `.local/railway/build/research/`. La imagen del contexto generado incorpora ese subdirectorio. Conserva las variables existentes, incluido `DASHBOARD_BACKEND_TOKEN` y el `PORT` asignado. El adaptador no requiere variables nuevas.

```sh
# Preparación local
python3 deployment/railway/prepare_bundle.py
docker build -t asr-forecast-v3-railway-check .local/railway/build

# Publicación futura, solo cuando se autorice
railway up .local/railway/build --path-as-root --no-gitignore \
  --project "$RAILWAY_PROJECT_ID" --service "$RAILWAY_SERVICE_ID" \
  --environment production --detach
```

**Cloudflare después.** El frontend requiere una nueva versión del Worker para publicar las páginas y habilitar las rutas GET de Forecast en la pasarela. Conserva `PUBLIC_BACKEND_URL` y el secreto `DASHBOARD_BACKEND_TOKEN`. El navegador no recibe ese secreto. Preparar el build local con dependencias instaladas en `frontend/` y `cloudflare/`.

```sh
# Build local
npm --prefix frontend ci
npm --prefix cloudflare ci
npm --prefix cloudflare run build:production

# Publicación futura, solo cuando se autorice
npm --prefix cloudflare run deploy:production
```

Antes de publicar guarda el ID de la versión activa del Worker y el ID del despliegue saludable de Railway. Comprueba con autenticación los endpoints de mercado, aseguradora y versión original en Railway antes de activar el Worker. Comprueba después los mismos endpoints y las páginas en el dominio público.

Si hay que revertir ambos, restaura primero el Worker anterior con `npx wrangler rollback <VERSION_ID> --config ../.local/cloudflare/frontend/wrangler.jsonc` desde `cloudflare/`. Luego restaura el despliegue verificado de Railway en **Service → Deployments → Rollback**, si sigue retenido. Verifica `/health` y los endpoints anteriores. [Comando de rollback en Cloudflare](https://developers.cloudflare.com/workers/wrangler/commands/workers/#rollback) · [Rollback en Railway](https://docs.railway.com/deployments/deployment-actions#rollback)

La versión fijada de Next.js en la rama base, 16.4.2, aparece en dos avisos de seguridad moderados detectados por `npm audit --omit=dev`. Antes de publicar conviene actualizar a una versión corregida y repetir los builds y las pruebas. [GHSA-mfr8-8qww-v76h](https://github.com/advisories/GHSA-mfr8-8qww-v76h) · [GHSA-vc7v-qv4w-wrv8](https://github.com/advisories/GHSA-vc7v-qv4w-wrv8)

## Límites visibles

Extranjera conserva la unidad publicada y Combinado permanece provisional. El agregado usa el panel reportado, con el padrón legal completo pendiente de verificación. El lag simulado indica elegibilidad retrospectiva. Los intervalos disponibles son exploratorios y se conservan los huecos de calibración. En el escenario Nacional al corte observado la cobertura empírica de los intervalos queda por debajo de la nominal.
