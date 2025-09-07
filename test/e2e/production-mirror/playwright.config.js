// @ts-check
const { defineConfig, devices } = require('@playwright/test');

/**
 * Production-Mirroring E2E Test Configuration
 * 
 * Tests real Flask application with real databases.
 * NO MOCKS - tests complete production-like environment.
 */

module.exports = defineConfig({
  testDir: './specs',
  
  /* Run tests in files in parallel */
  fullyParallel: false, // Sequential to avoid database conflicts
  
  /* Fail the build on CI if you accidentally left test.only in the source code. */
  forbidOnly: !!process.env.CI,
  
  /* Retry on CI only */
  retries: process.env.CI ? 2 : 1,
  
  /* Reporter to use. See https://playwright.dev/docs/test-reporters */
  reporter: [
    ['html', { outputFolder: 'test-results/html-report' }],
    ['json', { outputFile: 'test-results/results.json' }],
    ['junit', { outputFile: 'test-results/junit.xml' }]
  ],
  
  /* Shared settings for all the projects below. */
  use: {
    /* Base URL to use in actions like `await page.goto('/')`. */
    baseURL: 'http://localhost:5002',
    
    /* Collect trace when retrying the failed test. */
    trace: 'on-first-retry',
    
    /* Take screenshot on failure */
    screenshot: 'only-on-failure',
    
    /* Record video on failure */
    video: 'retain-on-failure',
    
    /* Capture console logs */
    extraHTTPHeaders: {
      'Accept-Language': 'en-US,en;q=0.9'
    }
  },

  /* Configure projects for major browsers */
  projects: [
    {
      name: 'chromium',
      use: { 
        ...devices['Desktop Chrome'],
        // Enable WebGL and hardware acceleration for 3D tests
        launchOptions: {
          args: ['--enable-webgl', '--enable-gpu-rasterization']
        }
      },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
    
    /* Test against mobile viewports (for responsive design validation) */
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'] },
    },
    {
      name: 'Mobile Safari',
      use: { ...devices['iPhone 12'] },
    },
  ],

  /* Global setup and teardown */
  globalSetup: require.resolve('./infrastructure/global-setup.js'),
  globalTeardown: require.resolve('./infrastructure/global-teardown.js'),

  /* Test timeout */
  timeout: 60 * 1000, // 60 seconds for complex operations

  /* Expect timeout */
  expect: {
    timeout: 10 * 1000, // 10 seconds for assertions
  },

  /* Run your local dev server before starting the tests */
  webServer: [
    {
      command: 'npm run start:test-server',
      port: 5002,
      reuseExistingServer: !process.env.CI,
      timeout: 30 * 1000,
    }
  ],
});