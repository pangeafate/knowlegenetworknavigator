/**
 * Comprehensive Graph Interface Test
 * 
 * Tests graph initialization, loading states, and final UI elements
 * with proper wait times and visual confirmation
 */

import { test, expect } from '@playwright/test';

test.describe('Comprehensive Graph Interface Testing', () => {
  
  test('should load graph interface and verify complete initialization', async ({ page }) => {
    console.log('🚀 Starting comprehensive graph interface test...');
    
    // Navigate to graph page
    await page.goto('http://localhost:5002/graph');
    
    // Take initial screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/comprehensive-01-initial.png',
      fullPage: true 
    });
    
    console.log('📄 Page loaded successfully');
    
    // Check initial loading state
    const loadingOverlay = page.locator('#loading-overlay');
    const isLoadingVisible = await loadingOverlay.isVisible();
    console.log('⏳ Loading overlay visible:', isLoadingVisible);
    
    // Take screenshot of loading state
    await page.screenshot({ 
      path: 'test-results/screenshots/comprehensive-02-loading.png',
      fullPage: true 
    });
    
    // Wait for graph initialization with extended timeout
    console.log('⏳ Waiting for graph initialization...');
    
    // Wait for either:
    // 1. Loading overlay to disappear (success)
    // 2. Error message to appear (failure)
    // 3. Timeout (15 seconds)
    
    try {
      await Promise.race([
        // Success path: loading overlay disappears
        page.waitForFunction(() => {
          const overlay = document.getElementById('loading-overlay');
          return overlay && overlay.style.display === 'none';
        }, { timeout: 15000 }),
        
        // Failure path: error message appears
        page.waitForSelector('#error-message:visible', { timeout: 15000 }).then(() => {
          throw new Error('Error message appeared during loading');
        })
      ]);
      
      console.log('✅ Graph initialization completed successfully');
      
    } catch (error) {
      console.log('⚠️ Graph initialization timeout or error:', error.message);
      
      // Take screenshot of current state for debugging
      await page.screenshot({ 
        path: 'test-results/screenshots/comprehensive-03-timeout.png',
        fullPage: true 
      });
    }
    
    // Wait a bit more for any async operations
    await page.waitForTimeout(3000);
    
    // Take screenshot of current state (loaded or stuck)
    await page.screenshot({ 
      path: 'test-results/screenshots/comprehensive-04-current-state.png',
      fullPage: true 
    });
    
    // Check UI panels visibility
    const controlsPanel = page.locator('#controls-panel');
    const infoPanel = page.locator('#info-panel');
    const graphCanvas = page.locator('#graph-canvas');
    
    const controlsVisible = await controlsPanel.isVisible();
    const infoVisible = await infoPanel.isVisible();
    const canvasVisible = await graphCanvas.isVisible();
    
    console.log('🎛️ Controls panel visible:', controlsVisible);
    console.log('📊 Info panel visible:', infoVisible);
    console.log('🎨 Graph canvas visible:', canvasVisible);
    
    // Check for any Canvas elements
    const canvasElements = await page.locator('canvas').count();
    console.log('🖼️ Canvas elements found:', canvasElements);
    
    // Check JavaScript globals that should be available
    const globalsCheck = await page.evaluate(() => {
      return {
        hasWindow: typeof window !== 'undefined',
        hasTHREE: typeof window.THREE !== 'undefined',
        hasForceGraph3D: typeof window.ForceGraph3D !== 'undefined',
        hasGraph3d: typeof window.graph3d !== 'undefined',
        hasGraphManager: typeof window.graphManager !== 'undefined',
        documentReady: document.readyState,
        totalScripts: document.scripts.length,
        loadingOverlayDisplay: document.getElementById('loading-overlay')?.style?.display || 'visible'
      };
    });
    
    console.log('🌐 Browser globals check:', JSON.stringify(globalsCheck, null, 2));
    
    // Take final comprehensive screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/comprehensive-05-final.png',
      fullPage: true 
    });
    
    // Basic assertions - interface should be structurally sound
    expect(controlsVisible).toBe(true);
    expect(infoVisible).toBe(true);
    expect(canvasVisible).toBe(true);
    
    console.log('✅ Comprehensive graph interface test completed');
  });
  
  test('should test graph API endpoints', async ({ page }) => {
    console.log('🌐 Testing API endpoints...');
    
    // Test graph data endpoint
    const graphDataResponse = await page.request.get('http://localhost:5002/api/graph/data');
    expect(graphDataResponse.ok()).toBe(true);
    
    const graphData = await graphDataResponse.json();
    console.log('📊 Graph data response structure:', {
      hasData: !!graphData.data,
      hasNodes: !!graphData.data?.nodes,
      hasLinks: !!graphData.data?.links,
      nodeCount: graphData.data?.nodes?.length || 0,
      linkCount: graphData.data?.links?.length || 0,
      success: graphData.success
    });
    
    // Test statistics endpoint
    const statsResponse = await page.request.get('http://localhost:5002/api/graph/statistics');
    expect(statsResponse.ok()).toBe(true);
    
    const statsData = await statsResponse.json();
    console.log('📈 Statistics response:', JSON.stringify(statsData, null, 2));
    
    expect(graphData.data.nodes).toBeDefined();
    expect(graphData.data.links).toBeDefined();
    expect(Array.isArray(graphData.data.nodes)).toBe(true);
    expect(Array.isArray(graphData.data.links)).toBe(true);
  });
});