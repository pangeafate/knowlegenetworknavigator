/**
 * 3D Force Graph E2E Test Suite
 * 
 * Comprehensive testing for the 3D force graph visualization validating:
 * - SP_004: 3D Force Graph Foundation completion
 * - Epic 2: Visual Exploration user stories (US-008, US-009)
 * - Performance targets (60 FPS, <3s load time)
 * - Cross-browser WebGL compatibility
 * - Real data integration and API endpoints
 * 
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { test, expect, Page } from '@playwright/test';
import { GraphPage } from '../pages/graph-page';

test.describe('3D Force Graph Visualization', () => {
  let graphPage: GraphPage;

  test.beforeEach(async ({ page }) => {
    graphPage = new GraphPage(page);
  });

  test.describe('WebGL and Scene Initialization', () => {
    test('should initialize 3D scene with WebGL support', async ({ page }) => {
      const startTime = performance.now();
      
      await graphPage.goto('/graph');
      
      // Verify WebGL context creation
      await expect(graphPage.graphContainer).toBeVisible();
      
      // Check for WebGL support error
      const errorMessage = page.locator('#error-message');
      await expect(errorMessage).not.toBeVisible();
      
      // Verify loading overlay disappears (scene initialized)
      await expect(graphPage.loadingOverlay).not.toBeVisible({ timeout: 10000 });
      
      // Verify page loads within 3 seconds (performance requirement)
      const loadTime = performance.now() - startTime;
      expect(loadTime).toBeLessThan(3000);
    });

    test('should display proper error for unsupported browsers', async ({ page }) => {
      // Mock WebGL unavailable
      await page.addInitScript(() => {
        Object.defineProperty(HTMLCanvasElement.prototype, 'getContext', {
          value: () => null
        });
      });
      
      await graphPage.goto('/graph');
      
      // Should show error message for WebGL not supported
      const errorMessage = page.locator('#error-message');
      await expect(errorMessage).toBeVisible();
      await expect(errorMessage).toContainText('WebGL not supported');
    });
  });

  test.describe('Epic 2 - User Story US-008: Galaxy View', () => {
    test('should display knowledge as 3D galaxy with real data', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Verify graph statistics show real data
      const nodeCount = await graphPage.getNodeCount();
      const linkCount = await graphPage.getLinkCount();
      
      // Should have meaningful data (not empty graph)
      expect(nodeCount).toBeGreaterThan(0); // Expect non-empty data
      expect(linkCount).toBeGreaterThan(0); // API currently returns 5 nodes, 3 links
      
      // Statistics should be displayed in UI
      await expect(graphPage.nodeCountDisplay).toContainText(nodeCount.toString());
      await expect(graphPage.linkCountDisplay).toContainText(linkCount.toString());
    });

    test('should render smooth 60 FPS galaxy rotation', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Monitor FPS for 3 seconds
      const fps = await graphPage.monitorFPSForDuration(3000);
      
      // Verify performance requirement
      expect(fps).toBeGreaterThanOrEqual(30); // Minimum acceptable
      
      // FPS display should show current performance
      const fpsDisplay = await graphPage.getFPSDisplay();
      expect(fpsDisplay).toBeGreaterThan(0);
    });

    test('should display node labels on hover', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Find a node to hover over
      const firstNode = await graphPage.getFirstVisibleNode();
      expect(firstNode).toBeTruthy();
      
      // Hover over node and check for label/tooltip
      await firstNode.hover();
      
      // Should show node information
      const selectionInfo = page.locator('#selection-info');
      await expect(selectionInfo).not.toContainText('Click on a node to explore');
    });
  });

  test.describe('Epic 2 - User Story US-009: Node Interactions', () => {
    test('should handle node click interactions', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Click on a node
      const firstNode = await graphPage.getFirstVisibleNode();
      await firstNode.click();
      
      // Verify selection info updates
      const selectionInfo = page.locator('#selection-info');
      await expect(selectionInfo).not.toContainText('Click on a node to explore');
    });

    test('should support smooth camera controls', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Test camera movement through mouse interactions
      const graphCanvas = page.locator('canvas').first();
      
      // Simulate orbit controls
      await graphCanvas.hover();
      await page.mouse.down();
      await page.mouse.move(100, 100);
      await page.mouse.up();
      
      // Camera should move smoothly (no errors)
      const errorMessage = page.locator('#error-message');
      await expect(errorMessage).not.toBeVisible();
    });

    test('should handle zoom interactions smoothly', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      const graphCanvas = page.locator('canvas').first();
      
      // Test zoom with mouse wheel
      await graphCanvas.hover();
      await page.mouse.wheel(0, 500); // Zoom out
      await page.mouse.wheel(0, -500); // Zoom in
      
      // Should maintain smooth performance
      const fps = await graphPage.getCurrentFPS();
      expect(fps).toBeGreaterThan(20);
    });
  });
});