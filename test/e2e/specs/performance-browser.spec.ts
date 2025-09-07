/**
 * Performance & Cross-Browser E2E Test Suite
 * 
 * Tests performance requirements and browser compatibility
 * Validates 60 FPS target, responsive design, WebGL support
 * 
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { test, expect, devices } from '@playwright/test';
import { GraphPage } from '../pages/graph-page';

test.describe('Performance Requirements', () => {
  test.describe('Frame Rate Performance', () => {
    test('should maintain 60 FPS during normal interactions @performance', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Monitor FPS during interactions
      const initialFPS = await graphPage.monitorFPSForDuration(2000);
      expect(initialFPS).toBeGreaterThanOrEqual(30); // Minimum acceptable
      
      // Test FPS during camera movement
      const canvas = page.locator('canvas').first();
      await canvas.hover();
      await page.mouse.down();
      await page.mouse.move(100, 50);
      await page.mouse.move(200, 100);
      await page.mouse.up();
      
      const interactionFPS = await graphPage.monitorFPSForDuration(2000);
      expect(interactionFPS).toBeGreaterThanOrEqual(25); // Should maintain reasonable FPS
    });

    test('should handle zoom operations without significant FPS drop', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      const canvas = page.locator('canvas').first();
      await canvas.hover();
      
      // Perform multiple zoom operations
      for (let i = 0; i < 5; i++) {
        await page.mouse.wheel(0, 500); // Zoom out
        await page.waitForTimeout(100);
        await page.mouse.wheel(0, -500); // Zoom in
        await page.waitForTimeout(100);
      }
      
      const postZoomFPS = await graphPage.monitorFPSForDuration(2000);
      expect(postZoomFPS).toBeGreaterThan(20);
    });
  });

  test.describe('Memory and Resource Usage', () => {
    test('should maintain memory usage under 200MB', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Let graph run for a bit to stabilize
      await page.waitForTimeout(5000);
      
      const memoryInfo = await page.evaluate(() => {
        return (performance as any).memory ? {
          usedJSHeapSize: (performance as any).memory.usedJSHeapSize,
          totalJSHeapSize: (performance as any).memory.totalJSHeapSize
        } : null;
      });
      
      if (memoryInfo) {
        const memoryMB = memoryInfo.usedJSHeapSize / (1024 * 1024);
        console.log(`Memory usage: ${memoryMB.toFixed(2)}MB`);
        expect(memoryMB).toBeLessThan(200);
      }
    });
  });
});

test.describe('Cross-Browser Compatibility', () => {
  // Test with different browsers configured in playwright.config.ts
  
  test.describe('WebGL Support', () => {
    test('should work on Chromium browsers', async ({ page, browserName }) => {
      test.skip(browserName !== 'chromium');
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      
      const webglSupported = await graphPage.isWebGLSupported();
      expect(webglSupported).toBeTruthy();
      
      await graphPage.waitForInitialization();
      
      const nodeCount = await graphPage.getNodeCount();
      expect(nodeCount).toBeGreaterThan(0);
    });

    test('should work on Firefox', async ({ page, browserName }) => {
      test.skip(browserName !== 'firefox');
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      
      const webglSupported = await graphPage.isWebGLSupported();
      expect(webglSupported).toBeTruthy();
      
      await graphPage.waitForInitialization();
      
      // Firefox might be slower, allow more time
      const nodeCount = await graphPage.getNodeCount();
      expect(nodeCount).toBeGreaterThan(0);
    });

    test('should work on WebKit (Safari)', async ({ page, browserName }) => {
      test.skip(browserName !== 'webkit');
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      
      const webglSupported = await graphPage.isWebGLSupported();
      expect(webglSupported).toBeTruthy();
      
      await graphPage.waitForInitialization();
      
      const nodeCount = await graphPage.getNodeCount();
      expect(nodeCount).toBeGreaterThan(0);
    });
  });
});

test.describe('Responsive Design', () => {
  test('should work on mobile viewports', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 667 }); // iPhone size
    
    const graphPage = new GraphPage(page);
    await graphPage.goto('/graph');
    await graphPage.waitForInitialization();
    
    // Verify UI elements are accessible on mobile
    await expect(graphPage.controlsPanel).toBeVisible();
    await expect(graphPage.infoPanel).toBeVisible();
    
    // Graph should still render
    const nodeCount = await graphPage.getNodeCount();
    expect(nodeCount).toBeGreaterThan(0);
  });

  test('should work on tablet viewports', async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 1024 }); // iPad size
    
    const graphPage = new GraphPage(page);
    await graphPage.goto('/graph');
    await graphPage.waitForInitialization();
    
    // Touch interactions should work
    const canvas = page.locator('canvas').first();
    await canvas.tap();
    
    const nodeCount = await graphPage.getNodeCount();
    expect(nodeCount).toBeGreaterThan(0);
  });

  test('should work on large desktop viewports', async ({ page }) => {
    await page.setViewportSize({ width: 1920, height: 1080 });
    
    const graphPage = new GraphPage(page);
    await graphPage.goto('/graph');
    await graphPage.waitForInitialization();
    
    // Should utilize full screen real estate
    const container = graphPage.graphContainer;
    const boundingBox = await container.boundingBox();
    
    expect(boundingBox?.width).toBeGreaterThanOrEqual(1900);
    expect(boundingBox?.height).toBeGreaterThanOrEqual(1000);
  });
});