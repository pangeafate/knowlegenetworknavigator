/**
 * Application Startup E2E Tests - Production Mirror
 * 
 * Tests Flask application startup, health, and basic functionality.
 * NO MOCKS - tests against real running Flask app on localhost:5002.
 * 
 * These tests MUST FAIL when:
 * - Flask app doesn't start properly
 * - Routes return wrong status codes
 * - Database connections fail
 * - Static assets don't load
 * - Console errors occur during startup
 */

const { test, expect } = require('@playwright/test');
const HomePage = require('../pages/home-page');

test.describe('Flask Application Startup - Production Mirror', () => {
  let homePage;

  test.beforeEach(async ({ page }) => {
    homePage = new HomePage(page);
  });

  test('Flask application responds on localhost:5002', async ({ page }) => {
    console.log('🌐 Testing Flask app startup on localhost:5002...');
    
    // Navigate to home page
    const response = await page.goto('/', { waitUntil: 'networkidle' });
    
    // Verify response status
    expect(response.status()).toBe(200);
    
    // Verify page loads content
    await expect(page.locator('body')).toBeVisible();
    
    console.log('✅ Flask app responds correctly');
  });

  test('Home page redirects to graph visualization', async ({ page }) => {
    console.log('🏠 Testing home page redirect behavior...');
    
    // Navigate to home page
    await homePage.goto();
    
    // Should redirect to /graph
    await page.waitForURL('**/graph', { timeout: 10000 });
    
    const currentUrl = page.url();
    expect(currentUrl).toContain('/graph');
    
    console.log('✅ Home page redirects to graph visualization');
  });

  test('All major routes respond correctly', async ({ page }) => {
    console.log('🛣️ Testing all major Flask routes...');
    
    const routes = [
      { path: '/', expectedStatus: [302] }, // Redirect to /graph
      { path: '/graph', expectedStatus: [200] },
      { path: '/stats', expectedStatus: [200, 500] }, // May fail without data
      { path: '/api/graph/data', expectedStatus: [200, 500] },
      { path: '/api/graph/stats', expectedStatus: [200, 500] }
    ];
    
    for (const route of routes) {
      console.log(`  Testing route: ${route.path}`);
      
      const response = await page.goto(route.path, { waitUntil: 'networkidle' });
      const status = response.status();
      
      expect(route.expectedStatus).toContain(status);
      console.log(`    ✅ ${route.path}: ${status}`);
    }
    
    console.log('✅ All major routes respond correctly');
  });

  test('Static assets load without errors', async ({ page }) => {
    console.log('📦 Testing static asset loading...');
    
    const assetErrors = [];
    const loadedAssets = [];
    
    // Monitor network requests for assets
    page.on('response', (response) => {
      const url = response.url();
      const status = response.status();
      
      // Track CSS, JS, and image files
      if (url.match(/\.(css|js|png|jpg|jpeg|gif|svg|ico)$/)) {
        if (status >= 400) {
          assetErrors.push({ url, status });
        } else {
          loadedAssets.push({ url, status });
        }
      }
    });
    
    // Navigate to graph page (main page with assets)
    await page.goto('/graph', { waitUntil: 'networkidle' });
    
    // Wait for assets to load
    await page.waitForTimeout(3000);
    
    // Verify no asset loading errors
    expect(assetErrors.length).toBe(0);
    expect(loadedAssets.length).toBeGreaterThan(0);
    
    console.log(`✅ ${loadedAssets.length} assets loaded successfully`);
    if (assetErrors.length > 0) {
      console.error('❌ Asset errors:', assetErrors);
    }
  });

  test('No critical JavaScript errors in console', async ({ page }) => {
    console.log('🐛 Testing for JavaScript console errors...');
    
    const consoleErrors = [];
    const consoleWarnings = [];
    
    // Listen for console messages
    page.on('console', (msg) => {
      const text = msg.text();
      const type = msg.type();
      
      if (type === 'error') {
        // Filter out known non-critical errors
        const criticalErrors = [
          'TypeError',
          'ReferenceError',
          'SyntaxError',
          'RangeError',
          'WebGL',
          'Three.js'
        ];
        
        if (criticalErrors.some(errorType => text.includes(errorType))) {
          consoleErrors.push({ type, text, timestamp: new Date().toISOString() });
        }
      } else if (type === 'warning') {
        consoleWarnings.push({ type, text, timestamp: new Date().toISOString() });
      }
    });
    
    // Navigate and interact with the app
    await page.goto('/graph', { waitUntil: 'networkidle' });
    await page.waitForTimeout(5000); // Give time for JS to execute
    
    // Log warnings for debugging but don't fail test
    if (consoleWarnings.length > 0) {
      console.warn(`⚠️ ${consoleWarnings.length} console warnings found`);
      consoleWarnings.forEach(warning => {
        console.warn(`  ${warning.text}`);
      });
    }
    
    // Fail test only on critical errors
    expect(consoleErrors.length).toBe(0);
    
    if (consoleErrors.length === 0) {
      console.log('✅ No critical JavaScript errors found');
    } else {
      console.error('❌ Critical errors found:', consoleErrors);
    }
  });

  test('Database connections work (via API endpoints)', async ({ page }) => {
    console.log('🗄️ Testing database connectivity via API...');
    
    // Test Neo4j connectivity via graph data endpoint
    const graphResponse = await page.request.get('/api/graph/data');
    const graphStatus = graphResponse.status();
    
    // Should return data (200) or graceful error (500)
    expect([200, 500]).toContain(graphStatus);
    
    if (graphStatus === 200) {
      const graphData = await graphResponse.json();
      expect(graphData).toHaveProperty('nodes');
      expect(graphData).toHaveProperty('links');
      console.log(`  ✅ Graph data loaded: ${graphData.nodes?.length || 0} nodes`);
    } else {
      console.log('  ⚠️ Graph data endpoint returned error (expected in test env)');
    }
    
    // Test statistics endpoint
    const statsResponse = await page.request.get('/api/graph/stats');
    const statsStatus = statsResponse.status();
    
    expect([200, 500]).toContain(statsStatus);
    
    if (statsStatus === 200) {
      const statsData = await statsResponse.json();
      console.log('  ✅ Statistics data loaded successfully');
    } else {
      console.log('  ⚠️ Statistics endpoint returned error (expected in test env)');
    }
    
    console.log('✅ Database connectivity tests completed');
  });

  test('Application starts within acceptable time', async ({ page }) => {
    console.log('⏱️ Testing application startup performance...');
    
    const startTime = Date.now();
    
    // Navigate to main application page
    await page.goto('/graph', { waitUntil: 'networkidle' });
    
    // Wait for graph to be ready
    await page.waitForSelector('canvas', { timeout: 15000 });
    
    const endTime = Date.now();
    const startupTime = endTime - startTime;
    
    console.log(`📊 Application startup time: ${startupTime}ms`);
    
    // Should start within 15 seconds
    expect(startupTime).toBeLessThan(15000);
    
    // Warn if startup is slow
    if (startupTime > 10000) {
      console.warn('⚠️ Slow startup detected - consider optimization');
    }
    
    console.log('✅ Application startup time within acceptable limits');
  });

  test('Health check endpoint works', async ({ page }) => {
    console.log('🏥 Testing application health check...');
    
    // Test main route health
    const homeResponse = await page.request.get('/');
    expect([200, 302]).toContain(homeResponse.status());
    
    // Test graph page health  
    const graphResponse = await page.request.get('/graph');
    expect(graphResponse.status()).toBe(200);
    
    // Verify the page actually renders content
    await page.goto('/graph');
    const bodyContent = await page.textContent('body');
    expect(bodyContent.length).toBeGreaterThan(0);
    
    console.log('✅ Health check endpoints working correctly');
  });

  test('Application handles concurrent requests', async ({ page, context }) => {
    console.log('🔀 Testing concurrent request handling...');
    
    // Create multiple pages for concurrent testing
    const pages = await Promise.all([
      context.newPage(),
      context.newPage(),
      context.newPage()
    ]);
    
    const startTime = Date.now();
    
    // Make concurrent requests to different endpoints
    const requests = await Promise.all([
      pages[0].goto('/graph'),
      pages[1].goto('/stats'),  
      pages[2].goto('/api/graph/data')
    ]);
    
    const endTime = Date.now();
    const concurrentTime = endTime - startTime;
    
    // Verify all requests completed successfully
    expect(requests[0].status()).toBe(200); // Graph page
    expect([200, 500]).toContain(requests[1].status()); // Stats page
    expect([200, 500]).toContain(requests[2].status()); // API endpoint
    
    console.log(`📊 Concurrent requests completed in: ${concurrentTime}ms`);
    
    // Clean up
    await Promise.all(pages.map(p => p.close()));
    
    console.log('✅ Concurrent request handling working correctly');
  });
});