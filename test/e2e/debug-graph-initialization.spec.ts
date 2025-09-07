/**
 * Debug Test for Graph Page Initialization Issues
 * 
 * This test specifically targets the "spinning forever" issue on localhost:5002/graph
 * Follows TDD principles - write failing test first to identify the exact problem.
 * 
 * The user reported:
 * - Graph page shows "Initializing Knowledge Galaxy..." spinner indefinitely
 * - Backend confirmed working: 125 nodes, 16 links returned correctly
 * - API data structure issues were fixed
 * 
 * This test will help identify if the issue is:
 * 1. Frontend JavaScript not loading
 * 2. API calls failing
 * 3. 3D rendering not initializing
 * 4. UI state management issues
 */

import { test, expect } from '@playwright/test';

test.describe('Debug: Graph Page Initialization on localhost:5002', () => {
  
  test.beforeEach(async ({ page }) => {
    // Set up error capturing
    const consoleErrors: string[] = [];
    const pageErrors: string[] = [];
    const networkErrors: string[] = [];
    
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(`Console: ${msg.text()}`);
      }
    });
    
    page.on('pageerror', error => {
      pageErrors.push(`Page: ${error.message}`);
    });
    
    page.on('response', response => {
      if (!response.ok()) {
        networkErrors.push(`Network: ${response.status()} ${response.url()}`);
      }
    });
    
    // Store errors in page context for later retrieval
    await page.addInitScript(() => {
      window.testErrors = {
        console: [],
        page: [],
        network: []
      };
    });
  });

  test('FAILING: Navigate to /graph and capture initial state', async ({ page }) => {
    console.log('🚀 Starting navigation to localhost:5002/graph...');
    
    // Navigate to the specific graph endpoint
    const response = await page.goto('http://localhost:5002/graph');
    expect(response?.status()).toBe(200);
    
    // Take screenshot immediately after navigation
    await page.screenshot({ 
      path: 'test-results/debug-graph-initial-state.png',
      fullPage: true 
    });
    console.log('📸 Initial state screenshot saved');
    
    // Wait for basic page load
    await page.waitForLoadState('networkidle');
    
    // Check if page title loaded
    const title = await page.title();
    console.log(`📄 Page title: "${title}"`);
    
    // Take second screenshot after network idle
    await page.screenshot({ 
      path: 'test-results/debug-graph-after-network-idle.png',
      fullPage: true 
    });
    console.log('📸 After network idle screenshot saved');
  });

  test('FAILING: Check for initialization spinner behavior', async ({ page }) => {
    console.log('🔄 Testing spinner behavior...');
    
    await page.goto('http://localhost:5002/graph');
    await page.waitForLoadState('networkidle');
    
    // Look for the initialization spinner
    const spinnerSelectors = [
      '[data-testid="loading-spinner"]',
      '.loading-spinner',
      '.spinner',
      '*:contains("Initializing Knowledge Galaxy")',
      '*:contains("Loading")',
      '*:contains("Initializing")'
    ];
    
    let spinnerFound = false;
    let spinnerSelector = '';
    
    for (const selector of spinnerSelectors) {
      try {
        const element = await page.locator(selector).first();
        if (await element.isVisible({ timeout: 1000 })) {
          spinnerFound = true;
          spinnerSelector = selector;
          console.log(`✅ Found spinner with selector: ${selector}`);
          break;
        }
      } catch (e) {
        // Selector not found, continue
      }
    }
    
    if (!spinnerFound) {
      // Check for any text containing initialization messages
      const bodyText = await page.textContent('body');
      console.log('📝 Full page text content:', bodyText);
      
      if (bodyText?.includes('Initializing')) {
        spinnerFound = true;
        console.log('✅ Found initialization text in page content');
      }
    }
    
    // Take screenshot showing current state
    await page.screenshot({ 
      path: 'test-results/debug-spinner-check.png',
      fullPage: true 
    });
    
    console.log(`🔄 Spinner found: ${spinnerFound} (${spinnerSelector})`);
    
    if (spinnerFound) {
      // Wait for spinner to potentially disappear
      console.log('⏱️ Waiting 10 seconds to see if spinner disappears...');
      await page.waitForTimeout(10000);
      
      // Take screenshot after waiting
      await page.screenshot({ 
        path: 'test-results/debug-after-spinner-wait.png',
        fullPage: true 
      });
      
      // Check if spinner is still visible
      let stillSpinning = true;
      try {
        if (spinnerSelector) {
          stillSpinning = await page.locator(spinnerSelector).first().isVisible();
        } else {
          const bodyText = await page.textContent('body');
          stillSpinning = bodyText?.includes('Initializing') || false;
        }
      } catch (e) {
        stillSpinning = false;
      }
      
      console.log(`🔄 Still spinning after 10s: ${stillSpinning}`);
      
      // This assertion will fail if spinner is stuck - that's what we want to identify
      expect(stillSpinning, 'Spinner should not be stuck after 10 seconds').toBe(false);
    }
  });

  test('FAILING: Verify API data loading from /api/graph/data', async ({ page }) => {
    console.log('🌐 Testing API data loading...');
    
    await page.goto('http://localhost:5002/graph');
    
    // Test direct API call
    const apiResponse = await page.request.get('http://localhost:5002/api/graph/data');
    console.log(`🔗 API response status: ${apiResponse.status()}`);
    
    if (apiResponse.ok()) {
      const apiData = await apiResponse.json();
      console.log(`📊 API data received: ${apiData.nodes?.length || 0} nodes, ${apiData.links?.length || 0} links`);
      
      // Expected data based on user report
      expect(apiData.nodes?.length).toBe(125);
      expect(apiData.links?.length).toBe(16);
      
      // Check data structure
      if (apiData.nodes?.length > 0) {
        const firstNode = apiData.nodes[0];
        console.log('🔍 First node structure:', JSON.stringify(firstNode, null, 2));
        
        // Verify node has required properties for 3D rendering
        expect(firstNode).toHaveProperty('id');
        // Check for common 3D properties
        const has3DProps = firstNode.hasOwnProperty('x') || 
                           firstNode.hasOwnProperty('position') || 
                           firstNode.hasOwnProperty('fx');
        console.log(`📍 Node has 3D properties: ${has3DProps}`);
      }
      
      if (apiData.links?.length > 0) {
        const firstLink = apiData.links[0];
        console.log('🔗 First link structure:', JSON.stringify(firstLink, null, 2));
        
        // Verify link has required properties
        expect(firstLink).toHaveProperty('source');
        expect(firstLink).toHaveProperty('target');
      }
    } else {
      console.log(`❌ API call failed with status: ${apiResponse.status()}`);
      const errorText = await apiResponse.text();
      console.log(`❌ Error response: ${errorText}`);
      
      // This will fail if API is broken - helping identify the issue
      expect(apiResponse.ok(), `API should respond successfully but got ${apiResponse.status()}: ${errorText}`).toBe(true);
    }
  });

  test('FAILING: Check 3D graph canvas presence and initialization', async ({ page }) => {
    console.log('🖼️ Testing 3D canvas initialization...');
    
    await page.goto('http://localhost:5002/graph');
    await page.waitForLoadState('networkidle');
    
    // Wait a bit for potential JavaScript initialization
    await page.waitForTimeout(5000);
    
    // Look for canvas elements
    const canvasElements = await page.locator('canvas').count();
    console.log(`🖼️ Found ${canvasElements} canvas element(s)`);
    
    await page.screenshot({ 
      path: 'test-results/debug-canvas-check.png',
      fullPage: true 
    });
    
    if (canvasElements > 0) {
      // Check canvas properties
      const canvasInfo = await page.evaluate(() => {
        const canvas = document.querySelector('canvas');
        if (!canvas) return null;
        
        return {
          width: canvas.width,
          height: canvas.height,
          offsetWidth: canvas.offsetWidth,
          offsetHeight: canvas.offsetHeight,
          style: {
            display: canvas.style.display,
            visibility: canvas.style.visibility,
            width: canvas.style.width,
            height: canvas.style.height
          },
          hasWebGL: !!(canvas.getContext('webgl') || canvas.getContext('experimental-webgl')),
          hasWebGL2: !!canvas.getContext('webgl2'),
          parentElement: canvas.parentElement?.tagName,
          classList: Array.from(canvas.classList)
        };
      });
      
      console.log('🖼️ Canvas info:', JSON.stringify(canvasInfo, null, 2));
      
      // Basic canvas assertions
      expect(canvasInfo?.width).toBeGreaterThan(0);
      expect(canvasInfo?.height).toBeGreaterThan(0);
      expect(canvasInfo?.hasWebGL).toBe(true);
    } else {
      // No canvas found - this might be the issue
      console.log('❌ No canvas elements found on the page');
      
      // Check if there are any containers where canvas should be
      const containerSelectors = [
        '#graph-container',
        '.graph-container',
        '#visualization',
        '.visualization',
        '#graph3d',
        '.graph3d',
        '[data-testid="graph-container"]'
      ];
      
      for (const selector of containerSelectors) {
        const container = await page.locator(selector).count();
        if (container > 0) {
          console.log(`📦 Found potential container: ${selector}`);
          const containerHTML = await page.locator(selector).innerHTML();
          console.log(`📦 Container content: ${containerHTML.substring(0, 200)}...`);
        }
      }
      
      // This will fail if no canvas is found - indicating the 3D initialization issue
      expect(canvasElements, 'At least one canvas element should be present for 3D visualization').toBeGreaterThan(0);
    }
  });

  test('FAILING: Monitor JavaScript loading and execution', async ({ page }) => {
    console.log('📜 Testing JavaScript loading...');
    
    const allRequests: string[] = [];
    const failedRequests: string[] = [];
    const jsRequests: string[] = [];
    
    page.on('request', request => {
      allRequests.push(request.url());
      if (request.url().endsWith('.js')) {
        jsRequests.push(request.url());
      }
    });
    
    page.on('response', response => {
      if (!response.ok() && response.url().endsWith('.js')) {
        failedRequests.push(`${response.status()} ${response.url()}`);
      }
    });
    
    await page.goto('http://localhost:5002/graph');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(3000);
    
    console.log(`📜 Total requests: ${allRequests.length}`);
    console.log(`📜 JavaScript requests: ${jsRequests.length}`);
    console.log(`📜 Failed JS requests: ${failedRequests.length}`);
    
    if (jsRequests.length > 0) {
      console.log('📜 JavaScript files loaded:');
      jsRequests.forEach(url => console.log(`   ${url}`));
    }
    
    if (failedRequests.length > 0) {
      console.log('❌ Failed JavaScript requests:');
      failedRequests.forEach(req => console.log(`   ${req}`));
    }
    
    // Check if critical JavaScript libraries are loaded
    const libraryCheck = await page.evaluate(() => {
      return {
        hasJQuery: typeof window.$ !== 'undefined',
        hasThreeJS: typeof window.THREE !== 'undefined',
        hasForceGraph3D: typeof window.ForceGraph3D !== 'undefined',
        hasD3: typeof window.d3 !== 'undefined',
        
        // Check for custom graph objects
        hasGraph3D: typeof window.graph3d !== 'undefined',
        hasGraphManager: typeof window.graphManager !== 'undefined',
        hasApp: typeof window.app !== 'undefined',
        
        // Check for any graph-related functions
        windowKeys: Object.keys(window).filter(key => 
          key.toLowerCase().includes('graph') || 
          key.toLowerCase().includes('three') ||
          key.toLowerCase().includes('force')
        )
      };
    });
    
    console.log('📚 JavaScript libraries check:', JSON.stringify(libraryCheck, null, 2));
    
    // These assertions will help identify missing dependencies
    expect(failedRequests.length, `Failed JS requests: ${failedRequests.join(', ')}`).toBe(0);
    
    // Check for critical 3D libraries
    if (!libraryCheck.hasThreeJS && !libraryCheck.hasForceGraph3D) {
      console.log('❌ Neither THREE.js nor ForceGraph3D found - this may be the root cause');
    }
  });

  test('Capture comprehensive error report', async ({ page }) => {
    console.log('📋 Generating comprehensive error report...');
    
    const consoleMessages: string[] = [];
    const networkRequests: Array<{url: string, status: number, method: string}> = [];
    
    page.on('console', msg => {
      consoleMessages.push(`[${msg.type()}] ${msg.text()}`);
    });
    
    page.on('response', response => {
      networkRequests.push({
        url: response.url(),
        status: response.status(),
        method: response.request().method()
      });
    });
    
    await page.goto('http://localhost:5002/graph');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(10000); // Wait 10 seconds to observe behavior
    
    // Take final screenshot
    await page.screenshot({ 
      path: 'test-results/debug-final-state.png',
      fullPage: true 
    });
    
    // Generate HTML report
    const reportHTML = await page.evaluate(() => {
      return {
        url: window.location.href,
        title: document.title,
        bodyHTML: document.body.innerHTML.length > 5000 
          ? document.body.innerHTML.substring(0, 5000) + '...[truncated]'
          : document.body.innerHTML,
        hasCanvas: document.querySelectorAll('canvas').length,
        hasSpinner: document.body.textContent?.includes('Initializing') || false,
        windowObjects: Object.keys(window).filter(key => 
          key.includes('graph') || key.includes('three') || key.includes('force')
        )
      };
    });
    
    console.log('\n🔍 COMPREHENSIVE ERROR REPORT');
    console.log('===============================');
    console.log(`📍 URL: ${reportHTML.url}`);
    console.log(`📄 Title: ${reportHTML.title}`);
    console.log(`🖼️ Canvas elements: ${reportHTML.hasCanvas}`);
    console.log(`🔄 Has spinner: ${reportHTML.hasSpinner}`);
    console.log(`🔧 Graph-related window objects: ${reportHTML.windowObjects.join(', ')}`);
    console.log(`📜 Console messages: ${consoleMessages.length}`);
    console.log(`🌐 Network requests: ${networkRequests.length}`);
    
    if (consoleMessages.length > 0) {
      console.log('\n📜 Console Messages:');
      consoleMessages.slice(0, 10).forEach(msg => console.log(`   ${msg}`));
      if (consoleMessages.length > 10) {
        console.log(`   ... and ${consoleMessages.length - 10} more messages`);
      }
    }
    
    const failedRequests = networkRequests.filter(req => req.status >= 400);
    if (failedRequests.length > 0) {
      console.log('\n❌ Failed Network Requests:');
      failedRequests.forEach(req => console.log(`   ${req.status} ${req.method} ${req.url}`));
    }
    
    console.log('\n📸 Screenshots saved:');
    console.log('   - test-results/debug-graph-initial-state.png');
    console.log('   - test-results/debug-graph-after-network-idle.png');
    console.log('   - test-results/debug-spinner-check.png');
    console.log('   - test-results/debug-after-spinner-wait.png');
    console.log('   - test-results/debug-canvas-check.png');
    console.log('   - test-results/debug-final-state.png');
    
    // Don't fail this test - it's just for reporting
    console.log('\n✅ Error report generated successfully');
  });
});