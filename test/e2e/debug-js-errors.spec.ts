/**
 * Debug JavaScript Errors in Detail
 * 
 * This test captures ALL JavaScript console output and errors
 * to identify exactly why the graph initialization is failing
 */

import { test, expect } from '@playwright/test';

test.describe('Debug JavaScript Execution', () => {
  
  test('should capture all console output and identify initialization failure', async ({ page }) => {
    console.log('🔍 Starting detailed JavaScript debugging...');
    
    // Arrays to capture all output
    const allLogs: string[] = [];
    const errors: string[] = [];
    const warnings: string[] = [];
    const exceptions: string[] = [];
    
    // Capture ALL console messages
    page.on('console', msg => {
      const text = msg.text();
      const type = msg.type();
      const timestamp = new Date().toISOString();
      
      allLogs.push(`[${timestamp}] ${type.toUpperCase()}: ${text}`);
      
      if (type === 'error') {
        errors.push(text);
      } else if (type === 'warning') {
        warnings.push(text);
      }
    });
    
    // Capture page errors (unhandled exceptions)
    page.on('pageerror', error => {
      const errorDetail = {
        message: error.message,
        stack: error.stack,
        name: error.name
      };
      exceptions.push(JSON.stringify(errorDetail, null, 2));
      allLogs.push(`[PAGE ERROR] ${error.message}`);
    });
    
    // Capture request failures
    page.on('requestfailed', request => {
      const failure = `Request failed: ${request.url()} - ${request.failure()?.errorText}`;
      allLogs.push(`[REQUEST FAILED] ${failure}`);
    });
    
    // Navigate with detailed monitoring
    console.log('🌐 Navigating to graph page...');
    await page.goto('http://localhost:5002/graph', { waitUntil: 'networkidle' });
    
    console.log('⏳ Waiting for JavaScript execution...');
    await page.waitForTimeout(10000); // Wait 10 seconds for full execution
    
    // Check specific JavaScript execution points
    const executionStatus = await page.evaluate(() => {
      const results = {
        timestamp: new Date().toISOString(),
        windowObjectsAvailable: {
          window: typeof window !== 'undefined',
          document: typeof document !== 'undefined',
          THREE: typeof window.THREE !== 'undefined',
          ForceGraph3D: typeof window.ForceGraph3D !== 'undefined'
        },
        domElements: {
          graphContainer: !!document.getElementById('graph-canvas'),
          loadingOverlay: !!document.getElementById('loading-overlay'),
          controlsPanel: !!document.getElementById('controls-panel')
        },
        applicationObjects: {
          graph3d: typeof window.graph3d !== 'undefined',
          graphManager: typeof window.graphManager !== 'undefined',
          app: typeof window.app !== 'undefined'
        },
        moduleLoadStatus: {
          scriptsCount: document.scripts.length,
          moduleScripts: Array.from(document.scripts).filter(s => s.type === 'module').length,
          lastScriptSrc: Array.from(document.scripts).pop()?.src || 'none'
        }
      };
      
      // Try to execute the same initialization code manually
      try {
        if (typeof window.ForceGraph3D === 'function' && typeof window.THREE === 'object') {
          results.manualInitTest = 'Libraries available for manual initialization';
        } else {
          results.manualInitTest = 'Libraries not available';
        }
      } catch (e) {
        results.manualInitTest = `Error during manual test: ${e.message}`;
      }
      
      return results;
    });
    
    // Wait a bit more and check again
    await page.waitForTimeout(5000);
    
    // Take screenshot of current state
    await page.screenshot({ 
      path: 'test-results/screenshots/debug-js-detailed.png',
      fullPage: true 
    });
    
    // Output all collected information
    console.log('📊 Execution Status:', JSON.stringify(executionStatus, null, 2));
    console.log('\n📝 All Console Logs:');
    allLogs.forEach(log => console.log(`  ${log}`));
    
    if (errors.length > 0) {
      console.log('\n❌ JavaScript Errors:');
      errors.forEach(error => console.log(`  ERROR: ${error}`));
    }
    
    if (warnings.length > 0) {
      console.log('\n⚠️ JavaScript Warnings:');
      warnings.forEach(warning => console.log(`  WARNING: ${warning}`));
    }
    
    if (exceptions.length > 0) {
      console.log('\n💥 Unhandled Exceptions:');
      exceptions.forEach(exception => console.log(`  EXCEPTION: ${exception}`));
    }
    
    console.log(`\n📈 Summary: ${allLogs.length} total logs, ${errors.length} errors, ${warnings.length} warnings, ${exceptions.length} exceptions`);
  });
});