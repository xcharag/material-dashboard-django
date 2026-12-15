import { test, expect } from '@playwright/test';
import { fixtures, horizontalOverflow, pagesFor, statePath } from './helpers.mjs';

async function audit(page, testInfo, slug, url) {
  const errors = [];
  page.on('pageerror', (err) => errors.push(err.message));

  const response = await page.goto(url, { waitUntil: 'networkidle' });
  expect(response?.status(), `${url} returned an error status`).toBeLessThan(400);

  const shot = await page.screenshot({
    path: testInfo.outputPath(`${testInfo.project.name}-${slug}.png`),
    fullPage: true,
  });
  await testInfo.attach(slug, { body: shot, contentType: 'image/png' });

  const overflow = await horizontalOverflow(page);
  expect(overflow.offenders, `horizontal overflow at ${overflow.viewport}px (page is ${overflow.scrollWidth}px wide)`).toEqual([]);
  expect(errors, 'uncaught JavaScript errors').toEqual([]);
}

test.describe('anonymous pages', () => {
  for (const [slug, url] of [
    ['login', '/accounts/login/'],
    ['password-reset', '/accounts/password-reset/'],
    ['password-reset-done', '/accounts/password-reset-done/'],
    ['username-recovery', '/accounts/username-recovery/'],
  ]) {
    test(slug, async ({ page }, testInfo) => audit(page, testInfo, slug, url));
  }
});

for (const role of ['admin', 'secretary', 'psychologist']) {
  test.describe(`${role} pages`, () => {
    test.use({ storageState: statePath(role) });
    for (const [slug, url] of pagesFor(role)) {
      test(slug, async ({ page }, testInfo) => audit(page, testInfo, `${role}-${slug}`, url(fixtures())));
    }
  });
}
