/**
 * API Connectivity E2E Test Suite
 * 
 * Tests for graph data API endpoints and real data integration
 * Validates SP_004 data loading and error handling requirements
 * 
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { test, expect, Page } from '@playwright/test';
import { GraphPage } from '../pages/graph-page';

test.describe('Graph API Connectivity', () => {
  let graphPage: GraphPage;

  test.beforeEach(async ({ page }) => {
    graphPage = new GraphPage(page);
  });

  test.describe('Real Data Integration', () => {
    test('should load graph data from Neo4j via API endpoints', async ({ page }) => {
      // Intercept API calls to verify they're being made
      const apiRequests: string[] = [];
      
      page.on('request', request => {
        if (request.url().includes('/api/graph/')) {
          apiRequests.push(request.url());
        }
      });
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Should have made API calls to load graph data
      expect(apiRequests.length).toBeGreaterThan(0);
      expect(apiRequests.some(url => url.includes('/api/graph/data'))).toBeTruthy();
    });

    test('should display meaningful graph statistics from real data', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      const nodeCount = await graphPage.getNodeCount();
      const linkCount = await graphPage.getLinkCount();
      
      // Should reflect actual parsed data (not mock/empty data)
      expect(nodeCount).toBeGreaterThan(100); // Expect substantial data
      expect(linkCount).toBeGreaterThan(50);
      
      // Verify data represents 174+ participants from SP_001-003
      expect(nodeCount).toBeGreaterThanOrEqual(174);
    });

    test('should handle API endpoint failures gracefully', async ({ page }) => {
      // Mock API failure
      await page.route('**/api/graph/**', route => route.abort());
      
      await graphPage.goto('/graph');
      
      // Should show error message instead of hanging
      const errorMessage = page.locator('#error-message');
      await expect(errorMessage).toBeVisible({ timeout: 10000 });
      await expect(errorMessage).toContainText(/failed|error/i);
    });
  });

  test.describe('Database Integration Health', () => {
    test('should verify Neo4j connectivity and data availability', async ({ page }) => {
      // Test direct API endpoint
      const response = await page.request.get('/api/graph/stats');
      expect(response.ok()).toBeTruthy();
      
      const stats = await response.json();
      expect(stats).toHaveProperty('nodes');
      expect(stats).toHaveProperty('relationships');
      expect(stats.nodes).toBeGreaterThan(0);
    });

    test('should handle database connection errors', async ({ page }) => {
      // Mock database unavailable
      await page.route('**/api/graph/stats', route => 
        route.fulfill({ status: 500, body: 'Database connection failed' })
      );
      
      const response = await page.request.get('/api/graph/stats');
      expect(response.status()).toBe(500);
      
      // UI should handle this gracefully
      await graphPage.goto('/graph');
      const errorMessage = page.locator('#error-message');
      await expect(errorMessage).toBeVisible({ timeout: 10000 });
    });
  });

  test.describe('Data Loading Performance', () => {
    test('should load graph data within acceptable time limits', async ({ page }) => {
      const startTime = performance.now();
      
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      const loadTime = performance.now() - startTime;
      
      // Should load within 5 seconds even with real database
      expect(loadTime).toBeLessThan(5000);
    });

    test('should show loading states during data fetch', async ({ page }) => {
      // Slow down API to test loading states
      await page.route('**/api/graph/data', async route => {
        await new Promise(resolve => setTimeout(resolve, 1000));
        route.continue();
      });
      
      await graphPage.goto('/graph');
      
      // Should show loading overlay initially
      await expect(graphPage.loadingOverlay).toBeVisible();
      
      // Then hide it after loading completes
      await expect(graphPage.loadingOverlay).not.toBeVisible({ timeout: 10000 });
    });

    test('should handle large datasets without memory issues', async ({ page }) => {
      await graphPage.goto('/graph');
      await graphPage.waitForInitialization();
      
      // Monitor memory usage (basic check)
      const memoryInfo = await page.evaluate(() => {
        return (performance as any).memory ? {
          usedJSHeapSize: (performance as any).memory.usedJSHeapSize,
          totalJSHeapSize: (performance as any).memory.totalJSHeapSize
        } : null;
      });
      
      if (memoryInfo) {
        // Should not exceed 200MB as per project requirements
        expect(memoryInfo.usedJSHeapSize).toBeLessThan(200 * 1024 * 1024);
      }
    });
  });
});