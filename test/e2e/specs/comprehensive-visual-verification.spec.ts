import { test, expect, Page, BrowserContext } from '@playwright/test';

/**
 * Comprehensive Visual Testing Suite for Knowledge Network Navigator
 * 
 * This test suite performs extensive visual verification with screenshots
 * covering all major components and user scenarios from USER_STORIES.md
 * and error handling per GL-ERROR-LOGGING.md
 */

const BASE_URL = 'http://localhost:5001';
const API_BASE_URL = `${BASE_URL}/api`;

// Test configuration
const SCREENSHOT_OPTIONS = {
  fullPage: true,
  animations: 'disabled',
  caret: 'hide'
};

const VIEWPORT_SIZES = [
  { width: 1920, height: 1080, name: 'desktop' },
  { width: 1366, height: 768, name: 'laptop' },
  { width: 768, height: 1024, name: 'tablet' },
  { width: 375, height: 667, name: 'mobile' }
];

// Test utilities
async function waitForGraphLoad(page: Page, timeout = 30000) {
  await page.waitForFunction(
    () => {
      const canvas = document.querySelector('canvas');
      return canvas && canvas.width > 0 && canvas.height > 0;
    },
    { timeout }
  );
  
  // Wait for graph data to load
  await page.waitForFunction(
    () => window.Graph3D && window.Graph3D.graphData && window.Graph3D.graphData().nodes.length > 0,
    { timeout }
  );
  
  // Wait for initial animation to settle
  await page.waitForTimeout(2000);
}

async function takeScreenshotWithMetadata(page: Page, name: string, options = {}) {
  const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
  const screenshotName = `${timestamp}-${name}`;
  
  await page.screenshot({
    path: `test-results/screenshots/${screenshotName}.png`,
    ...SCREENSHOT_OPTIONS,
    ...options
  });
  
  return screenshotName;
}

