/**
 * SP_022 Debug Test - Reproduces exact timing issue
 * 
 * This test isolates the specific initialization problem:
 * - API returns 5 nodes but UI never updates
 * - Global objects not exposed during testing
 * - Loading overlay doesn't disappear
 * 
 * Following TDD: Write failing test first
 */

import { test, expect } from '@playwright/test';

test.describe('SP_022: 3D Graph Initialization Debug', () => {
  
  test('should reproduce timing issue: API data loaded but UI never updates', async ({ page }) => {
    // Navigate to graph page
    await page.goto('/graph');
    
    // Step 1: Verify API returns data (this should work)
    const apiResponse = await page.request.get('/api/graph/data');
    expect(apiResponse.ok()).toBe(true);
    
    const apiData = await apiResponse.json();
    expect(apiData.nodes.length).toBe(5); // API returns 5 nodes
    expect(apiData.links.length).toBe(3); // API returns 3 links
    
    // Step 2: Check if loading overlay disappears (this currently fails)
    const loadingOverlay = page.locator('#loading-overlay');
    await expect(loadingOverlay).toBeVisible(); // Initially visible
    
    // This should pass but currently times out
    await expect(loadingOverlay).not.toBeVisible({ timeout: 15000 });
  });

  test('should expose global objects for testing', async ({ page }) => {
    await page.goto('/graph');
    
    // Wait for some initialization
    await page.waitForTimeout(5000);
    
    // Check if global objects are available (this currently fails)
    const globalsAvailable = await page.evaluate(() => {
      return {
        hasGraph3d: !!window.graph3d,
        hasScene: !!(window.graph3d?.scene),
        hasRenderer: !!(window.graph3d?.renderer),
        hasCamera: !!(window.graph3d?.camera),
        hasControls: !!(window.graph3d?.controls)
      };
    });
    
    console.log('Global objects:', globalsAvailable);
    
    // These should be true but currently are false
    expect(globalsAvailable.hasGraph3d).toBe(true);
    expect(globalsAvailable.hasScene).toBe(true);
    expect(globalsAvailable.hasRenderer).toBe(true);  
    expect(globalsAvailable.hasCamera).toBe(true);
  });

  test('should update UI statistics with API data', async ({ page }) => {
    await page.goto('/graph');
    
    // Wait for initialization attempt
    await page.waitForTimeout(10000);
    
    // Check if UI elements show the correct data from API
    const nodeCountElement = page.locator('#node-count');
    const linkCountElement = page.locator('#link-count');
    
    // Verify elements exist
    await expect(nodeCountElement).toBeVisible();
    await expect(linkCountElement).toBeVisible();
    
    // Check current values (should be 5 and 3 from API)
    const nodeCountText = await nodeCountElement.textContent();
    const linkCountText = await linkCountElement.textContent();
    
    console.log('UI shows:', { nodes: nodeCountText, links: linkCountText });
    
    // These currently show "0" but should show API values
    expect(nodeCountText).toBe('5'); // Should match API data
    expect(linkCountText).toBe('3'); // Should match API data
  });

  test('should show initialization errors in console', async ({ page }) => {
    const consoleMessages: string[] = [];
    
    page.on('console', msg => {
      consoleMessages.push(`${msg.type()}: ${msg.text()}`);
    });
    
    page.on('pageerror', err => {
      consoleMessages.push(`error: ${err.message}`);
    });
    
    await page.goto('/graph');
    await page.waitForTimeout(10000);
    
    console.log('Console messages:', consoleMessages);
    
    // Check for specific error messages that indicate what's failing
    const hasWebGLError = consoleMessages.some(msg => 
      msg.includes('WebGL') || msg.includes('3d-force-graph'));
    
    const hasInitError = consoleMessages.some(msg => 
      msg.includes('initialization') || msg.includes('timeout'));
    
    // Log for debugging
    if (hasWebGLError) console.log('WebGL-related errors found');
    if (hasInitError) console.log('Initialization errors found');
    
    // These tests help identify the specific failure point
    expect(consoleMessages.length).toBeGreaterThan(0); // Should have some logging
  });
});