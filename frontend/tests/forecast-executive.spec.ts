import {expect, test} from '@playwright/test';

const base = process.env.DASHBOARD_TEST_URL ?? 'http://127.0.0.1:3305';
const path = '/research/forecast-v3/resumen-ejecutivo';
const cents = new Intl.NumberFormat('es-HN', {minimumFractionDigits: 2, maximumFractionDigits: 2});

test('October shows four tables with observed results and national-only errors for partial coverage', async ({page, request}) => {
  const api = await request.get(base + '/api/forecast/v3/executive?month=2026-10');
  expect(api.ok()).toBeTruthy();
  const summary: {published: boolean; rows: Record<string, string>[]} = await api.json();
  expect(summary.published).toBe(true);
  const response = await page.goto(base + path);
  expect(response?.status()).toBe(200);
  await expect(page.getByLabel('Mes', {exact: true})).toHaveValue('2026-10');

  const views = [
    ['Mercado solo Nacional', 'nacional', true],
    ['Aseguradoras solo Nacional', 'nacional', false],
    ['Mercado Nacional + Extranjera', 'combinado', true],
    ['Aseguradoras Nacional + Extranjera', 'combinado', false],
  ] as const;
  for (const [title, series, isMarket] of views) {
    const table = page.getByRole('region', {name: title, exact: true});
    const expected = summary.rows.filter(row => (row.codigo === 'MERCADO') === isMarket);
    await expect(table.locator('tbody tr')).toHaveCount(isMarket ? 1 : 12);
    for (const [index, row] of expected.entries()) {
      const cells = table.locator('tbody tr').nth(index).getByRole('cell');
      for (const [column, field] of [[0, 'pronostico'], [1, 'observado'], [3, 'error_porcentual']] as const) {
        const value = row[series + '_' + field];
        const displayed = value ? cents.format(Number(value)) : '—';
        await expect(cells.nth(column)).toContainText(value && column === 3 ? displayed + ' %' : displayed);
      }
    }
  }

  const national = page.getByRole('region', {name: 'Aseguradoras solo Nacional'});
  const combined = page.getByRole('region', {name: 'Aseguradoras Nacional + Extranjera'});
  for (const insurer of [/0606.*CONTINENTAL/i, /0615.*LAFISE/i]) {
    const nationalRow = national.getByRole('row', {name: insurer});
    await expect(nationalRow.getByText('PARCIAL', {exact: true})).toBeVisible();
    await expect(nationalRow.getByRole('cell').nth(3)).toContainText('Error solo Nacional');
    const combinedRow = combined.getByRole('row', {name: insurer});
    await expect(combinedRow.getByRole('cell').nth(0)).toHaveText('—');
    await expect(combinedRow.getByRole('cell').nth(3)).toHaveText('—');
  }

  await page.setViewportSize({width: 390, height: 844});
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.getByLabel('Escala de importes').selectOption('millones');
  const nationalMarket = page.getByRole('region', {name: 'Mercado solo Nacional'});
  const millions = new Intl.NumberFormat('es-HN', {minimumFractionDigits: 2, maximumFractionDigits: 8});
  await expect(nationalMarket.getByRole('cell').nth(1)).toHaveText(millions.format(Number(summary.rows[0].nacional_observado_millones)));

  await page.getByLabel('Mes', {exact: true}).selectOption('2026-09');
  await expect(nationalMarket.getByRole('cell').nth(1)).toHaveText(millions.format(154.46284397));
  await expect(page.getByRole('region', {name: 'Comparación histórica por horizonte'})).toBeVisible();
});