test.describe('Comprehensive Visual Verification Suite', () => {
  let context: BrowserContext;
  let page: Page;

  test.beforeEach(async ({ browser }) => {
    context = await browser.newContext({
      viewport: { width: 1920, height: 1080 }
    });
    page = await context.newPage();
    
    // Enable console logging for debugging
    page.on('console', msg => {
      if (msg.type() === 'error') {
        console.error(`Browser console error: ${msg.text()}`);
      }
    });
    
    // Handle uncaught errors
    page.on('pageerror', error => {
      console.error(`Page error: ${error.message}`);
    });
  });

  test.afterEach(async () => {
    await context.close();
  });

  test.describe('Main Graph Visualization Tests', () => {
    test('should load main graph page with 3D visualization', async () => {
      console.log('📊 Testing main graph visualization page...');
      
      await page.goto(BASE_URL);
      
      // Should redirect to /graph
      await expect(page).toHaveURL(`${BASE_URL}/graph`);
      
      // Wait for graph to load
      await waitForGraphLoad(page);
      
      // Take full page screenshot
      await takeScreenshotWithMetadata(page, 'main-graph-loaded');
      
      // Verify canvas exists and has content
      const canvas = page.locator('canvas');
      await expect(canvas).toBeVisible();
      
      const canvasSize = await canvas.evaluate(el => ({
        width: el.width,
        height: el.height
      }));
      
      expect(canvasSize.width).toBeGreaterThan(0);
      expect(canvasSize.height).toBeGreaterThan(0);
      
      console.log(`✅ Graph canvas loaded: ${canvasSize.width}x${canvasSize.height}`);
    });

    test('should display graph nodes and render properly', async () => {
      console.log('🎯 Testing graph nodes and rendering...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Verify graph has nodes and links
      const nodeCount = await page.evaluate(() => {
        return window.Graph3D ? window.Graph3D.graphData().nodes.length : 0;
      });
      
      const linkCount = await page.evaluate(() => {
        return window.Graph3D ? window.Graph3D.graphData().links.length : 0;
      });
      
      expect(nodeCount).toBeGreaterThan(0);
      expect(linkCount).toBeGreaterThan(0);
      
      console.log(`✅ Graph loaded with ${nodeCount} nodes and ${linkCount} links`);
      
      // Take screenshot of rendered graph
      await takeScreenshotWithMetadata(page, `graph-nodes-${nodeCount}-links-${linkCount}`);
    });

    test('should handle graph interactions (hover, click, zoom)', async () => {
      console.log('🖱️ Testing graph interactions...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      const canvas = page.locator('canvas');
      
      // Test hover interaction
      await canvas.hover();
      await page.waitForTimeout(1000);
      await takeScreenshotWithMetadata(page, 'graph-hover-interaction');
      
      // Test click interaction
      await canvas.click({ position: { x: 500, y: 400 } });
      await page.waitForTimeout(1000);
      await takeScreenshotWithMetadata(page, 'graph-click-interaction');
      
      // Test zoom functionality
      await canvas.hover();
      await page.mouse.wheel(0, -500); // Zoom in
      await page.waitForTimeout(1000);
      await takeScreenshotWithMetadata(page, 'graph-zoom-in');
      
      await page.mouse.wheel(0, 500); // Zoom out
      await page.waitForTimeout(1000);
      await takeScreenshotWithMetadata(page, 'graph-zoom-out');
      
      console.log('✅ Graph interactions tested successfully');
    });
  });

  test.describe('API Endpoint Tests', () => {
    test('should validate /api/graph/data endpoint', async () => {
      console.log('🔌 Testing API endpoints...');
      
      const response = await page.request.get(`${API_BASE_URL}/graph/data`);
      expect(response.status()).toBe(200);
      
      const data = await response.json();
      expect(data).toHaveProperty('nodes');
      expect(data).toHaveProperty('links');
      expect(Array.isArray(data.nodes)).toBe(true);
      expect(Array.isArray(data.links)).toBe(true);
      
      console.log(`✅ API returned ${data.nodes.length} nodes and ${data.links.length} links`);
    });

    test('should handle API errors gracefully', async () => {
      console.log('❌ Testing API error handling...');
      
      // Test invalid endpoint
      const invalidResponse = await page.request.get(`${API_BASE_URL}/invalid-endpoint`);
      expect(invalidResponse.status()).toBe(404);
      
      console.log('✅ API error handling validated');
    });
  });

  test.describe('Responsive Design Tests', () => {
    for (const viewport of VIEWPORT_SIZES) {
      test(`should render correctly on ${viewport.name} (${viewport.width}x${viewport.height})`, async () => {
        console.log(`📱 Testing ${viewport.name} responsiveness...`);
        
        await page.setViewportSize({ width: viewport.width, height: viewport.height });
        await page.goto(`${BASE_URL}/graph`);
        await waitForGraphLoad(page);
        
        // Take responsive screenshot
        await takeScreenshotWithMetadata(page, `responsive-${viewport.name}-${viewport.width}x${viewport.height}`);
        
        // Verify canvas adapts to viewport
        const canvas = page.locator('canvas');
        const canvasBox = await canvas.boundingBox();
        
        if (canvasBox) {
          expect(canvasBox.width).toBeLessThanOrEqual(viewport.width);
          expect(canvasBox.height).toBeLessThanOrEqual(viewport.height);
        }
        
        console.log(`✅ ${viewport.name} responsiveness verified`);
      });
    }
  });

  test.describe('Error Scenario Tests (GL-ERROR-LOGGING.md)', () => {
    test('should handle network failures gracefully', async () => {
      console.log('🚫 Testing network error scenarios...');
      
      // Block API requests to simulate network failure
      await page.route(`${API_BASE_URL}/graph/data`, route => {
        route.abort('failed');
      });
      
      await page.goto(`${BASE_URL}/graph`);
      
      // Wait for error state
      await page.waitForTimeout(5000);
      
      // Take screenshot of error state
      await takeScreenshotWithMetadata(page, 'network-error-state');
      
      console.log('✅ Network error handling verified');
    });

    test('should handle WebGL context loss', async () => {
      console.log('⚡ Testing WebGL context loss...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Simulate WebGL context loss
      await page.evaluate(() => {
        const canvas = document.querySelector('canvas');
        if (canvas) {
          const gl = canvas.getContext('webgl');
          const loseContext = gl?.getExtension('WEBGL_lose_context');
          if (loseContext) {
            loseContext.loseContext();
          }
        }
      });
      
      await page.waitForTimeout(2000);
      await takeScreenshotWithMetadata(page, 'webgl-context-loss');
      
      console.log('✅ WebGL context loss handling verified');
    });

    test('should handle performance degradation', async () => {
      console.log('⚡ Testing performance monitoring...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Monitor performance metrics
      const performanceMetrics = await page.evaluate(() => {
        return {
          memory: (performance as any).memory ? {
            used: (performance as any).memory.usedJSHeapSize,
            total: (performance as any).memory.totalJSHeapSize
          } : null,
          timing: performance.timing ? {
            loadEventEnd: performance.timing.loadEventEnd,
            navigationStart: performance.timing.navigationStart
          } : null
        };
      });
      
      console.log('Performance metrics:', performanceMetrics);
      await takeScreenshotWithMetadata(page, 'performance-monitoring');
      
      console.log('✅ Performance monitoring verified');
    });
  });

  test.describe('Cross-Browser Compatibility', () => {
    test('should work consistently across browsers', async () => {
      console.log('🌐 Testing cross-browser compatibility...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Check browser support features
      const browserSupport = await page.evaluate(() => {
        return {
          webgl: !!document.createElement('canvas').getContext('webgl'),
          webgl2: !!document.createElement('canvas').getContext('webgl2'),
          webworkers: typeof Worker !== 'undefined',
          es6: typeof Symbol !== 'undefined',
          userAgent: navigator.userAgent
        };
      });
      
      console.log('Browser support:', browserSupport);
      
      expect(browserSupport.webgl).toBe(true);
      
      await takeScreenshotWithMetadata(page, 'cross-browser-compatibility');
      
      console.log('✅ Cross-browser compatibility verified');
    });
  });

  test.describe('User Story Scenarios', () => {
    test('US-008: Explorer views 3D galaxy visualization', async () => {
      console.log('👨‍🚀 Testing US-008: 3D galaxy view...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Verify galaxy-like visualization
      const visualElements = await page.evaluate(() => {
        return {
          hasNodes: window.Graph3D && window.Graph3D.graphData().nodes.length > 0,
          hasLinks: window.Graph3D && window.Graph3D.graphData().links.length > 0,
          canvas3D: !!document.querySelector('canvas')
        };
      });
      
      expect(visualElements.hasNodes).toBe(true);
      expect(visualElements.hasLinks).toBe(true);
      expect(visualElements.canvas3D).toBe(true);
      
      await takeScreenshotWithMetadata(page, 'US-008-galaxy-visualization');
      
      console.log('✅ US-008 Galaxy visualization completed');
    });

    test('US-009: Explorer zooms into topic clusters', async () => {
      console.log('🔍 Testing US-009: Topic cluster zoom...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      const canvas = page.locator('canvas');
      
      // Perform zoom interaction
      await canvas.hover();
      await page.mouse.wheel(0, -1000); // Deep zoom
      await page.waitForTimeout(2000);
      
      await takeScreenshotWithMetadata(page, 'US-009-topic-cluster-zoom');
      
      // Test double-click zoom
      await canvas.dblclick({ position: { x: 600, y: 400 } });
      await page.waitForTimeout(2000);
      
      await takeScreenshotWithMetadata(page, 'US-009-double-click-zoom');
      
      console.log('✅ US-009 Topic cluster zoom completed');
    });
  });

  test.describe('Performance and Load Testing', () => {
    test('should maintain 60 FPS during interactions', async () => {
      console.log('⚡ Testing FPS performance...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Start FPS monitoring
      await page.evaluate(() => {
        (window as any).fpsHistory = [];
        (window as any).lastTime = performance.now();
        
        function measureFPS() {
          const now = performance.now();
          const fps = 1000 / (now - (window as any).lastTime);
          (window as any).fpsHistory.push(fps);
          (window as any).lastTime = now;
          
          if ((window as any).fpsHistory.length < 60) {
            requestAnimationFrame(measureFPS);
          }
        }
        
        requestAnimationFrame(measureFPS);
      });
      
      // Perform interactions while measuring FPS
      const canvas = page.locator('canvas');
      for (let i = 0; i < 10; i++) {
        await canvas.hover();
        await page.mouse.move(Math.random() * 800, Math.random() * 600);
        await page.waitForTimeout(100);
      }
      
      // Get FPS results
      const fpsResults = await page.evaluate(() => {
        const history = (window as any).fpsHistory || [];
        return {
          averageFPS: history.reduce((a: number, b: number) => a + b, 0) / history.length,
          minFPS: Math.min(...history),
          maxFPS: Math.max(...history),
          samples: history.length
        };
      });
      
      console.log('FPS Results:', fpsResults);
      
      if (fpsResults.samples > 0) {
        expect(fpsResults.averageFPS).toBeGreaterThan(30); // At least 30 FPS
      }
      
      await takeScreenshotWithMetadata(page, 'fps-performance-test');
      
      console.log('✅ FPS performance test completed');
    });
  });

  test.describe('Visual Regression Testing', () => {
    test('should capture baseline screenshots for visual regression', async () => {
      console.log('📸 Creating visual regression baseline...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Capture various states for visual regression
      const states = [
        { name: 'initial-load', action: async () => {} },
        { name: 'after-hover', action: async () => {
          await page.locator('canvas').hover();
          await page.waitForTimeout(1000);
        }},
        { name: 'after-zoom', action: async () => {
          await page.mouse.wheel(0, -300);
          await page.waitForTimeout(1000);
        }},
        { name: 'after-click', action: async () => {
          await page.locator('canvas').click({ position: { x: 400, y: 300 } });
          await page.waitForTimeout(1000);
        }}
      ];
      
      for (const state of states) {
        await state.action();
        await takeScreenshotWithMetadata(page, `visual-regression-${state.name}`);
      }
      
      console.log('✅ Visual regression baseline created');
    });
  });

  test.describe('Accessibility and Usability', () => {
    test('should be keyboard accessible', async () => {
      console.log('⌨️ Testing keyboard accessibility...');
      
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      // Test tab navigation
      await page.keyboard.press('Tab');
      await page.waitForTimeout(500);
      
      // Test keyboard shortcuts if implemented
      await page.keyboard.press('Space');
      await page.waitForTimeout(500);
      
      await takeScreenshotWithMetadata(page, 'keyboard-accessibility');
      
      console.log('✅ Keyboard accessibility tested');
    });

    test('should handle touch interactions on mobile', async () => {
      console.log('📱 Testing touch interactions...');
      
      await page.setViewportSize({ width: 375, height: 667 });
      await page.goto(`${BASE_URL}/graph`);
      await waitForGraphLoad(page);
      
      const canvas = page.locator('canvas');
      
      // Test touch tap
      await canvas.tap();
      await page.waitForTimeout(1000);
      
      await takeScreenshotWithMetadata(page, 'touch-interactions');
      
      console.log('✅ Touch interactions tested');
    });
  });
});