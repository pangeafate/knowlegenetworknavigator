/**
 * Visual Test for Graph Interface
 * 
 * This test verifies the graph interface is running and takes screenshots
 * for visual confirmation without relying on webServer configuration.
 */

import { test, expect } from '@playwright/test';

test.describe('Graph Interface Visual Testing', () => {
  
  test('should load and screenshot the graph interface', async ({ page }) => {
    console.log('🔍 Testing graph interface visually...');
    
    // Navigate directly to localhost:5002 - the graph visualization
    await page.goto('http://localhost:5002/graph');
    
    // Wait for basic page load
    await page.waitForLoadState('domcontentloaded');
    
    // Take initial screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/01-initial-load.png',
      fullPage: true 
    });
    
    // Wait for any async loading
    await page.waitForTimeout(3000);
    
    // Check if page title is correct
    const title = await page.title();
    console.log('📄 Page title:', title);
    
    // Take screenshot after waiting
    await page.screenshot({ 
      path: 'test-results/screenshots/02-after-wait.png',
      fullPage: true 
    });
    
    // Check for basic HTML elements
    const body = await page.locator('body').isVisible();
    expect(body).toBe(true);
    
    // Look for canvas element (3D graph)
    const canvas = page.locator('canvas');
    const canvasExists = await canvas.count() > 0;
    console.log('🎨 Canvas element found:', canvasExists);
    
    if (canvasExists) {
      await page.screenshot({ 
        path: 'test-results/screenshots/03-canvas-found.png',
        fullPage: true 
      });
    }
    
    // Check for any error messages on the page
    const errorElements = await page.locator('[class*="error"], .error, #error').count();
    console.log('❌ Error elements found:', errorElements);
    
    // Take final screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/04-final-state.png',
      fullPage: true 
    });
    
    console.log('✅ Visual testing complete - screenshots saved');
  });

  test('should check for JavaScript errors and console output', async ({ page }) => {
    console.log('🐛 Checking for JavaScript errors...');
    
    const errors: string[] = [];
    const logs: string[] = [];
    
    // Capture console messages
    page.on('console', msg => {
      const text = msg.text();
      if (msg.type() === 'error') {
        errors.push(`Console error: ${text}`);
      } else {
        logs.push(`Console ${msg.type()}: ${text}`);
      }
    });
    
    // Capture page errors
    page.on('pageerror', error => {
      errors.push(`Page error: ${error.message}`);
    });
    
    // Navigate to the page
    await page.goto('http://localhost:5002/graph');
    await page.waitForLoadState('domcontentloaded');
    
    // Wait for initialization
    await page.waitForTimeout(5000);
    
    // Take screenshot showing current state
    await page.screenshot({ 
      path: 'test-results/screenshots/05-error-check.png',
      fullPage: true 
    });
    
    // Log results
    console.log(`📊 Total console logs: ${logs.length}`);
    console.log(`❌ Total errors: ${errors.length}`);
    
    if (errors.length > 0) {
      console.log('🚨 Errors found:');
      errors.forEach(error => console.log(`   ${error}`));
    }
    
    if (logs.length > 0) {
      console.log('📝 Console logs:');
      logs.slice(0, 10).forEach(log => console.log(`   ${log}`)); // Show first 10 logs
    }
  });
});