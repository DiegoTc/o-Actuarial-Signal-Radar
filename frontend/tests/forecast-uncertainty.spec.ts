import {expect, test} from '@playwright/test';

const base = process.env.DASHBOARD_TEST_URL ?? 'http://127.0.0.1:3305';

test('compares frozen interval coverage and shows retrospective alternative bands', async ({page}) => {
  await page.goto(base + '/research/forecast-v3');
  await page.getByRole('button', {name:'Calibración de intervalos'}).click();
  const original = page.getByRole('region', {name:'Métricas del método original'});
  await expect(original).toContainText('69.0');
  await expect(original).toContainText('126 / 126');
  const matched = page.getByRole('region', {name:'Métricas sobre pares comunes'});
  await expect(matched.getByRole('row', {name:/Conformal temporal/})).toContainText('86.7');
  await expect(matched.getByRole('row', {name:/Conformal temporal/})).toContainText('90 / 90');
  await page.getByLabel('Método para el gráfico').selectOption('conformal');
  await expect(page.getByRole('list', {name:'Leyenda del gráfico'})).toContainText('Intervalo 80%');
  await expect(page.getByRole('list', {name:'Leyenda del gráfico'})).not.toContainText('Intervalo 95%');
  await page.getByLabel('Horizonte de evaluación').selectOption('7');
  await expect(original).toContainText('16.7');
  await expect(page.getByText('Sin intervalos para este método y horizonte.')).toBeVisible();
  await page.getByLabel('Escenario temporal').selectOption('lag_aware');
  await expect(original).toContainText('38.9');
});

test('uses monetary and institutional filters on mobile and preserves original views', async ({page}) => {
  await page.setViewportSize({width:390,height:844});
  await page.goto(base + '/research/forecast-v3');
  await page.getByRole('button', {name:'Calibración de intervalos'}).click();
  await expect(page.getByRole('region', {name:'Métricas sobre pares comunes'})).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.getByRole('button', {name:'Por aseguradora'}).click();
  await page.getByLabel('Aseguradora').selectOption('0616');
  await page.getByLabel('Clasificación monetaria').selectOption('Combinado');
  await expect(page.getByText(/HNL equivalente provisional/).last()).toBeVisible();
  await expect(page.getByText('Datos insuficientes para evaluar esta selección.')).toBeVisible();
  await page.getByRole('button', {name:'Mercado', exact:true}).click();
  await page.getByLabel('Clasificación monetaria').selectOption('Nacional');
  await page.getByRole('button', {name:'Seguimiento de pronósticos'}).click();
  await expect(page.getByRole('heading', {name:'Seguimiento de pronósticos'})).toBeVisible();
  await page.getByRole('button', {name:'Pronóstico', exact:true}).click();
  await expect(page.getByRole('region', {name:'Pronósticos por mes'})).toContainText('L 156,301,899.03');
});
