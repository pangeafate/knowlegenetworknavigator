/**
 * Playwright Configuration for Visual Testing Only
 * 
 * Simple configuration without webServer for visual testing when server is already running
 */
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  // Test directory
  testDir: './test/e2e',
  
  // Run tests in files in parallel
  fullyParallel: false, // Disabled for visual testing
  
  // Retry configuration
  retries: 0,
  
  // Workers
  workers: 1,
  
  // Reporter to use
  reporter: [
    ['list'],
    ['html', { outputFolder: 'test-results/visual-html' }]
  ],
  
  // Global timeout
  timeout: 60000,
  
  // Expect timeout
  expect: {
    timeout: 15000,
    toHaveScreenshot: {
      animations: 'disabled',
      mode: 'always'
    },
  },
  
  // Shared settings
  use: {
    // Base URL - assumes Flask server is already running
    baseURL: 'http://localhost:5002',
    
    // Always capture screenshots and videos
    screenshot: 'always',
    video: 'on',
    trace: 'on',
    
    // Timeouts
    actionTimeout: 15000,
    navigationTimeout: 30000,
  },

  // Configure just Chromium for visual testing
  projects: [
    {
      name: 'visual-chromium',
      use: { 
        ...devices['Desktop Chrome'],
        viewport: { width: 1280, height: 720 },
        launchOptions: {
          args: [
            '--enable-webgl',
            '--enable-accelerated-2d-canvas',
            '--enable-gpu-rasterization',
            '--force-gpu-mem-available-mb=1024',
            '--ignore-gpu-blacklist',
            '--no-sandbox'
          ]
        }
      },
    },
  ],

  // Screenshots and videos directory
  outputDir: 'test-results/visual-artifacts',
});