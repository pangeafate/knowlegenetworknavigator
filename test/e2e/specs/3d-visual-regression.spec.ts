/**
 * 3D Visual Regression Test Suite
 * 
 * Screenshot-based testing for 3D force graph visual consistency
 * Validates Epic 2 visual requirements and SP_004 UI completion
 * 
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { test, expect } from '@playwright/test';
import { GraphPage } from '../pages/graph-page';

test.describe('3D Graph Visual Regression', () => {
  test.beforeEach(async ({ page }) => {
    // Disable animations for consistent screenshots
    await page.addInitScript(() => {
      window.matchMedia = () => ({
        matches: false,
        addListener: () => {},
        removeListener: () => {}
      });
    });
  });

  test.describe('Initial Load States', () => {
    test('should show consistent loading screen', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      // Slow down initialization to capture loading state
      await page.route('**/api/graph/**', async route => {
        await new Promise(resolve => setTimeout(resolve, 2000));
        route.continue();
      });
      
      await graphPage.goto('/graph');
      
      // Capture loading state
      await expect(graphPage.loadingOverlay).toBeVisible();
      await expect(page).toHaveScreenshot('3d-graph-loading-state.png');
    });

    test('should show consistent initialized graph view', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Wait for stabilization
      await page.waitForTimeout(3000);
      
      // Capture fully loaded state
      await expect(page).toHaveScreenshot('3d-graph-initialized.png', {
        threshold: 0.3, // Allow some WebGL rendering differences
        maxDiffPixels: 1000
      });
    });
  });

  test.describe('UI Component Layout', () => {
    test('should maintain controls panel layout', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Focus on controls panel
      const controlsPanel = graphPage.controlsPanel;
      await expect(controlsPanel).toHaveScreenshot('controls-panel.png');
    });

    test('should maintain info panel statistics display', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Wait for statistics to populate
      await page.waitForTimeout(2000);
      
      const infoPanel = graphPage.infoPanel;
      await expect(infoPanel).toHaveScreenshot('info-panel.png');
    });

    test('should handle search bar interactions visually', async ({ page }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Focus search bar
      await graphPage.searchBar.focus();
      await graphPage.searchBar.fill('test query');
      
      await expect(graphPage.controlsPanel).toHaveScreenshot('search-active.png');
    });
  });

  test.describe('Responsive Design Visual Tests', () => {
    test('should maintain layout on mobile viewport', async ({ page }) => {
      await page.setViewportSize({ width: 375, height: 667 });
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      await page.waitForTimeout(2000);
      
      await expect(page).toHaveScreenshot('3d-graph-mobile.png', {
        fullPage: true,
        threshold: 0.3
      });
    });

    test('should maintain layout on tablet viewport', async ({ page }) => {
      await page.setViewportSize({ width: 768, height: 1024 });
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      await page.waitForTimeout(2000);
      
      await expect(page).toHaveScreenshot('3d-graph-tablet.png', {
        fullPage: true,
        threshold: 0.3
      });
    });

    test('should maintain layout on desktop viewport', async ({ page }) => {
      await page.setViewportSize({ width: 1280, height: 720 });
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      await page.waitForTimeout(2000);
      
      await expect(page).toHaveScreenshot('3d-graph-desktop.png', {
        fullPage: true,
        threshold: 0.3
      });
    });
  });

  test.describe('Error State Visuals', () => {
    test('should show consistent error message display', async ({ page }) => {
      // Mock WebGL failure
      await page.addInitScript(() => {
        Object.defineProperty(HTMLCanvasElement.prototype, 'getContext', {
          value: () => null
        });
      });
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      
      const errorMessage = page.locator('#error-message');
      await expect(errorMessage).toBeVisible();
      
      await expect(page).toHaveScreenshot('webgl-error-state.png');
    });

    test('should show consistent API failure display', async ({ page }) => {
      // Mock API failure
      await page.route('**/api/graph/**', route => route.abort());
      
      const graphPage = new GraphPage(page);
      await graphPage.goto('/graph');
      
      const errorMessage = page.locator('#error-message');
      await expect(errorMessage).toBeVisible({ timeout: 10000 });
      
      await expect(page).toHaveScreenshot('api-error-state.png');
    });
  });

  test.describe('Cross-Browser Visual Consistency', () => {
    test('should render consistently across browsers', async ({ page, browserName }) => {
      const graphPage = new GraphPage(page);
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Wait for stabilization
      await page.waitForTimeout(3000);
      
      // Browser-specific screenshots
      await expect(page).toHaveScreenshot(`3d-graph-${browserName}.png`, {
        threshold: 0.4, // Allow more variance across browsers
        maxDiffPixels: 2000
      });
    });
  });
});