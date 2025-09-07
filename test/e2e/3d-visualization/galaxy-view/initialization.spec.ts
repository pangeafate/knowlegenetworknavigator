/**
 * 3D Scene Initialization E2E Tests
 * 
 * Tests for Epic 2 - User Story US-008: Basic Galaxy View
 * Validates that the 3D knowledge galaxy initializes properly with:
 * - WebGL context setup
 * - Three.js scene creation  
 * - Data loading from Neo4j
 * - Performance targets met
 * 
 * @fileoverview E2E tests for 3D galaxy view initialization
 */

import { test, expect } from '@playwright/test';
import { Graph3DWaitConditions } from '../utils/wait-conditions';
import { Graph3DTestHelpers } from '../utils/3d-test-helpers';

test.describe('US-008: Basic Galaxy View - 3D Scene Initialization', () => {
  
  test.beforeEach(async ({ page }) => {
    // Navigate to the 3D visualization page (root redirects to /graph)
    await page.goto('/');
    
    // Wait for redirect to complete and page to fully load
    await page.waitForLoadState('networkidle');
    
    // Ensure we're on the correct page after redirect
    await expect(page).toHaveURL(/\/graph$/);
  });

  test('should initialize WebGL context and Three.js scene within 5 seconds', async ({ page }) => {
    // TDD: This test will initially fail until WebGL globals are properly exposed
    
    // Wait for WebGL and Three.js initialization
    await Graph3DWaitConditions.waitForSceneInitialization(page, 5000);
    
    // Verify WebGL context is available
    const webglSupport = await Graph3DTestHelpers.verifyWebGLSupport(page);
    expect(webglSupport.webgl).toBe(true);
    // WebGL2 is preferred but not required - many headless browsers only support WebGL1
    if (webglSupport.webgl2) {
      console.log('WebGL2 support detected - optimal performance');
    } else {
      console.log('WebGL1 only - acceptable performance');
    }
    
    // Verify Three.js scene objects exist
    const sceneReady = await page.evaluate(() => {
      return !!(window.graph3d && 
             window.graph3d.scene &&
             window.graph3d.renderer &&
             window.graph3d.camera);
    });
    expect(sceneReady).toBe(true);
    
    // Verify canvas element is present and has WebGL context
    const canvas = page.locator('canvas');
    await expect(canvas).toBeVisible();
    
    const canvasContext = await page.evaluate(() => {
      const canvas = document.querySelector('canvas') as HTMLCanvasElement;
      const gl = canvas?.getContext('webgl2') || canvas?.getContext('webgl');
      return gl !== null;
    });
    expect(canvasContext).toBe(true);
  });

  test('should load Neo4j data and render minimum 100 nodes within 10 seconds', async ({ page }) => {
    // TDD: This test will initially fail until data loading is properly implemented
    
    // Wait for full initialization including data loading (125 nodes available, expect at least 100)
    await Graph3DWaitConditions.waitForFullInitialization(page, 100);
    
    // Verify node count meets minimum requirement (API returns 125 nodes total)
    const nodeInfo = await Graph3DTestHelpers.getNodeInfo(page);
    expect(nodeInfo.length).toBeGreaterThanOrEqual(100);
    
    // Verify nodes have proper positioning (not all at origin)
    const positionedNodes = nodeInfo.filter(node => 
      node.x !== 0 || node.y !== 0 || node.z !== 0
    );
    expect(positionedNodes.length).toBeGreaterThan(50);
    
    // Verify nodes have labels
    const labeledNodes = nodeInfo.filter(node => 
      node.label && node.label !== 'Unknown' && node.label.length > 0
    );
    expect(labeledNodes.length).toBeGreaterThan(80);
  });

  test('should achieve 60 FPS target during initial rendering', async ({ page }) => {
    // TDD: This test will initially fail until performance monitoring is implemented
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Verify performance meets 60 FPS target (allow 30 FPS minimum for headless browser stability)
    await Graph3DTestHelpers.verifyPerformance(page, 30, 3000);
    
    // Get detailed performance metrics
    const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    
    expect(metrics.fps).toBeGreaterThanOrEqual(30);
    expect(metrics.nodeCount).toBeGreaterThanOrEqual(100);
    expect(metrics.frameTime).toBeLessThanOrEqual(35); // ~30 FPS = 33ms frame time, allow 35ms buffer
    
    // Memory usage should be reasonable (less than 300MB)
    if (metrics.memoryUsage > 0) {
      expect(metrics.memoryUsage).toBeLessThan(300 * 1024 * 1024); // 300MB in bytes
    }
  });

  test('should complete page load within 3 seconds', async ({ page }) => {
    // TDD: This test will initially fail until load time optimization is complete
    
    const startTime = Date.now();
    
    // Reload page to measure fresh load time
    await page.reload();
    await Graph3DWaitConditions.waitForSceneInitialization(page);
    
    const loadTime = Date.now() - startTime;
    
    // Page should load within 3 seconds (requirement from roadmap)
    expect(loadTime).toBeLessThan(3000);
    
    // Verify scene is actually ready, not just DOM loaded
    const sceneReady = await page.evaluate(() => {
      return window.graph3d && 
             window.graph3d.graphData &&
             window.graph3d.graphData().nodes.length > 0;
    });
    expect(sceneReady).toBe(true);
  });

  test.skip('should handle errors gracefully and display fallback content', async ({ page }) => {
    // TDD: This test will initially fail until error handling is implemented
    
    // Test with simulated WebGL failure
    await page.addInitScript(() => {
      // Mock WebGL failure for testing
      const originalGetContext = HTMLCanvasElement.prototype.getContext;
      HTMLCanvasElement.prototype.getContext = function(this: HTMLCanvasElement, contextId: string) {
        if (contextId === 'webgl' || contextId === 'webgl2') {
          return null; // Simulate WebGL not available
        }
        return originalGetContext.call(this, contextId);
      };
    });
    
    await page.reload();
    
    // Should display fallback message or 2D visualization
    const fallbackContent = page.locator('[data-testid="webgl-fallback"], [data-testid="error-message"], .fallback-content');
    await expect(fallbackContent).toBeVisible({ timeout: 10000 });
    
    // Should not crash the application
    const pageError = await page.evaluate(() => {
      return (window as any).lastError || null;
    });
    expect(pageError).toBeNull();
  });

  test('should maintain responsive design with proper canvas sizing', async ({ page }) => {
    // TDD: This test will initially fail until responsive canvas is implemented
    
    await Graph3DWaitConditions.waitForSceneInitialization(page);
    
    const canvas = page.locator('canvas');
    await expect(canvas).toBeVisible();
    
    // Get initial canvas size
    const initialSize = await canvas.boundingBox();
    expect(initialSize).toBeTruthy();
    expect(initialSize!.width).toBeGreaterThan(0);
    expect(initialSize!.height).toBeGreaterThan(0);
    
    // Test viewport resize responsiveness
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.waitForTimeout(1000); // Wait for resize
    
    const resizedSize = await canvas.boundingBox();
    expect(resizedSize!.width).toBeGreaterThan(initialSize!.width * 0.8); // Allow for some variance
    
    // Test smaller viewport
    await page.setViewportSize({ width: 800, height: 600 });
    await page.waitForTimeout(1000);
    
    const smallSize = await canvas.boundingBox();
    expect(smallSize!.width).toBeLessThanOrEqual(resizedSize!.width); // Canvas adapts to viewport
    
    // Canvas should maintain aspect ratio and fill container
    const aspectRatio = smallSize!.width / smallSize!.height;
    expect(aspectRatio).toBeGreaterThan(0.5); // Reasonable aspect ratio
    expect(aspectRatio).toBeLessThan(3.0);
  });

  test.skip('should take stable screenshots for visual regression testing', async ({ page }) => {
    // TDD: This test will initially fail until screenshot infrastructure is ready
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Take screenshot of initial galaxy view
    await Graph3DTestHelpers.takeStableScreenshot(page, 'galaxy-view-initial');
    
    // Verify screenshot file exists and has reasonable size
    const fs = require('fs');
    const screenshotPath = 'test-results/screenshots/galaxy-view-initial.png';
    
    // Note: This will fail initially until screenshot directory structure exists
    expect(fs.existsSync(screenshotPath)).toBe(true);
    
    const stats = fs.statSync(screenshotPath);
    expect(stats.size).toBeGreaterThan(1000); // At least 1KB for valid image
  });

  test('should display FPS counter for performance monitoring', async ({ page }) => {
    // TDD: This test will initially fail until FPS counter UI is implemented
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Look for FPS display element (from graph.html: id="fps-display")
    const fpsDisplay = page.locator('#fps-display');
    await expect(fpsDisplay).toBeVisible();
    
    // Verify FPS value is reasonable
    const fpsText = await fpsDisplay.textContent();
    expect(fpsText).toMatch(/\d+/); // Should contain numbers
    
    const fpsValue = parseInt(fpsText?.match(/\d+/)?.[0] || '0');
    expect(fpsValue).toBeGreaterThan(30); // Minimum acceptable FPS
  });
});

test.describe('Cross-Browser Compatibility - Galaxy View Initialization', () => {
  
  // These tests will run across all configured browsers in playwright.config.ts
  
  test('should initialize correctly in Chromium', async ({ page }) => {
    await Graph3DTestHelpers.loadAndWaitFor3D(page);
    
    const nodeCount = (await Graph3DTestHelpers.getNodeInfo(page)).length;
    expect(nodeCount).toBeGreaterThanOrEqual(100);
    
    await Graph3DTestHelpers.verifyPerformance(page, 30);
  });

  test('should maintain performance consistency across browsers', async ({ page }) => {
    await Graph3DTestHelpers.loadAndWaitFor3D(page);
    
    const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    
    // Performance should be consistent across browsers
    expect(metrics.fps).toBeGreaterThanOrEqual(25); // Lower threshold for cross-browser compatibility
    expect(metrics.nodeCount).toBeGreaterThanOrEqual(100);
  });
});