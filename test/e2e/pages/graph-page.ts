/**
 * GraphPage - Page Object Model for 3D Force Graph Interface
 * 
 * Encapsulates interactions with the 3D knowledge galaxy visualization.
 * Supports testing for SP_004 completion and Epic 2 user stories.
 * 
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { Page, Locator, expect } from '@playwright/test';

export class GraphPage {
  readonly page: Page;
  readonly graphContainer: Locator;
  readonly loadingOverlay: Locator;
  readonly errorMessage: Locator;
  readonly nodeCountDisplay: Locator;
  readonly linkCountDisplay: Locator;
  readonly fpsDisplay: Locator;
  readonly searchBar: Locator;
  readonly focusSlider: Locator;
  readonly controlsPanel: Locator;
  readonly infoPanel: Locator;

  constructor(page: Page) {
    this.page = page;
    this.graphContainer = page.locator('#graph-container');
    this.loadingOverlay = page.locator('#loading-overlay');
    this.errorMessage = page.locator('#error-message');
    this.nodeCountDisplay = page.locator('#node-count');
    this.linkCountDisplay = page.locator('#link-count');
    this.fpsDisplay = page.locator('#fps-display');
    this.searchBar = page.locator('#search-bar');
    this.focusSlider = page.locator('#focus-slider');
    this.controlsPanel = page.locator('#controls-panel');
    this.infoPanel = page.locator('#info-panel');
  }

  async goto(path: string = '/graph') {
    await this.page.goto(path);
  }

  async waitForInitialization(timeout: number = 10000) {
    // Wait for loading overlay to disappear
    await expect(this.loadingOverlay).not.toBeVisible({ timeout });
    
    // Ensure no error message
    await expect(this.errorMessage).not.toBeVisible();
    
    // Wait for graph canvas to be present
    await expect(this.page.locator('canvas')).toBeVisible({ timeout: 5000 });
  }

  async getNodeCount(): Promise<number> {
    const text = await this.nodeCountDisplay.textContent();
    return parseInt(text || '0');
  }

  async getLinkCount(): Promise<number> {
    const text = await this.linkCountDisplay.textContent();
    return parseInt(text || '0');
  }

  async getCurrentFPS(): Promise<number> {
    const text = await this.fpsDisplay.textContent();
    return parseInt(text || '0');
  }

  async getFPSDisplay(): Promise<number> {
    // Wait a bit for FPS to stabilize and be displayed
    await this.page.waitForTimeout(2000);
    return this.getCurrentFPS();
  }

  async monitorFPSForDuration(durationMs: number): Promise<number> {
    const samples: number[] = [];
    const interval = 100; // Sample every 100ms
    const iterations = durationMs / interval;
    
    for (let i = 0; i < iterations; i++) {
      const fps = await this.getCurrentFPS();
      if (fps > 0) {
        samples.push(fps);
      }
      await this.page.waitForTimeout(interval);
    }
    
    if (samples.length === 0) return 0;
    
    // Return average FPS
    return samples.reduce((sum, fps) => sum + fps, 0) / samples.length;
  }

  async getFirstVisibleNode(): Promise<Locator | null> {
    // Wait for canvas to be ready
    const canvas = this.page.locator('canvas').first();
    await expect(canvas).toBeVisible();
    
    // For 3D graphs, we can't easily select individual nodes
    // Return the canvas area where nodes would be
    return canvas;
  }

  async searchForNode(query: string) {
    await this.searchBar.fill(query);
    // Wait for search to process
    await this.page.waitForTimeout(500);
  }

  async adjustFocusDepth(value: number) {
    await this.focusSlider.fill(value.toString());
  }

  async takeScreenshot(name: string) {
    return await this.page.screenshot({
      path: `test-results/screenshots/${name}.png`,
      fullPage: true
    });
  }

  async isWebGLSupported(): Promise<boolean> {
    return await this.page.evaluate(() => {
      const canvas = document.createElement('canvas');
      const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
      return !!gl;
    });
  }

  async getRendererInfo(): Promise<any> {
    return await this.page.evaluate(() => {
      const canvas = document.createElement('canvas');
      const gl = canvas.getContext('webgl');
      if (!gl) return null;
      
      const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
      return {
        renderer: debugInfo ? gl.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL) : 'Unknown',
        vendor: debugInfo ? gl.getParameter(debugInfo.UNMASKED_VENDOR_WEBGL) : 'Unknown'
      };
    });
  }

  async measureLoadTime(): Promise<number> {
    const startTime = performance.now();
    await this.waitForInitialization();
    return performance.now() - startTime;
  }

  // Performance testing utilities
  async simulateNetworkConditions(conditions: 'slow3g' | 'fast3g' | 'offline') {
    const conditionsMap = {
      slow3g: { downloadThroughput: 50000, uploadThroughput: 50000, latency: 2000 },
      fast3g: { downloadThroughput: 750000, uploadThroughput: 250000, latency: 562.5 },
      offline: { offline: true }
    };
    
    const context = this.page.context();
    await (context as any).setOffline?.(conditions === 'offline');
    
    if (conditions !== 'offline') {
      await (context as any).route?.('**/*', (route: any) => {
        // Simulate network delay
        setTimeout(() => route.continue(), conditionsMap[conditions].latency);
      });
    }
  }
}