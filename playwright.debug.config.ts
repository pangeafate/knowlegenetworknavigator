/**
 * Playwright Configuration for Debugging Graph Initialization on Port 5002
 * 
 * This configuration specifically targets the Flask app running on port 5002
 * for debugging the "spinning forever" issue on the /graph endpoint.
 */
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  // Test directory - only run debug tests
  testDir: './test/e2e',
  testMatch: '**/debug-graph-initialization.spec.ts',
  
  // Run tests in files in parallel
  fullyParallel: false, // Run sequentially for debugging
  
  // No retries for debugging - we want to see failures
  retries: 0,
  
  // Single worker for debugging
  workers: 1,
  
  // Reporter configuration for debugging
  reporter: [
    ['html', { outputFolder: 'test-results/debug-html' }],
    ['json', { outputFile: 'test-results/debug-results.json' }],
    ['line'],
    ['list', { printSteps: true }]
  ],
  
  // Extended timeout for debugging
  timeout: 60000,
  
  // Expect timeout
  expect: {
    timeout: 15000,
    // Always take screenshots for debugging
    toHaveScreenshot: {
      mode: 'always',
      animations: 'disabled'
    },
  },
  
  // Shared settings for debugging
  use: {
    // Base URL pointing to port 5002
    baseURL: 'http://localhost:5002',
    
    // Always collect trace for debugging
    trace: 'on',
    
    // Always capture screenshots
    screenshot: 'on',
    
    // Always record video
    video: 'on',
    
    // Extended timeouts for debugging
    actionTimeout: 15000,
    navigationTimeout: 30000,
    
    // Slow down for debugging observation
    launchOptions: {
      slowMo: 500,
    }
  },

  // Single project for debugging
  projects: [
    {
      name: 'debug-chromium',
      use: { 
        ...devices['Desktop Chrome'],
        viewport: { width: 1280, height: 720 },
        // Enable WebGL and debugging features
        launchOptions: {
          args: [
            '--enable-webgl',
            '--enable-accelerated-2d-canvas',
            '--enable-gpu-rasterization',
            '--force-gpu-mem-available-mb=1024',
            '--ignore-gpu-blacklist',
            '--no-sandbox',
            '--enable-logging',
            '--v=1'
          ],
          slowMo: 500,
          devtools: true // Open devtools for debugging
        }
      },
    }
  ],

  // Debug artifacts directory
  outputDir: 'test-results/debug-artifacts',
  
  // No automatic server startup - we expect the server to be running
  // The user should start: python -c "from src.presentation.web.app import create_app; app = create_app(); app.run(debug=True, host='0.0.0.0', port=5002)"
});