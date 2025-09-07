/**
 * Visual Regression Testing with Screenshots
 * 
 * Tests for visual validation of the 3D Knowledge Network Navigator
 * Uses screenshot comparison to detect unintended visual changes:
 * - Initial galaxy view baseline
 * - Camera position variations
 * - Node interaction states
 * - Cross-browser visual consistency
 * 
 * @fileoverview Visual regression tests using Playwright screenshots
 */

import { test, expect } from '@playwright/test';
import { Graph3DWaitConditions } from '../utils/wait-conditions';
import { Graph3DTestHelpers } from '../utils/3d-test-helpers';

test.describe('Visual Regression Testing - 3D Galaxy Screenshots', () => {
  
  test.beforeEach(async ({ page }) => {
    await Graph3DTestHelpers.loadAndWaitFor3D(page);
  });

  test('should capture stable baseline screenshot of initial galaxy view', async ({ page }) => {
    // TDD: This test will initially fail until screenshot infrastructure is properly set up
    
    // Ensure scene is fully stable
    await Graph3DWaitConditions.waitForFullInitialization(page, 174);
    await Graph3DWaitConditions.waitForStableFrameRate(page, 55);
    await Graph3DWaitConditions.waitForAnimationComplete(page, 2000);
    
    // Take baseline screenshot
    await expect(page).toHaveScreenshot('galaxy-view-baseline.png', {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.3,
      animations: 'disabled'
    });
  });

  test('should capture consistent screenshots across camera positions', async ({ page }) => {
    // TDD: This test will initially fail until camera position consistency is achieved
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Test different camera angles
    const cameraPositions = [
      { name: 'front-view', rotate: 0 },
      { name: 'side-view', rotate: 90 },
      { name: 'angled-view', rotate: 45 },
      { name: 'back-view', rotate: 180 }
    ];
    
    for (const position of cameraPositions) {
      // Move camera to specific position
      await Graph3DTestHelpers.simulateCameraMovement(page, 'rotate', position.rotate);
      await Graph3DWaitConditions.waitForAnimationComplete(page, 1000);
      
      // Take screenshot at this position
      await expect(page).toHaveScreenshot(`galaxy-view-${position.name}.png`, {
        fullPage: false,
        clip: { x: 0, y: 0, width: 1280, height: 720 },
        threshold: 0.3,
        animations: 'disabled'
      });
    }
  });

  test('should capture screenshots at different zoom levels', async ({ page }) => {
    // TDD: This test will initially fail until zoom level visual consistency is ensured
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    const zoomLevels = [
      { name: 'zoomed-out', zoom: 5 },
      { name: 'default', zoom: 0 },
      { name: 'zoomed-in', zoom: -3 }
    ];
    
    for (const level of zoomLevels) {
      if (level.zoom !== 0) {
        await Graph3DTestHelpers.simulateCameraMovement(page, 'zoom', level.zoom);
        await Graph3DWaitConditions.waitForAnimationComplete(page, 1000);
      }
      
      await expect(page).toHaveScreenshot(`galaxy-view-${level.name}.png`, {
        fullPage: false,
        clip: { x: 0, y: 0, width: 1280, height: 720 },
        threshold: 0.3,
        animations: 'disabled'
      });
    }
  });

  test('should capture hover states for visual validation', async ({ page }) => {
    // TDD: This test will initially fail until hover visual effects are implemented
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Capture before hover
    await expect(page).toHaveScreenshot('before-hover.png', {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.3,
      animations: 'disabled'
    });
    
    // Perform hover interaction
    const canvas = page.locator('canvas');
    const boundingBox = await canvas.boundingBox();
    const centerX = boundingBox!.x + boundingBox!.width / 2;
    const centerY = boundingBox!.y + boundingBox!.height / 2;
    
    await page.mouse.move(centerX, centerY);
    await page.waitForTimeout(300); // Wait for hover effect
    
    // Capture during hover
    await expect(page).toHaveScreenshot('during-hover.png', {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.3,
      animations: 'disabled'
    });
  });

  test('should handle different viewport sizes consistently', async ({ page }) => {
    // TDD: This test will initially fail until responsive design is fully implemented
    
    const viewportSizes = [
      { name: 'desktop-large', width: 1920, height: 1080 },
      { name: 'desktop-standard', width: 1280, height: 720 },
      { name: 'tablet-landscape', width: 1024, height: 768 },
      { name: 'tablet-portrait', width: 768, height: 1024 },
      { name: 'mobile-large', width: 414, height: 896 }
    ];
    
    for (const viewport of viewportSizes) {
      await page.setViewportSize({ width: viewport.width, height: viewport.height });
      await page.waitForTimeout(500); // Wait for resize
      
      await Graph3DWaitConditions.waitForFullInitialization(page);
      
      await expect(page).toHaveScreenshot(`galaxy-view-${viewport.name}.png`, {
        fullPage: false,
        threshold: 0.4, // Slightly higher threshold for responsive differences
        animations: 'disabled'
      });
    }
  });

  test('should capture loading states and transitions', async ({ page }) => {
    // TDD: This test will initially fail until loading state visuals are implemented
    
    // Capture loading state by intercepting and delaying API response
    await page.route('/api/graph-data', async route => {
      // Delay response to capture loading state
      await new Promise(resolve => setTimeout(resolve, 1000));
      await route.continue();
    });
    
    // Start fresh page load
    await page.reload();
    
    // Capture loading state (if loading indicator exists)
    await page.waitForLoadState('domcontentloaded');
    
    const loadingIndicator = page.locator('[data-testid="loading-indicator"], .loading, .spinner');
    if (await loadingIndicator.isVisible()) {
      await expect(page).toHaveScreenshot('loading-state.png', {
        fullPage: false,
        clip: { x: 0, y: 0, width: 1280, height: 720 },
        threshold: 0.3
      });
    }
    
    // Wait for full load and capture final state
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    await expect(page).toHaveScreenshot('loaded-state.png', {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.3,
      animations: 'disabled'
    });
  });

  test('should capture error states gracefully', async ({ page }) => {
    // TDD: This test will initially fail until error state handling is implemented
    
    // Simulate API error
    await page.route('/api/graph-data', async route => {
      await route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ error: 'Internal Server Error' })
      });
    });
    
    await page.reload();
    await page.waitForLoadState('domcontentloaded');
    await page.waitForTimeout(2000); // Wait for error state to appear
    
    // Capture error state
    await expect(page).toHaveScreenshot('error-state.png', {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.3
    });
  });

  test('should maintain visual consistency with empty data', async ({ page }) => {
    // TDD: This test will initially fail until empty state handling is implemented
    
    // Simulate empty data response
    await page.route('/api/graph-data', async route => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ nodes: [], links: [] })
      });
    });
    
    await page.reload();
    await Graph3DWaitConditions.waitForSceneInitialization(page);
    
    // Capture empty state
    await expect(page).toHaveScreenshot('empty-state.png', {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.3,
      animations: 'disabled'
    });
  });

  test('should capture performance overlay if present', async ({ page }) => {
    // TDD: This test will initially fail until performance overlay is implemented
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Look for FPS counter or performance metrics display
    const performanceOverlay = page.locator('[data-testid="fps-counter"], [data-testid="performance-stats"], .performance-overlay');
    
    if (await performanceOverlay.isVisible()) {
      await expect(page).toHaveScreenshot('with-performance-overlay.png', {
        fullPage: false,
        clip: { x: 0, y: 0, width: 1280, height: 720 },
        threshold: 0.3,
        animations: 'disabled'
      });
    }
  });

  test('should capture fullscreen view if supported', async ({ page }) => {
    // TDD: This test will initially fail until fullscreen functionality is implemented
    
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Look for fullscreen button
    const fullscreenButton = page.locator('[data-testid="fullscreen-button"], .fullscreen-toggle, button[title*="fullscreen"]');
    
    if (await fullscreenButton.isVisible()) {
      // Note: Actual fullscreen API testing is limited in automated tests
      // This mainly tests the UI elements
      await expect(page).toHaveScreenshot('fullscreen-controls.png', {
        fullPage: false,
        clip: { x: 0, y: 0, width: 1280, height: 720 },
        threshold: 0.3,
        animations: 'disabled'
      });
    }
  });
});

