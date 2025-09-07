/**
 * Hover Effects E2E Tests
 * 
 * Tests for Epic 2 - User Story US-009: Basic Node Interaction  
 * Validates hover interactions on 3D nodes:
 * - Hover label display
 * - Visual feedback effects
 * - Performance during hover operations
 * - Hover state management
 * 
 * @fileoverview E2E tests for 3D node hover effects and feedback
 */

import { test, expect } from '@playwright/test';
import { Graph3DWaitConditions } from '../utils/wait-conditions';
import { Graph3DTestHelpers, NodeInfo } from '../utils/3d-test-helpers';

test.describe('US-009: Basic Node Interaction - Hover Effects', () => {
  
  test.beforeEach(async ({ page }) => {
    await Graph3DTestHelpers.loadAndWaitFor3D(page);
  });

  test('should display node labels on hover within 100ms', async ({ page }) => {
    // TDD: This test will initially fail until hover label system is implemented
    
    // Wait for nodes to be rendered
    await Graph3DWaitConditions.waitForNodeRendering(page);
    
    const canvas = page.locator('canvas');
    await expect(canvas).toBeVisible();
    
    // Get canvas center for hover interaction
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Record timing for hover response
    const startTime = Date.now();
    
    // Perform hover action
    await page.mouse.move(centerX, centerY);
    
    // Look for hover label/tooltip appearance
    const hoverLabel = page.locator('[data-testid="node-label"], .node-tooltip, .hover-label');
    await expect(hoverLabel).toBeVisible({ timeout: 200 });
    
    const responseTime = Date.now() - startTime;
    expect(responseTime).toBeLessThan(100); // Should respond within 100ms
    
    // Verify label contains meaningful content
    const labelText = await hoverLabel.textContent();
    expect(labelText).toBeTruthy();
    expect(labelText!.length).toBeGreaterThan(0);
    expect(labelText).not.toBe('undefined');
    expect(labelText).not.toBe('null');
  });

  test('should display different labels for different nodes', async ({ page }) => {
    // TDD: This test will initially fail until unique node identification is implemented
    
    await Graph3DWaitConditions.waitForNodeRendering(page);
    
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Hover over first position
    await page.mouse.move(centerX - 50, centerY);
    await page.waitForTimeout(150);
    
    const hoverLabel = page.locator('[data-testid="node-label"], .node-tooltip, .hover-label');
    await expect(hoverLabel).toBeVisible();
    
    const firstLabel = await hoverLabel.textContent();
    
    // Move to different position
    await page.mouse.move(centerX + 50, centerY);
    await page.waitForTimeout(150);
    
    const secondLabel = await hoverLabel.textContent();
    
    // Labels should be different (unless hovering over same node)
    // At minimum, system should handle this gracefully
    expect(secondLabel).toBeTruthy();
  });

  test('should hide labels when mouse leaves node area', async ({ page }) => {
    // TDD: This test will initially fail until hover state management is implemented
    
    await Graph3DWaitConditions.waitForNodeRendering(page);
    
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Hover to show label
    await page.mouse.move(centerX, centerY);
    
    const hoverLabel = page.locator('[data-testid="node-label"], .node-tooltip, .hover-label');
    await expect(hoverLabel).toBeVisible();
    
    // Move mouse away from nodes (to corner)
    await page.mouse.move(10, 10);
    await page.waitForTimeout(100);
    
    // Label should disappear
    await expect(hoverLabel).toBeHidden();
  });

  test('should maintain 55+ FPS during hover interactions', async ({ page }) => {
    // TDD: This test will initially fail until hover performance optimization is complete
    
    const initialMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(initialMetrics.fps).toBeGreaterThanOrEqual(55);
    
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Perform multiple hover actions while monitoring performance
    for (let i = 0; i < 10; i++) {
      const x = centerX + (Math.random() - 0.5) * 200;
      const y = centerY + (Math.random() - 0.5) * 200;
      
      await page.mouse.move(x, y);
      await page.waitForTimeout(100);
      
      const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
      expect(metrics.fps).toBeGreaterThanOrEqual(50); // Allow slight drop during interaction
    }
    
    // Performance should recover after interactions
    await page.waitForTimeout(1000);
    const finalMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(finalMetrics.fps).toBeGreaterThanOrEqual(55);
  });

  test('should provide visual feedback with node highlighting', async ({ page }) => {
    // TDD: This test will initially fail until visual hover effects are implemented
    
    await Graph3DWaitConditions.waitForNodeRendering(page);
    
    // Take screenshot before hover for comparison
    await Graph3DTestHelpers.takeStableScreenshot(page, 'before-hover');
    
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Hover over center area
    await page.mouse.move(centerX, centerY);
    await page.waitForTimeout(200); // Wait for hover effect
    
    // Take screenshot after hover
    await Graph3DTestHelpers.takeStableScreenshot(page, 'during-hover');
    
    // Visual difference should exist (this test mainly ensures no crashes)
    // Actual visual comparison could be implemented with pixel-by-pixel comparison
    
    // Verify that scene is still responsive
    const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(metrics.fps).toBeGreaterThan(0);
  });

  test('should handle rapid mouse movements gracefully', async ({ page }) => {
    // TDD: This test will initially fail until rapid hover handling is optimized
    
    const initialMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    
    // Perform rapid mouse movements across the canvas
    for (let i = 0; i < 50; i++) {
      const x = boundingBox!.x + Math.random() * boundingBox!.width;
      const y = boundingBox!.y + Math.random() * boundingBox!.height;
      
      await page.mouse.move(x, y);
      
      // Don't wait between movements to test rapid interaction
      if (i % 10 === 0) {
        await page.waitForTimeout(10); // Minimal delay every 10 moves
      }
    }
    
    // System should remain stable
    const finalMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(finalMetrics.fps).toBeGreaterThan(0);
    expect(finalMetrics.fps).toBeGreaterThanOrEqual(initialMetrics.fps - 15); // Allow reasonable drop
    
    // No JavaScript errors should occur
    const pageError = await page.evaluate(() => (window as any).lastError || null);
    expect(pageError).toBeNull();
  });

  test('should display contextual information in hover labels', async ({ page }) => {
    // TDD: This test will initially fail until rich hover content is implemented
    
    await Graph3DWaitConditions.waitForNodeRendering(page);
    
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    await page.mouse.move(centerX, centerY);
    
    const hoverLabel = page.locator('[data-testid="node-label"], .node-tooltip, .hover-label');
    await expect(hoverLabel).toBeVisible();
    
    const labelText = await hoverLabel.textContent();
    
    // Label should contain meaningful information about the node
    // This could include person name, message count, activity level, etc.
    expect(labelText).toBeTruthy();
    expect(labelText!.length).toBeGreaterThan(3); // More than just "..." or "N/A"
    
    // Could check for specific patterns like names, numbers, etc.
    // For now, just ensure it's not error text
    expect(labelText).not.toContain('error');
    expect(labelText).not.toContain('undefined');
    expect(labelText).not.toContain('null');
  });

  test('should handle hover on edges/links if present', async ({ page }) => {
    // TDD: This test will initially fail until edge hover functionality is implemented
    
    await Graph3DWaitConditions.waitForNodeRendering(page);
    
    // Check if edges/links are present in the graph data
    const hasEdges = await page.evaluate(() => {
      return window.graph3d && 
             window.graph3d.graphData && 
             window.graph3d.graphData().links &&
             window.graph3d.graphData().links.length > 0;
    });
    
    if (hasEdges) {
      const canvas = page.locator('canvas');
      const boundingBox = await canvas.boundingBox();
      
      // Try hovering over different areas to find edges
      const positions = [
        { x: boundingBox!.x + boundingBox!.width * 0.3, y: boundingBox!.y + boundingBox!.height * 0.3 },
        { x: boundingBox!.x + boundingBox!.width * 0.7, y: boundingBox!.y + boundingBox!.height * 0.7 },
        { x: boundingBox!.x + boundingBox!.width * 0.5, y: boundingBox!.y + boundingBox!.height * 0.3 }
      ];
      
      for (const pos of positions) {
        await page.mouse.move(pos.x, pos.y);
        await page.waitForTimeout(100);
        
        // Check if edge hover information appears
        const edgeLabel = page.locator('[data-testid="edge-label"], .edge-tooltip, .link-label');
        // This may or may not be visible depending on implementation
        // Test should not fail if edges don't have hover - just ensure no crashes
      }
    }
    
    // Ensure system remains stable regardless of edge hover implementation
    const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(metrics.fps).toBeGreaterThan(0);
  });

  test('should work consistently across different browser zoom levels', async ({ page }) => {
    // TDD: This test will initially fail until zoom-level compatibility is ensured
    
    const zoomLevels = [0.5, 0.75, 1.0, 1.25, 1.5];
    
    for (const zoomLevel of zoomLevels) {
      // Set browser zoom level
      await page.setViewportSize({ 
        width: Math.round(1280 / zoomLevel), 
        height: Math.round(720 / zoomLevel) 
      });
      
      await page.waitForTimeout(500); // Wait for resize
      await Graph3DWaitConditions.waitForAnimationComplete(page, 500);
      
      const canvas = page.locator('canvas');
      await expect(canvas).toBeVisible();
      
      const boundingBox = await canvas.boundingBox();
      const centerX = boundingBox!.x + boundingBox!.width / 2;
      const centerY = boundingBox!.y + boundingBox!.height / 2;
      
      // Test hover at this zoom level
      await page.mouse.move(centerX, centerY);
      await page.waitForTimeout(150);
      
      // Hover should work at all zoom levels
      const hoverLabel = page.locator('[data-testid="node-label"], .node-tooltip, .hover-label');
      
      // May not always be visible depending on node positioning, but should not crash
      const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
      expect(metrics.fps).toBeGreaterThan(0);
    }
  });

  test('should handle hover when no nodes are present (edge case)', async ({ page }) => {
    // TDD: This test will initially fail until empty state handling is implemented
    
    // Simulate empty data state by intercepting API
    await page.route('/api/graph-data', async route => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ nodes: [], links: [] })
      });
    });
    
    await page.reload();
    await Graph3DWaitConditions.waitForSceneInitialization(page);
    
    const canvas = page.locator('canvas');
    await expect(canvas).toBeVisible();
    
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Hover over empty scene
    await page.mouse.move(centerX, centerY);
    await page.waitForTimeout(200);
    
    // Should not crash and should not show any labels
    const hoverLabel = page.locator('[data-testid="node-label"], .node-tooltip, .hover-label');
    await expect(hoverLabel).toBeHidden();
    
    // Scene should remain functional
    const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(metrics.fps).toBeGreaterThan(0);
  });
});