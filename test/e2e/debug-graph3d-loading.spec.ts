/**
 * Debug Test for Graph3D Loading Issues
 * 
 * This test will initially fail and help us identify the exact problem with Graph3D loading.
 * Following TDD principles - write failing test first, then fix.
 */

import { test, expect } from '@playwright/test';

test.describe('Debug: Graph3D Loading Issues', () => {
  
  test.beforeEach(async ({ page }) => {
    // Navigate to the 3D visualization page
    await page.goto('/');
    
    // Wait for basic page load
    await page.waitForLoadState('networkidle');
  });

  test('FAILING TEST: should expose window.graph3d object with data', async ({ page }) => {
    console.log('🐛 Debug Test: Checking window.graph3d object...');
    
    // Wait a reasonable time for initialization
    await page.waitForTimeout(5000);
    
    // Check what's actually available in the window object
    const windowObjects = await page.evaluate(() => {
      const result = {
        hasGraph3D: typeof window.graph3d !== 'undefined',
        hasGraphManager: typeof window.graphManager !== 'undefined',
        hasApp: typeof window.app !== 'undefined',
        hasTHREE: typeof window.THREE !== 'undefined',
        hasForceGraph3D: typeof window.ForceGraph3D !== 'undefined',
        
        // Detailed graph3d inspection
        graph3dDetails: null,
        graphData: null,
        errors: []
      };
      
      try {
        if (window.graph3d) {
          result.graph3dDetails = {
            hasScene: !!window.graph3d.scene,
            hasRenderer: !!window.graph3d.renderer,
            hasCamera: !!window.graph3d.camera,
            hasGraphData: typeof window.graph3d.graphData === 'function',
            isInitialized: typeof window.graph3d.isInitialized === 'function' ? window.graph3d.isInitialized() : 'unknown'
          };
          
          if (typeof window.graph3d.graphData === 'function') {
            result.graphData = window.graph3d.graphData();
          }
        }
      } catch (error) {
        result.errors.push(`Error inspecting graph3d: ${error.message}`);
      }
      
      return result;
    });
    
    // Safer logging to avoid circular reference issues
    console.log('🔍 Window objects inspection:');
    console.log('  hasGraph3D:', windowObjects.hasGraph3D);
    console.log('  hasGraphManager:', windowObjects.hasGraphManager);
    console.log('  hasApp:', windowObjects.hasApp);
    console.log('  hasTHREE:', windowObjects.hasTHREE);
    console.log('  hasForceGraph3D:', windowObjects.hasForceGraph3D);
    if (windowObjects.graph3dDetails) {
      console.log('  graph3dDetails:', JSON.stringify(windowObjects.graph3dDetails, null, 2));
    }
    if (windowObjects.graphData) {
      console.log('  graphData nodes:', windowObjects.graphData.nodes?.length || 0);
      console.log('  graphData links:', windowObjects.graphData.links?.length || 0);
    }
    if (windowObjects.errors.length > 0) {
      console.log('  errors:', windowObjects.errors);
    }
    
    // These assertions will initially fail - that's expected for TDD
    expect(windowObjects.hasGraph3D).toBe(true);
    expect(windowObjects.hasForceGraph3D).toBe(true);
    
    if (windowObjects.graph3dDetails) {
      expect(windowObjects.graph3dDetails.hasScene).toBe(true);
      expect(windowObjects.graph3dDetails.hasRenderer).toBe(true);
      expect(windowObjects.graph3dDetails.hasCamera).toBe(true);
      expect(windowObjects.graph3dDetails.hasGraphData).toBe(true);
    }
    
    if (windowObjects.graphData) {
      console.log(`📊 Graph data: ${windowObjects.graphData.nodes?.length || 0} nodes, ${windowObjects.graphData.links?.length || 0} links`);
      expect(windowObjects.graphData.nodes.length).toBeGreaterThan(0);
    }
  });

  test('FAILING TEST: should load and display API data correctly', async ({ page }) => {
    console.log('🐛 Debug Test: Checking API data loading...');
    
    // Check if API is accessible
    const apiResponse = await page.request.get('/api/graph/data');
    expect(apiResponse.ok()).toBe(true);
    
    const apiData = await apiResponse.json();
    console.log(`🌐 API returns: ${apiData.nodes?.length || 0} nodes, ${apiData.links?.length || 0} links`);
    
    expect(apiData.nodes).toBeDefined();
    expect(apiData.links).toBeDefined();
    expect(apiData.nodes.length).toBeGreaterThan(0);
    
    // Wait for page to process this data
    await page.waitForTimeout(3000);
    
    // Check if the data made it to the graph
    const pageGraphData = await page.evaluate(() => {
      if (window.graph3d && typeof window.graph3d.graphData === 'function') {
        return window.graph3d.graphData();
      }
      return null;
    });
    
    console.log(`📈 Page graph data: ${pageGraphData?.nodes?.length || 0} nodes, ${pageGraphData?.links?.length || 0} links`);
    
    expect(pageGraphData).not.toBeNull();
    expect(pageGraphData.nodes.length).toBe(apiData.nodes.length);
  });

  test('FAILING TEST: should have proper WebGL context', async ({ page }) => {
    console.log('🐛 Debug Test: Checking WebGL context...');
    
    await page.waitForTimeout(3000);
    
    const webglInfo = await page.evaluate(() => {
      const canvas = document.querySelector('canvas');
      if (!canvas) return { hasCanvas: false };
      
      const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
      const gl2 = canvas.getContext('webgl2');
      
      return {
        hasCanvas: true,
        hasWebGL: !!gl,
        hasWebGL2: !!gl2,
        canvasWidth: canvas.width,
        canvasHeight: canvas.height,
        canvasStyle: {
          width: canvas.style.width,
          height: canvas.style.height,
          display: canvas.style.display
        }
      };
    });
    
    console.log('🖼️ WebGL info:', JSON.stringify(webglInfo, null, 2));
    
    expect(webglInfo.hasCanvas).toBe(true);
    expect(webglInfo.hasWebGL).toBe(true);
    // Note: WebGL2 is optional, so we don't require it for now
  });

  test('should check for JavaScript module loading errors', async ({ page }) => {
    console.log('🐛 Debug Test: Checking for JavaScript errors...');
    
    const errors: string[] = [];
    
    // Capture console errors
    page.on('console', msg => {
      if (msg.type() === 'error') {
        errors.push(`Console error: ${msg.text()}`);
      }
    });
    
    // Capture page errors
    page.on('pageerror', error => {
      errors.push(`Page error: ${error.message}`);
    });
    
    // Wait for page initialization
    await page.waitForTimeout(5000);
    
    // Print all errors for debugging
    if (errors.length > 0) {
      console.log('❌ JavaScript errors detected:');
      errors.forEach(error => console.log(`   ${error}`));
    } else {
      console.log('✅ No JavaScript errors detected');
    }
    
    // Report errors but don't fail the test initially - we want to see what's happening
    console.log(`Total errors: ${errors.length}`);
  });
});