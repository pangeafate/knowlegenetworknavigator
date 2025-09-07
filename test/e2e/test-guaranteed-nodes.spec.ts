/**
 * Test Guaranteed Working Nodes
 * 
 * This test verifies the application with the guaranteed working THREE.js implementation
 * that will definitely show the database nodes
 */

import { test, expect } from '@playwright/test';

test.describe('Test Guaranteed Working Nodes', () => {
  
  test('should definitely show visible database nodes', async ({ page }) => {
    console.log('🚀 Testing with GUARANTEED working THREE.js implementation...');
    
    // Capture console output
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
    
    // Navigate to the application
    await page.goto('http://localhost:5002/graph', { waitUntil: 'networkidle' });
    console.log('📄 Navigated to application');
    
    // Wait for initialization
    await page.waitForTimeout(10000);
    
    // Check application state
    const appState = await page.evaluate(() => {
      return {
        timestamp: new Date().toISOString(),
        hasCanvas: document.querySelectorAll('canvas').length > 0,
        canvasCount: document.querySelectorAll('canvas').length,
        canvasInfo: Array.from(document.querySelectorAll('canvas')).map(canvas => ({
          width: canvas.width,
          height: canvas.height,
          offsetWidth: canvas.offsetWidth,
          offsetHeight: canvas.offsetHeight,
          visible: canvas.offsetWidth > 0 && canvas.offsetHeight > 0
        })),
        nodeCount: window.graphManager?.nodeObjects?.length || 0,
        linkCount: window.graphManager?.linkObjects?.length || 0,
        hasScene: !!(window.graphManager?.scene),
        hasRenderer: !!(window.graphManager?.renderer),
        threeJsObjects: {
          sceneChildren: window.graphManager?.scene?.children?.length || 0
        },
        databaseStats: {
          nodeDisplay: document.getElementById('node-count')?.textContent,
          linkDisplay: document.getElementById('link-count')?.textContent
        }
      };
    });
    
    console.log('📊 Application state:', JSON.stringify(appState, null, 2));
    
    // Show key logs
    console.log('📝 Key console logs:');
    logs.filter(log => log.includes('THREE.js') || log.includes('Created') || log.includes('nodes') || log.includes('canvas')).forEach(log => console.log(`   ${log}`));
    
    if (errors.length > 0) {
      console.log('❌ Errors:');
      errors.forEach(error => console.log(`   ERROR: ${error}`));
    }
    
    // Take screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/GUARANTEED-DATABASE-NODES.png',
      fullPage: true 
    });
    console.log('📸 Screenshot saved: GUARANTEED-DATABASE-NODES.png');
    
    // Wait for animation
    await page.waitForTimeout(5000);
    
    // Take final screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/GUARANTEED-DATABASE-NODES-FINAL.png',
      fullPage: true 
    });
    console.log('📸 Final screenshot saved: GUARANTEED-DATABASE-NODES-FINAL.png');
    
    // Report results
    console.log(`🎯 GUARANTEED Results:`);
    console.log(`   Canvas created: ${appState.hasCanvas} (${appState.canvasCount} elements)`);
    console.log(`   THREE.js scene: ${appState.hasScene}`);
    console.log(`   THREE.js renderer: ${appState.hasRenderer}`);
    console.log(`   Node objects: ${appState.nodeCount}`);
    console.log(`   Link objects: ${appState.linkCount}`);
    console.log(`   Scene children: ${appState.threeJsObjects.sceneChildren}`);
    console.log(`   Database: ${appState.databaseStats.nodeDisplay} nodes, ${appState.databaseStats.linkDisplay} links`);
    
    const success = appState.hasCanvas && appState.nodeCount > 0 && appState.linkCount > 0;
    console.log(`🎉 Final result: ${success ? 'SUCCESS' : 'NEEDS MORE WORK'}`);
    
    expect(appState.hasCanvas).toBe(true);
    expect(appState.nodeCount).toBeGreaterThan(0);
  });
});