import { test, expect } from '@playwright/test';
import { fixtures, statePath } from './helpers.mjs';

test.use({ storageState: statePath('psychologist') });

test('sidebar is a drawer below 1200px and always visible above', async ({ page }) => {
  await page.goto('/');
  const sidenav = page.locator('#sidenav-main');
  const openBtn = page.locator('#sidenavOpen');
  const width = page.viewportSize().width;

  if (width >= 1200) {
    await expect(openBtn).toBeHidden();
    await expect(sidenav).toBeInViewport();
    const nav = await sidenav.boundingBox();
    const main = await page.locator('main.main-content').boundingBox();
    expect(main.x, 'main content must start to the right of the sidebar').toBeGreaterThanOrEqual(nav.x + nav.width);
    return;
  }

  await expect(openBtn).toBeVisible();
  await expect(sidenav).not.toBeInViewport();

  await openBtn.click();
  await expect(sidenav).toBeInViewport();
  await expect(openBtn).toHaveAttribute('aria-expanded', 'true');

  await page.keyboard.press('Escape');
  await expect(sidenav).not.toBeInViewport();

  await openBtn.click();
  await page.locator('#sidenavBackdrop').click({ position: { x: width - 10, y: 400 } });
  await expect(sidenav).not.toBeInViewport();

  await openBtn.click();
  await sidenav.getByRole('link', { name: 'Pacientes' }).click();
  await expect(page).toHaveURL(/\/patients\/$/);
});

test.describe('logout', () => {
  // Fresh, logged-out state: logging out here must not invalidate the shared session files.
  test.use({ storageState: { cookies: [], origins: [] } });

  test('uses POST and returns to the login page', async ({ page }) => {
    const fx = fixtures();
    await page.goto('/accounts/login/');
    await page.locator('input[name="username"]').fill(fx.users.psychologist);
    await page.locator('input[name="password"]').fill(fx.password);
    await page.getByRole('button', { name: 'Iniciar sesión' }).click();
    await page.getByRole('button', { name: 'Menú de usuario' }).click();
    await page.getByRole('button', { name: 'Cerrar sesión' }).last().click();
    await expect(page).toHaveURL(/\/accounts\/login\/$/);
  });
});

test('removed demo routes are gone', async ({ page }) => {
  for (const url of ['/tables/', '/billing/', '/rtl/', '/accounts/register/', '/api/product/', '/dynamic-dt/']) {
    const res = await page.goto(url);
    expect(res.status(), url).toBe(404);
  }
});
