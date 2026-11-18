import assert from 'node:assert/strict';
import test from 'node:test';
import {amount, chartData, type Estimate} from '../lib/forecast';

test('formats HNL precisely and preserves missing, zero and published foreign units', () => {
  assert.equal(amount(-1000.5, 'HNL'), 'L -1,000.50');
  assert.equal(amount(0, 'HNL'), 'L 0.00');
  assert.equal(amount(null, 'HNL'), '—');
  assert.equal(amount(100.5, 'CNBS_PUBLISHED_UNIT_UNVERIFIED'), '100.50');
  assert.equal(amount(100.5, 'PROVISIONAL_HNL_EQUIVALENT'), '100.50');
});

test('plots independent observed and predicted values without filling intervals or missing months', () => {
  const estimates: Estimate[] = [
    {date:'2026-10-31', value: 0, timing: 'retrospective', interval: {'80': [-1, 2], '95': [-2, 3]}},
    {date:'2026-11-30', value: null, timing: 'pending', interval: {'80': null, '95': null}},
  ];
  const rows = chartData([
    {date:'2026-09-30', value: -1000}, {date:'2026-08-31', value:null}, {date:'2026-10-31',value:5},
  ], estimates, true);
  assert.equal(rows[0].observed, null);
  assert.equal(rows[1].observed, -1000);
  assert.equal(rows[2].observed, 5);
  assert.equal(rows[2].point, 0);
  assert.deepEqual(rows[2].band80, [-1, 2]);
  assert.equal(rows[3].band95, null);
  assert.equal(rows[3].point, null);
});
