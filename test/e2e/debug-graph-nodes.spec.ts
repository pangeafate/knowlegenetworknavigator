/**
 * Debug Test for Graph Nodes Visibility
 * 
 * This test specifically waits for and captures the actual graph nodes rendering
 * with extended timeouts and detailed debugging
 */

import { test, expect } from '@playwright/test';

test.describe('Debug Graph Nodes Rendering', () => {
  
  test('should wait for graph nodes to render and take screenshot', async ({ page }) => {
    console.log('🔍 Starting extended graph nodes rendering test...');
    
    // Capture JavaScript errors
    const errors: string[] = [];
    const consoleMessages: string[] = [];
    
    page.on('console', msg => {
      const text = msg.text();
      consoleMessages.push(`${msg.type()}: ${text}`);
      if (msg.type() === 'error') {
        errors.push(text);
      }
    });
    
    page.on('pageerror', error => {
      errors.push(`Page error: ${error.message}`);
    });
    
    // Navigate to graph page
    await page.goto('http://localhost:5002/graph');
    
    console.log('📄 Page loaded, starting extended wait for graph...');
    
    // Wait much longer for initialization (60 seconds)
    let graphInitialized = false;
    let attempts = 0;
    const maxAttempts = 120; // 120 * 500ms = 60 seconds
    
    while (!graphInitialized && attempts < maxAttempts) {
      attempts++;
      
      await page.waitForTimeout(500);
      
      // Check multiple indicators of successful initialization
      const status = await page.evaluate(() => {
        const loadingOverlay = document.getElementById('loading-overlay');
        const isLoadingHidden = loadingOverlay && loadingOverlay.style.display === 'none';
        
        // Check for canvas elements
        const canvasElements = document.querySelectorAll('canvas').length;
        
        // Check for window globals
        const hasGraph3d = typeof window.graph3d !== 'undefined';
        const hasGraphManager = typeof window.graphManager !== 'undefined';
        
        // Check if graph data is loaded
        let nodeCount = 0;
        if (window.graph3d && typeof window.graph3d.graphData === 'function') {
          const data = window.graph3d.graphData();
          nodeCount = data?.nodes?.length || 0;
        }
        
        return {
          loadingHidden: isLoadingHidden,
          canvasCount: canvasElements,
          hasGraph3d,
          hasGraphManager,
          nodeCount,
          readyState: document.readyState
        };
      });
      
      console.log(`Attempt ${attempts}/${maxAttempts} - Status:`, JSON.stringify(status, null, 2));
      
      // Consider it initialized if loading is hidden OR we have canvas elements OR we have nodes
      if (status.loadingHidden || status.canvasCount > 0 || status.nodeCount > 0) {
        graphInitialized = true;
        console.log('✅ Graph appears to be initialized!');
        break;
      }
      
      // Take periodic screenshots
      if (attempts % 20 === 0) {
        await page.screenshot({ 
          path: `test-results/screenshots/debug-nodes-attempt-${attempts}.png`,
          fullPage: true 
        });
        console.log(`📸 Screenshot taken at attempt ${attempts}`);
      }
    }
    
    // Take final screenshot regardless of success
    await page.screenshot({ 
      path: 'test-results/screenshots/debug-nodes-final.png',
      fullPage: true 
    });
    
    // Get final detailed status
    const finalStatus = await page.evaluate(() => {
      const loadingOverlay = document.getElementById('loading-overlay');
      const errorMessage = document.getElementById('error-message');
      
      return {
        loading: {
          exists: !!loadingOverlay,
          display: loadingOverlay?.style?.display || 'unknown',
          visible: loadingOverlay ? !loadingOverlay.hidden && loadingOverlay.style.display !== 'none' : false
        },
        error: {
          exists: !!errorMessage,
          visible: errorMessage ? !errorMessage.hidden && errorMessage.style.display !== 'none' : false,
          text: errorMessage?.textContent || ''
        },
        canvas: {
          count: document.querySelectorAll('canvas').length,
          elements: Array.from(document.querySelectorAll('canvas')).map(c => ({
            width: c.width,
            height: c.height,
            style: c.style.cssText
          }))
        },
        globals: {
          hasWindow: typeof window !== 'undefined',
          hasTHREE: typeof window.THREE !== 'undefined',
          hasForceGraph3D: typeof window.ForceGraph3D !== 'undefined',
          hasGraph3d: typeof window.graph3d !== 'undefined',
          hasGraphManager: typeof window.graphManager !== 'undefined'
        },
        graphData: (() => {
          try {
            if (window.graph3d && typeof window.graph3d.graphData === 'function') {
              const data = window.graph3d.graphData();
              return {
                nodes: data?.nodes?.length || 0,
                links: data?.links?.length || 0
              };
            }
            return { nodes: 0, links: 0 };
          } catch (e) {
            return { error: e.message };
          }
        })()
      };
    });
    
    console.log('📊 Final status:', JSON.stringify(finalStatus, null, 2));
    console.log('📝 Console messages:', consoleMessages.slice(-10)); // Last 10 messages
    console.log('❌ Errors:', errors);
    
    console.log(`✅ Graph nodes debug test completed after ${attempts} attempts`);
  });
  
  test('should manually hide loading overlay and check for hidden graph', async ({ page }) => {
    console.log('🔧 Manually removing loading overlay to check hidden graph...');
    
    await page.goto('http://localhost:5002/graph');
    await page.waitForTimeout(10000); // Wait 10 seconds for initialization attempts
    
    // Manually hide the loading overlay
    await page.evaluate(() => {
      const loadingOverlay = document.getElementById('loading-overlay');
      if (loadingOverlay) {
        loadingOverlay.style.display = 'none';
      }
    });
    
    await page.waitForTimeout(2000);
    
    // Take screenshot with loading overlay hidden
    await page.screenshot({ 
      path: 'test-results/screenshots/debug-nodes-overlay-hidden.png',
      fullPage: true 
    });
    
    // Check what's visible now
    const hiddenContent = await page.evaluate(() => {
      return {
        canvasElements: document.querySelectorAll('canvas').length,
        graphCanvasContent: document.getElementById('graph-canvas')?.innerHTML || 'empty',
        visibleElements: Array.from(document.querySelectorAll('*')).filter(el => {
          const style = window.getComputedStyle(el);
          return style.display !== 'none' && style.visibility !== 'hidden' && el.offsetWidth > 0 && el.offsetHeight > 0;
        }).length
      };
    });
    
    console.log('👀 Hidden content revealed:', JSON.stringify(hiddenContent, null, 2));
  });
});