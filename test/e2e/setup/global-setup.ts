/**
 * Global Setup for Playwright E2E Tests
 * 
 * Prepares the testing environment before running tests.
 * Verifies Flask server is running and accessible.
 */
import { chromium, FullConfig } from '@playwright/test';

async function globalSetup(config: FullConfig) {
  console.log('🔧 Starting global setup for E2E tests...');
  
  const browser = await chromium.launch();
  const page = await browser.newPage();
  
  try {
    // Verify Flask server is accessible
    console.log('🌐 Verifying Flask server at http://localhost:5001...');
    
    await page.goto('http://localhost:5001', { 
      waitUntil: 'networkidle',
      timeout: 30000 
    });
    
    // Verify page title
    const title = await page.title();
    console.log(`📋 Page title: ${title}`);
    
    // Verify basic elements exist
    const hasStats = await page.locator('.stats-grid').isVisible();
    console.log(`📊 Statistics grid visible: ${hasStats}`);
    
    // Take a baseline screenshot for visual comparison
    await page.screenshot({ 
      path: 'test-results/baseline-screenshot.png',
      fullPage: true 
    });
    
    console.log('✅ Global setup completed successfully');
    
  } catch (error) {
    console.error('❌ Global setup failed:', error);
    throw error;
  } finally {
    await browser.close();
  }
}

export default globalSetup;