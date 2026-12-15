import { test as setup, expect } from '@playwright/test';
import { fixtures, statePath } from './helpers.mjs';

for (const role of ['admin', 'secretary', 'psychologist']) {
  setup(`log in as ${role}`, async ({ page }) => {
    const fx = fixtures();
    await page.goto('/accounts/login/');
    await page.locator('input[name="username"]').fill(fx.users[role]);
    await page.locator('input[name="password"]').fill(fx.password);
    await page.getByRole('button', { name: 'Iniciar sesión' }).click();
    await expect(page).toHaveURL(/\/$/);
    await page.context().storageState({ path: statePath(role) });
  });
}
