/**
 * Test Final Real Application
 * 
 * This test verifies the final fixed application with the updated GraphManager
 * shows the actual database nodes in the 3D visualization
 */

import { test, expect } from '@playwright/test';

test.describe('Test Final Real Application', () => {
  
  test('should show database nodes in real application', async ({ page }) => {
    console.log('🚀 Testing FINAL REAL application with fixed GraphManager...');
    
    // Capture all console output
    const logs: string[] = [];
    const errors: string[] = [];
    
    page.on('console', msg => {
      const text = msg.text();
      logs.push(`[${msg.type()}] ${text}`);
      if (msg.type() === 'error') {
        errors.push(text);
      }
    });
    
    page.on('pageerror', error => {
      errors.push(`Page error: ${error.message}`);
    });
    
    // Navigate to the real application
    await page.goto('http://localhost:5002/graph', { waitUntil: 'networkidle' });
    
    console.log('📄 Navigated to final real application');
    
    // Wait for initialization
    await page.waitForTimeout(15000);
    
    // Check the application state
    const finalState = await page.evaluate(() => {
      return {
        timestamp: new Date().toISOString(),
        loadingVisible: document.getElementById('loading-overlay')?.style.display !== 'none',
        errorVisible: document.getElementById('error-message')?.style.display === 'block',
        errorText: document.getElementById('error-message')?.textContent || '',
        hasGraph3d: typeof window.graph3d !== 'undefined',
        hasGraphManager: typeof window.graphManager !== 'undefined',
        canvasCount: document.querySelectorAll('canvas').length,
        canvasDetails: Array.from(document.querySelectorAll('canvas')).map((canvas, i) => ({
          index: i,
          width: canvas.width,
          height: canvas.height,
          offsetWidth: canvas.offsetWidth,
          offsetHeight: canvas.offsetHeight,
          parentId: canvas.parentElement?.id
        })),
        nodeCount: window.graph3d && typeof window.graph3d.graphData === 'function' ? 
          window.graph3d.graphData().nodes?.length : 0,
        linkCount: window.graph3d && typeof window.graph3d.graphData === 'function' ? 
          window.graph3d.graphData().links?.length : 0,
        uiStats: {
          nodeDisplay: document.getElementById('node-count')?.textContent,
          linkDisplay: document.getElementById('link-count')?.textContent
        },
        graphManagerState: {
          hasScene: window.graphManager?.scene !== null,
          hasRenderer: window.graphManager?.renderer !== null,
          hasCamera: window.graphManager?.camera !== null,
          nodeObjects: window.graphManager?.nodeObjects?.length || 0,
          linkObjects: window.graphManager?.linkObjects?.length || 0
        }
      };
    });
    
    console.log('📊 Final real app state:', JSON.stringify(finalState, null, 2));
    
    // Show recent logs (last 20)
    console.log('📝 Recent console logs:');
    logs.slice(-20).forEach(log => console.log(`   ${log}`));
    
    if (errors.length > 0) {
      console.log('❌ Errors detected:');
      errors.forEach(error => console.log(`   ERROR: ${error}`));
    }
    
    // Take screenshot of the FINAL real application
    await page.screenshot({ 
      path: 'test-results/screenshots/FINAL-REAL-APP-WITH-NODES.png',
      fullPage: true 
    });
    console.log('📸 FINAL screenshot saved: FINAL-REAL-APP-WITH-NODES.png');
    
    // Wait for any animation
    await page.waitForTimeout(3000);
    
    // Take animated screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/FINAL-REAL-APP-ANIMATED.png',
      fullPage: true 
    });
    console.log('📸 Animated screenshot saved: FINAL-REAL-APP-ANIMATED.png');
    
    // Verify success
    const isSuccess = !finalState.errorVisible && 
                      finalState.hasGraph3d && 
                      finalState.canvasCount > 0 && 
                      finalState.nodeCount > 0;
    
    console.log(`🎯 Final Results:`);
    console.log(`   ✅ Loading completed: ${!finalState.loadingVisible}`);
    console.log(`   ✅ No errors: ${!finalState.errorVisible && errors.length === 0}`);
    console.log(`   ✅ Graph3D initialized: ${finalState.hasGraph3d}`);
    console.log(`   ✅ Canvas created: ${finalState.canvasCount > 0} (${finalState.canvasCount} canvas elements)`);
    console.log(`   ✅ Database nodes loaded: ${finalState.nodeCount} nodes, ${finalState.linkCount} links`);
    console.log(`   ✅ THREE.js objects: ${finalState.graphManagerState.nodeObjects} nodes, ${finalState.graphManagerState.linkObjects} links`);
    
    if (isSuccess) {
      console.log(`🎉 SUCCESS: Real application fully working with visible ${finalState.nodeCount} nodes!`);
    } else {
      console.log(`⚠️ Issue detected - checking details...`);
    }
    
    expect(finalState.nodeCount).toBeGreaterThan(0);
    expect(finalState.canvasCount).toBeGreaterThan(0);
  });
});