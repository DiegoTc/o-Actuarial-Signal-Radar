import {expect, test, type Page} from '@playwright/test';

const base = process.env.DASHBOARD_TEST_URL ?? 'http://127.0.0.1:3304';

async function openMonitoring(page: Page) {
  await page.goto(base + '/research/forecast-v3');
  await page.getByRole('button', {name:'Seguimiento de pronósticos'}).click();
  await expect(page.getByRole('heading', {name:'Seguimiento de pronósticos'})).toBeVisible();
}

test('real local consultation, frozen points, official availability and filters', async ({page, request}) => {
  const response = await request.get(base + '/api/forecast/v3/monitoring');
  expect(response.ok()).toBeTruthy();
  const data = await response.json();
  expect(data.status).toBe('AVAILABLE');
  await openMonitoring(page);
  const table = page.getByRole('region', {name:'Evaluación mensual'});
  await expect(table.getByRole('row', {name:/2026-10-31/})).toContainText('L 156,301,899.03');
  const monthly = data.rows.find((r: {published: boolean}) => !r.published);
  if (monthly) {
    const pending = table.getByRole('row', {name:new RegExp(monthly.date)});
    await expect(pending).toContainText('Pendiente de publicación');
    await expect(pending.getByRole('cell').nth(2)).toHaveText('—');
  }
  await expect(page.getByRole('definition').filter({hasText:data.query.last_official}).first()).toBeVisible();
  await page.getByText('Ver observaciones oficiales de esta versión').click();
  await expect(page.getByRole('region', {name:'Observaciones oficiales de la versión'})).toBeVisible();
  await page.getByText('Ver observaciones oficiales de esta versión').click();
  await page.screenshot({path:'../.local/forecast-v3-monitoring/screenshots/seguimiento-mercado.png',fullPage:true});
  await page.getByRole('button', {name:'Por aseguradora'}).click();
  await page.getByLabel('Aseguradora').selectOption('0613');
  await page.getByLabel('Escenario temporal').selectOption('lag_aware');
  await page.getByLabel('Clasificación monetaria').selectOption('Combinado');
  await expect(page.getByText(/valoración cambiaria puede influir/)).toBeVisible();
  await expect(page.getByRole('heading', {name:'Comparación por aseguradora'})).toBeVisible();
  await page.setViewportSize({width:390,height:844});
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
});

test('renders evaluated errors and switches immutable revisions using a test-only response', async ({page}) => {
  // The public source may still lack new targets. Exercise the UI states with a fixture only.
  const dates = {prior:'2026-11-19T05:00:00+00:00', current:'2026-11-26T05:00:00+00:00'};
  await page.route('**/api/forecast/v3/monitoring?*', async route => {
    const requested = new URL(route.request().url()).searchParams.get('version');
    const previous = requested === 'cnbs-prior';
    const amount = previous ? 130 : 140;
    const versions = [
      {id:'cnbs-prior',date:dates.prior,snapshot_sha256:'a'.repeat(64),last_official:'2026-10-31',revisions:0},
      {id:'cnbs-current',date:dates.current,snapshot_sha256:'b'.repeat(64),last_official:'2026-10-31',revisions:2},
    ];
    const data = {
      schema_version:1,status:'AVAILABLE',unit:'HNL',code:'MERCADO',versions,
      selected:versions[previous ? 0 : 1], query:{date:dates.current,last_official:'2026-10-31',status:'UPDATED_OBSERVATIONS',
        new_periods:[],raw_changes:1,historical_revisions:2,new_usable_observations:0,
        snapshot_sha256:'b'.repeat(64),previous_snapshot_sha256:'a'.repeat(64)},
      observations:[], raw_revisions:[],
      revisions:previous ? [] : [{date:'2026-10-31',code:'0613',name:'Seguro de prueba',previous_value:130,current_value:140,difference:10,amount_changed:true}],
      rows:[{date:'2026-10-31',code:'MERCADO',point:150,observed:amount,model:'sarima',
        status:'EVALUATED',published:true,interval:{'80':[125,170],'95':null},signed_error:150-amount,
        absolute_error:150-amount,error_pct:100*(150-amount)/amount,inside_80:true,inside_95:null}],
      peers:[{date:'2026-10-31',code:'0613',name:'Seguro de prueba',point:150,observed:amount,
        status:'EVALUATED',absolute_error:150-amount,error_pct:100*(150-amount)/amount,signed_error:150-amount}],
    };
    await route.fulfill({json:data});
  });
  await openMonitoring(page);
  await expect(page.getByRole('region', {name:'Evaluación mensual'}).getByRole('cell').nth(1)).toHaveText('L 140.00');
  await expect(page.getByRole('img', {name:'Evolución mensual del error absoluto y firmado'})).toBeVisible();
  await expect(page.getByRole('region', {name:'Errores por aseguradora'})).toContainText('L 10.00');
  await expect(page.getByRole('region', {name:'Observaciones mensuales revisadas'})).toContainText('L 130.00');
  await page.getByLabel('Versión de evaluación').selectOption('cnbs-prior');
  await expect(page.getByRole('region', {name:'Evaluación mensual'}).getByRole('cell').nth(1)).toHaveText('L 130.00');
  await expect(page.getByText('Sin revisiones registradas para esta selección.')).toBeVisible();
});
