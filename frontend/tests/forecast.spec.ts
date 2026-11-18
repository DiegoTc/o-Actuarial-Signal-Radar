import {test, expect, type Page} from '@playwright/test';
import path from 'node:path';

const base = process.env.DASHBOARD_TEST_URL ?? 'http://127.0.0.1:3000';
const capture = process.env.FORECAST_SCREENSHOTS ?? '../.local/forecast-v3/screenshots';

async function open(page: Page) {
  await page.goto(base + '/research/forecast-v3');
  await expect(page.getByRole('heading', {name: 'Forecast V3 — Siniestros'})).toBeVisible();
  await expect(page.getByRole('heading', {name: 'Mercado reportado por CNBS'})).toBeVisible();
}

test('dashboard navigation, real market values, dates, intervals and chart tooltip', async ({page}) => {
  await page.setViewportSize({width: 1440, height: 1110});
  await page.goto(base);
  await page.getByRole('link', {name: 'Forecast V3', exact:true}).click();
  await expect(page).toHaveURL(/research\/forecast-v3$/);
  const table = page.getByRole('region', {name:'Pronósticos por mes'});
  const october = table.getByRole('row', {name:/2026-10-31/});
  await expect(october).toContainText('L 156,301,899.03');
  await expect(october).toContainText('Retrospectivo');
  await expect(table.getByRole('row', {name:/2027-04-30/})).toBeVisible();
  await expect(page.getByText('69.0%')).toBeVisible();
  await expect(page.getByText('75.4%')).toBeVisible();
  await expect(page.getByText('La cobertura empírica de esta evaluación quedó por debajo')).toBeVisible();
  const surface = page.locator('.forecast-chart .recharts-surface').first();
  await expect(surface).toBeVisible();
  await expect(page.locator('.forecast-chart .recharts-area-area').first()).toBeVisible();
  const point = page.locator('.forecast-chart .recharts-line-dots circle').first();
  await expect(point).toBeVisible();
  await point.hover();
  await expect(page.getByTestId('forecast-tooltip')).toContainText('L 156,301,899.03');
  await expect(page.getByTestId('forecast-tooltip')).toContainText('Intervalo 95%');
  await page.getByRole('heading', {name:'Forecast V3 — Siniestros'}).hover();
  await page.screenshot({path:path.join(capture, 'mercado-nacional.png'), fullPage:true});
  await page.getByLabel('Escenario temporal').selectOption('lag_aware');
  await expect(october).toContainText('L 152,336,322.20');
  await expect(page.getByRole('definition').filter({hasText: /^2026-06-30$/})).toBeVisible();
  await expect(page.getByText('64.3%')).toBeVisible();
  await expect(page.getByText('69.0%')).toHaveCount(0);
});

test('institution selection with exact results, quality and missing data on mobile', async ({page}) => {
  await page.setViewportSize({width:390, height:844});
  await open(page);
  await page.getByRole('button', {name:'Por aseguradora'}).click();
  const select = page.getByLabel('Aseguradora');
  await select.selectOption('0613');
  await expect(page.getByRole('heading', {name:/0613.*SEGUROS DEL PAIS/})).toBeVisible();
  let october = page.getByRole('region',{name:'Pronósticos por mes'}).getByRole('row',{name:/2026-10-31/});
  await expect(october).toContainText('L 11,183,931.30');
  await expect(page.getByText('MAE',{exact:true})).toBeVisible();
  await expect(page.getByText('Movimientos negativos conservados')).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.screenshot({path:path.join(capture, 'aseguradora-movil.png'), fullPage:true});
  await select.selectOption('0616');
  await expect(page.getByRole('heading', {name:/0616.*ASSA/})).toBeVisible();
  await expect(page.getByText('Sin pronóstico disponible.',{exact:true})).toBeVisible();
  await expect(october.getByRole('cell').first()).toHaveText('—');
  await select.selectOption('0618');
  await expect(page.getByRole('heading', {name:/0618.*ASSA/})).toBeVisible();
  await expect(page.getByText(/Seasonal Naive fue la referencia predefinida/)).toBeVisible();
  await select.selectOption('0601');
  await page.getByLabel('Clasificación monetaria').selectOption('Combinado');
  await expect(page.getByText('No hay valores para graficar en esta selección.')).toBeVisible();
});

test('currency filters, missing interval and matched-only hierarchy', async ({page}) => {
  await page.setViewportSize({width:1440, height:1000});
  await open(page);
  await page.getByRole('button',{name:'Comparación de métodos'}).click();
  const methods = page.getByRole('region',{name:'Comparación jerárquica'});
  await expect(methods.getByRole('row',{name:/Top-down/})).toContainText('L 7,');
  await expect(methods.getByRole('row',{name:/Bottom-up/})).toContainText('L 11,');
  await expect(methods.getByRole('row',{name:/Reconciliación/})).toContainText('L 9,');
  await page.screenshot({path:path.join(capture, 'comparacion-nacional.png'), fullPage:true});
  await page.getByLabel('Clasificación monetaria').selectOption('Extranjera');
  await expect(page.getByText('Comparación jerárquica no disponible por cobertura institucional insuficiente')).toBeVisible();
  await expect(methods).toHaveCount(0);
  await page.getByRole('button',{name:'Pronóstico',exact:true}).click();
  await expect(page.getByText(/Unidad publicada por CNBS/).first()).toBeVisible();
  const november = page.getByRole('region',{name:'Pronósticos por mes'}).getByRole('row',{name:/2026-11-30/});
  await expect(november.getByRole('cell').nth(0)).toHaveText('7,936,469.14');
  await expect(november.getByRole('cell').nth(1)).toHaveText('—');
  await expect(november.getByRole('cell').nth(2)).toHaveText('—');
  await page.getByLabel('Clasificación monetaria').selectOption('Combinado');
  await expect(page.getByText('HNL equivalente provisional — pendiente de confirmación de unidad CNBS')).toBeVisible();
  await expect(page.getByText(/Su pronóstico puede diferir/)).toBeVisible();
  await page.screenshot({path:path.join(capture, 'combinado-provisional.png'), fullPage:true});
});

test('original V1/V2 route displays the frozen range and methodology', async ({page}) => {
  await open(page);
  await page.getByRole('link',{name:/Forecast original V1\/V2/}).click();
  await expect(page.getByRole('heading',{name:'Forecast original V1/V2'})).toBeVisible();
  const table = page.getByRole('region',{name:'Pronósticos por mes'});
  await expect(table.getByRole('row',{name:/2026-08-31/})).toContainText('L 157,402,825.05');
  await expect(table.getByRole('row',{name:/2027-02-28/})).toBeVisible();
  await page.getByText('Metodología original V1',{exact:true}).click();
  await expect(page.locator('details[open] .report-text')).toContainText('2026');
});
