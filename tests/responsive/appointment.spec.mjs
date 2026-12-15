import { test, expect } from '@playwright/test';
import { statePath } from './helpers.mjs';

test.use({ storageState: statePath('psychologist') });

/** A Monday–Friday date ~5 weeks ahead, past every seeded appointment. */
function freeWeekday() {
  const d = new Date();
  d.setDate(d.getDate() + 35);
  while (d.getDay() === 0 || d.getDay() === 6) d.setDate(d.getDate() + 1);
  return d.toISOString().slice(0, 10);
}

test('start/end pickers show the length and the price per 30 minutes', async ({ page }, testInfo) => {
  await page.goto('/consult/');
  await page.locator('[data-bs-target="#addCitaCanvas"]').first().click();
  const drawer = page.locator('#addCitaCanvas');
  await expect(drawer).toBeVisible();

  await drawer.locator('#citaDate').fill(freeWeekday());
  await drawer.locator('#citaDate').dispatchEvent('change');

  const start = drawer.locator('#time');
  await expect(start.locator('option[value="10:15"]')).toHaveCount(1);  // 15-minute grid
  await start.selectOption('10:00');

  const end = drawer.locator('#citaEnd');
  await expect(end).toHaveValue('11:00');  // defaults to one hour
  const summary = drawer.locator('#citaSummary');
  await expect(summary).toContainText('1 hora');
  await expect(summary).toContainText('500,00');  // 250 BOB per 30 min (seeded clinic rate)

  await end.selectOption('11:15');
  await expect(summary).toContainText('1 hora 15 min');
  await expect(summary).toContainText('625,00');

  await end.selectOption('10:45');
  await expect(summary).toContainText('45 min');
  await expect(summary).toContainText('375,00');

  const shot = await drawer.screenshot({ path: testInfo.outputPath(`${testInfo.project.name}-appointment-drawer.png`) });
  await testInfo.attach('appointment drawer', { body: shot, contentType: 'image/png' });
});