test.describe('Cross-Browser Visual Consistency', () => {
  
  // These tests run across all browsers configured in playwright.config.ts
  
  test('should render consistently across browsers', async ({ page, browserName }) => {
    // TDD: This test will initially fail until cross-browser rendering is consistent
    
    await Graph3DTestHelpers.loadAndWaitFor3D(page);
    
    // Take browser-specific screenshot
    await expect(page).toHaveScreenshot(`galaxy-view-${browserName}.png`, {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.4, // Higher threshold for browser differences
      animations: 'disabled'
    });
  });

  test('should handle WebGL rendering differences gracefully', async ({ page, browserName }) => {
    // TDD: This test will initially fail until WebGL cross-browser compatibility is ensured
    
    await Graph3DWaitConditions.waitForSceneInitialization(page);
    
    // Verify WebGL is working in this browser
    const webglSupport = await Graph3DTestHelpers.verifyWebGLSupport(page);
    expect(webglSupport.webgl).toBe(true);
    
    // Take WebGL-specific screenshot
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    await expect(page).toHaveScreenshot(`webgl-rendering-${browserName}.png`, {
      fullPage: false,
      clip: { x: 0, y: 0, width: 1280, height: 720 },
      threshold: 0.4,
      animations: 'disabled'
    });
  });
});