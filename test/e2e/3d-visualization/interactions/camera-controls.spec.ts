/**
 * Camera Controls E2E Tests
 * 
 * Tests for Epic 2 - User Story US-009: Basic Node Interaction
 * Validates camera navigation controls:
 * - Orbit controls (mouse drag rotation)
 * - Zoom controls (mouse wheel)  
 * - Pan controls (right-click drag)
 * - Smooth animations
 * - Performance during interaction
 * 
 * @fileoverview E2E tests for 3D camera controls and navigation
 */

import { test, expect } from '@playwright/test';
import { Graph3DWaitConditions } from '../utils/wait-conditions';
import { Graph3DTestHelpers, CameraPosition } from '../utils/3d-test-helpers';

test.describe('US-009: Basic Node Interaction - Camera Controls', () => {
  
  test.beforeEach(async ({ page }) => {
    await Graph3DTestHelpers.loadAndWaitFor3D(page);
  });

  test('should rotate camera view with mouse drag (orbit controls)', async ({ page }) => {
    // TDD: This test will initially fail until camera controls are properly exposed
    
    // Get initial camera position
    const initialPosition = await Graph3DTestHelpers.getCameraPosition(page);
    
    // Perform rotation gesture
    await Graph3DTestHelpers.simulateCameraMovement(page, 'rotate', 100);
    
    // Verify camera position changed
    const newPosition = await Graph3DTestHelpers.getCameraPosition(page);
    
    expect(newPosition.x).not.toBeCloseTo(initialPosition.x, 1);
    expect(newPosition.y).not.toBeCloseTo(initialPosition.y, 1);
    
    // Verify camera is still looking at scene center (target unchanged)
    expect(newPosition.targetX).toBeCloseTo(initialPosition.targetX, 1);
    expect(newPosition.targetY).toBeCloseTo(initialPosition.targetY, 1);
    expect(newPosition.targetZ).toBeCloseTo(initialPosition.targetZ, 1);
    
    // Take screenshot to verify visual change
    await Graph3DTestHelpers.takeStableScreenshot(page, 'camera-rotated');
  });

  test('should zoom in and out with mouse wheel', async ({ page }) => {
    // TDD: This test will initially fail until zoom controls are implemented
    
    const initialPosition = await Graph3DTestHelpers.getCameraPosition(page);
    const initialDistance = Math.sqrt(
      initialPosition.x * initialPosition.x +
      initialPosition.y * initialPosition.y +
      initialPosition.z * initialPosition.z
    );
    
    // Zoom in
    await Graph3DTestHelpers.simulateCameraMovement(page, 'zoom', -5);
    
    const zoomedInPosition = await Graph3DTestHelpers.getCameraPosition(page);
    const zoomedInDistance = Math.sqrt(
      zoomedInPosition.x * zoomedInPosition.x +
      zoomedInPosition.y * zoomedInPosition.y +
      zoomedInPosition.z * zoomedInPosition.z
    );
    
    expect(zoomedInDistance).toBeLessThan(initialDistance);
    
    // Zoom out
    await Graph3DTestHelpers.simulateCameraMovement(page, 'zoom', 5);
    
    const zoomedOutPosition = await Graph3DTestHelpers.getCameraPosition(page);
    const zoomedOutDistance = Math.sqrt(
      zoomedOutPosition.x * zoomedOutPosition.x +
      zoomedOutPosition.y * zoomedOutPosition.y +
      zoomedOutPosition.z * zoomedOutPosition.z
    );
    
    expect(zoomedOutDistance).toBeGreaterThan(zoomedInDistance);
  });

  test('should pan camera with right-click drag', async ({ page }) => {
    // TDD: This test will initially fail until pan controls are implemented
    
    const initialPosition = await Graph3DTestHelpers.getCameraPosition(page);
    
    // Perform pan gesture
    await Graph3DTestHelpers.simulateCameraMovement(page, 'pan', 50);
    
    const newPosition = await Graph3DTestHelpers.getCameraPosition(page);
    
    // Target should change when panning (camera and target move together)
    expect(newPosition.targetX).not.toBeCloseTo(initialPosition.targetX, 1);
    expect(newPosition.targetY).not.toBeCloseTo(initialPosition.targetY, 1);
    
    // Camera position should also change
    expect(newPosition.x).not.toBeCloseTo(initialPosition.x, 1);
    expect(newPosition.y).not.toBeCloseTo(initialPosition.y, 1);
  });

  test('should maintain 55+ FPS during camera movements', async ({ page }) => {
    // TDD: This test will initially fail until performance monitoring during interaction is implemented
    
    // Start performance monitoring
    const startMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(startMetrics.fps).toBeGreaterThanOrEqual(55);
    
    // Perform multiple camera movements while monitoring FPS
    for (let i = 0; i < 5; i++) {
      await Graph3DTestHelpers.simulateCameraMovement(page, 'rotate', 45);
      await page.waitForTimeout(200);
      
      const metrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
      expect(metrics.fps).toBeGreaterThanOrEqual(50); // Allow slight drop during interaction
    }
    
    // FPS should recover after interactions complete
    await page.waitForTimeout(1000);
    const finalMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(finalMetrics.fps).toBeGreaterThanOrEqual(55);
  });

  test('should have smooth camera animations without jarring movements', async ({ page }) => {
    // TDD: This test will initially fail until animation smoothing is implemented
    
    const positions: CameraPosition[] = [];
    
    // Record camera positions during movement
    const recordPosition = async () => {
      const pos = await Graph3DTestHelpers.getCameraPosition(page);
      positions.push(pos);
    };
    
    // Start movement and record positions
    await recordPosition();
    
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Start drag
    await page.mouse.move(centerX, centerY);
    await page.mouse.down();
    
    // Record positions during drag
    for (let i = 0; i < 10; i++) {
      await page.mouse.move(centerX + i * 5, centerY);
      await recordPosition();
      await page.waitForTimeout(50);
    }
    
    await page.mouse.up();
    await recordPosition();
    
    // Verify smooth transition (no sudden jumps)
    for (let i = 1; i < positions.length; i++) {
      const prev = positions[i-1];
      const curr = positions[i];
      
      const deltaX = Math.abs(curr.x - prev.x);
      const deltaY = Math.abs(curr.y - prev.y);
      const deltaZ = Math.abs(curr.z - prev.z);
      
      // No position should jump more than reasonable amount
      expect(deltaX).toBeLessThan(50);
      expect(deltaY).toBeLessThan(50);
      expect(deltaZ).toBeLessThan(50);
    }
  });

  test('should respect camera bounds and prevent extreme zoom levels', async ({ page }) => {
    // TDD: This test will initially fail until camera bounds are implemented
    
    // Test extreme zoom in
    for (let i = 0; i < 20; i++) {
      await Graph3DTestHelpers.simulateCameraMovement(page, 'zoom', -10);
    }
    
    const extremeZoomIn = await Graph3DTestHelpers.getCameraPosition(page);
    const minDistance = Math.sqrt(
      extremeZoomIn.x * extremeZoomIn.x +
      extremeZoomIn.y * extremeZoomIn.y +
      extremeZoomIn.z * extremeZoomIn.z
    );
    
    // Should not zoom closer than minimum bound (e.g., 10 units)
    expect(minDistance).toBeGreaterThan(10);
    
    // Test extreme zoom out
    for (let i = 0; i < 20; i++) {
      await Graph3DTestHelpers.simulateCameraMovement(page, 'zoom', 10);
    }
    
    const extremeZoomOut = await Graph3DTestHelpers.getCameraPosition(page);
    const maxDistance = Math.sqrt(
      extremeZoomOut.x * extremeZoomOut.x +
      extremeZoomOut.y * extremeZoomOut.y +
      extremeZoomOut.z * extremeZoomOut.z
    );
    
    // Should not zoom farther than maximum bound (e.g., 2000 units)
    expect(maxDistance).toBeLessThan(2000);
  });

  test('should handle touch gestures on mobile viewports', async ({ page }) => {
    // TDD: This test will initially fail until touch controls are implemented
    
    // Simulate mobile viewport
    await page.setViewportSize({ width: 375, height: 667 });
    await Graph3DWaitConditions.waitForAnimationComplete(page, 500);
    
    const initialPosition = await Graph3DTestHelpers.getCameraPosition(page);
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    // Simulate touch drag (single finger rotation)
    await page.touchscreen.tap(centerX, centerY);
    await page.waitForTimeout(100);
    
    // Note: Touch interaction simulation is limited in Playwright
    // This test may need enhancement based on actual touch implementation
    
    const newPosition = await Graph3DTestHelpers.getCameraPosition(page);
    // Position might change due to touch interaction, but test mainly ensures no crashes
  });

  test('should maintain camera controls state across page interactions', async ({ page }) => {
    // TDD: This test will initially fail until state persistence is implemented
    
    // Move camera to specific position
    await Graph3DTestHelpers.simulateCameraMovement(page, 'rotate', 90);
    await Graph3DTestHelpers.simulateCameraMovement(page, 'zoom', -3);
    
    const modifiedPosition = await Graph3DTestHelpers.getCameraPosition(page);
    
    // Interact with other page elements (if any)
    await page.mouse.click(10, 10); // Click outside canvas
    await page.waitForTimeout(500);
    
    // Camera should maintain position
    const persistedPosition = await Graph3DTestHelpers.getCameraPosition(page);
    
    expect(persistedPosition.x).toBeCloseTo(modifiedPosition.x, 1);
    expect(persistedPosition.y).toBeCloseTo(modifiedPosition.y, 1);
    expect(persistedPosition.z).toBeCloseTo(modifiedPosition.z, 1);
  });

  test('should handle rapid camera movements without performance degradation', async ({ page }) => {
    // TDD: This test will initially fail until performance optimization for rapid movements is complete
    
    const initialMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    
    // Perform rapid camera movements
    for (let i = 0; i < 20; i++) {
      await Graph3DTestHelpers.simulateCameraMovement(page, 'rotate', Math.random() * 180 - 90);
      if (i % 5 === 0) {
        await Graph3DTestHelpers.simulateCameraMovement(page, 'zoom', Math.random() * 10 - 5);
      }
    }
    
    // Performance should not degrade significantly
    const finalMetrics = await Graph3DTestHelpers.getPerformanceMetrics(page);
    expect(finalMetrics.fps).toBeGreaterThanOrEqual(initialMetrics.fps - 10); // Allow 10 FPS drop
    
    // Memory usage should not increase significantly
    if (initialMetrics.memoryUsage > 0 && finalMetrics.memoryUsage > 0) {
      const memoryIncrease = finalMetrics.memoryUsage - initialMetrics.memoryUsage;
      expect(memoryIncrease).toBeLessThan(50 * 1024 * 1024); // Less than 50MB increase
    }
  });
});