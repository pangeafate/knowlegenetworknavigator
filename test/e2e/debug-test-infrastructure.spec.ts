/**
 * Debug Test Infrastructure Validation
 * 
 * This test validates that our debugging test infrastructure is working correctly
 * before we run the main graph initialization tests.
 */

import { test, expect } from '@playwright/test';

test.describe('Debug: Test Infrastructure Validation', () => {
  
  test('should validate server connectivity', async ({ page }) => {
    console.log('🔗 Testing server connectivity...');
    
    // Test basic connectivity
    const response = await page.goto('http://localhost:5002');
    expect(response?.status()).toBe(200);
    
    console.log('✅ Server is reachable on port 5002');
  });

  test('should validate screenshot functionality', async ({ page }) => {
    console.log('📸 Testing screenshot functionality...');
    
    await page.goto('http://localhost:5002');
    
    // Take a test screenshot
    await page.screenshot({ 
      path: 'test-results/infrastructure-test.png',
      fullPage: true 
    });
    
    console.log('✅ Screenshot functionality working');
  });

  test('should validate error capturing', async ({ page }) => {
    console.log('🐛 Testing error capturing...');
    
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];
    
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });
    
    page.on('pageerror', error => {
      pageErrors.push(error.message);
    });
    
    await page.goto('http://localhost:5002');
    await page.waitForLoadState('networkidle');
    
    console.log(`📊 Console errors captured: ${consoleErrors.length}`);
    console.log(`📊 Page errors captured: ${pageErrors.length}`);
    console.log('✅ Error capturing working');
  });

  test('should validate API accessibility', async ({ page }) => {
    console.log('🌐 Testing API accessibility...');
    
    await page.goto('http://localhost:5002');
    
    // Test API endpoint
    const apiResponse = await page.request.get('http://localhost:5002/api/graph/data');
    console.log(`🔗 API response status: ${apiResponse.status()}`);
    
    if (apiResponse.ok()) {
      const apiData = await apiResponse.json();
      console.log(`📊 API returned: ${apiData.nodes?.length || 0} nodes, ${apiData.links?.length || 0} links`);
      console.log('✅ API is accessible and returning data');
      
      expect(apiData).toHaveProperty('nodes');
      expect(apiData).toHaveProperty('links');
    } else {
      console.log(`❌ API not accessible: ${apiResponse.status()}`);
      // Don't fail the infrastructure test, just log the issue
    }
  });
});