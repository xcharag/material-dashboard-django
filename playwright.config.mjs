import { defineConfig, devices } from '@playwright/test';

const port = process.env.TEST_PORT || '8765';

const viewports = {
  phone: { viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 },
  tablet: { viewport: { width: 768, height: 1024 }, isMobile: true, hasTouch: true },
  desktop: { viewport: { width: 1440, height: 900 } },
};

export default defineConfig({
  testDir: 'tests/responsive',
  outputDir: 'tests/responsive/results',
  fullyParallel: true,
  workers: process.env.CI ? 2 : 4,
  retries: 0,
  reporter: [['list'], ['html', { outputFolder: 'tests/responsive/report', open: 'never' }]],
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    locale: 'es-BO',
    timezoneId: 'America/La_Paz',
    trace: 'retain-on-failure',
  },
  webServer: {
    command: 'node tests/responsive/start-server.mjs',
    url: `http://127.0.0.1:${port}/accounts/login/`,
    timeout: 180_000,
    reuseExistingServer: !process.env.CI,
  },
  projects: [
    { name: 'setup', testMatch: /auth\.setup\.mjs/ },
    ...Object.entries(viewports).map(([name, vp]) => ({
      name,
      dependencies: ['setup'],
      testMatch: /.*\.spec\.mjs/,
      use: { ...devices['Desktop Chrome'], ...vp },
    })),
  ],
});
