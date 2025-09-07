/**
 * Wait Conditions for 3D Visualization Testing
 * 
 * Custom wait utilities for 3D scene operations that require special timing.
 * These conditions prevent test flakiness by properly waiting for async 3D operations.
 * 
 * @fileoverview Wait conditions for WebGL, Three.js, and 3d-force-graph operations
 */

import { Page, expect } from '@playwright/test';

/**
 * Global interface extensions for 3D visualization globals
 * These interfaces define the expected global objects in the browser
 */
declare global {
  interface Window {
    graph3d?: {
      scene: any;
      renderer: any; 
      camera: any;
      graphData: () => { nodes: any[]; links: any[] };
      controls: any;
    };
    currentFPS?: number;
    performance: Performance;
    THREE?: any;
  }
}

/**
 * 3D Visualization Wait Conditions
 * 
 * Provides specialized wait conditions for 3D scene operations that
 * require careful timing due to WebGL context initialization, 
 * async data loading, and rendering pipeline delays.
 */
export class Graph3DWaitConditions {
  
  /**
   * Wait for WebGL context and Three.js scene to initialize
   * 
   * This is the foundational wait condition that ensures the 3D environment
   * is ready before attempting any other 3D operations.
   * 
   * @param page - Playwright page object
   * @param timeout - Maximum wait time in milliseconds (default: 10000)
   * @returns Promise that resolves when scene is initialized
   */
  static async waitForSceneInitialization(page: Page, timeout = 10000): Promise<void> {
    // First, wait for the custom event that signals full initialization
    try {
      await page.waitForFunction(() => {
        return window.graph3d && window.graph3d.isInitialized && window.graph3d.isInitialized();
      }, undefined, { timeout: timeout / 2 });
    } catch (error) {
      console.log('Custom event wait failed, trying direct object checks...');
    }
    
    // Then verify all scene objects are available
    await page.waitForFunction(() => {
      return window.graph3d && 
             window.graph3d.scene &&
             window.graph3d.renderer &&
             window.graph3d.camera &&
             window.THREE;
    }, undefined, { timeout });
    
    // Additional check for WebGL context
    await page.waitForFunction(() => {
      const canvas = document.querySelector('canvas');
      if (!canvas) return false;
      const gl = canvas.getContext('webgl') || canvas.getContext('webgl2');
      return gl !== null;
    }, undefined, { timeout: 5000 });
  }

  /**
   * Wait for minimum number of nodes to be rendered in the graph
   * 
   * Ensures that data has been loaded from the API and rendered
   * in the 3D scene before proceeding with interaction tests.
   * 
   * @param page - Playwright page object
   * @param minNodes - Minimum number of nodes expected (default: 50, realistic for our data)
   * @param timeout - Maximum wait time in milliseconds (default: 15000)
   * @returns Promise that resolves when nodes are rendered
   */
  static async waitForNodeRendering(page: Page, minNodes = 50, timeout = 15000): Promise<void> {
    await page.waitForFunction((min) => {
      return window.graph3d && 
             window.graph3d.graphData &&
             window.graph3d.graphData().nodes.length >= min;
    }, minNodes, { timeout });
    
    // Wait for DOM elements to be rendered
    await page.waitForSelector('canvas', { timeout: 5000 });
  }

  /**
   * Wait for stable frame rate performance
   * 
   * Ensures the 3D rendering is performing at acceptable frame rates
   * before proceeding with performance-sensitive tests.
   * 
   * @param page - Playwright page object
   * @param targetFPS - Target frames per second (default: 55)
   * @param timeout - Maximum wait time in milliseconds (default: 8000)
   * @returns Promise that resolves when frame rate is stable
   */
  static async waitForStableFrameRate(page: Page, targetFPS = 55, timeout = 8000): Promise<void> {
    await page.waitForFunction((fps) => {
      return window.currentFPS && 
             window.currentFPS >= fps;
    }, targetFPS, { timeout });
  }

  /**
   * Wait for camera controls to be interactive
   * 
   * Ensures camera controls are properly initialized and responsive
   * before attempting navigation tests.
   * 
   * @param page - Playwright page object
   * @param timeout - Maximum wait time in milliseconds (default: 5000)
   * @returns Promise that resolves when controls are ready
   */
  static async waitForCameraControls(page: Page, timeout = 5000): Promise<void> {
    await page.waitForFunction(() => {
      return window.graph3d && 
             window.graph3d.controls &&
             typeof window.graph3d.controls.enabled !== 'undefined';
    }, undefined, { timeout });
  }

  /**
   * Wait for data loading to complete
   * 
   * Waits for Neo4j API data to be fully loaded and processed.
   * 
   * @param page - Playwright page object
   * @param timeout - Maximum wait time in milliseconds (default: 10000)
   * @returns Promise that resolves when data is loaded
   */
  static async waitForDataLoad(page: Page, timeout = 10000): Promise<void> {
    // Wait for API loading indicator to disappear or data to be present
    await Promise.race([
      page.waitForSelector('[data-testid="loading-indicator"]', { 
        state: 'hidden', 
        timeout 
      }).catch(() => {}), // Ignore if loading indicator doesn't exist
      
      page.waitForFunction(() => {
        return window.graph3d && 
               window.graph3d.graphData &&
               window.graph3d.graphData().nodes.length > 0;
      }, undefined, { timeout })
    ]);
  }

  /**
   * Wait for animation to complete
   * 
   * Waits for 3D animations to finish before taking screenshots
   * or performing visual assertions.
   * 
   * @param page - Playwright page object
   * @param duration - Expected animation duration in milliseconds (default: 2000)
   * @returns Promise that resolves after animation completes
   */
  static async waitForAnimationComplete(page: Page, duration = 2000): Promise<void> {
    await page.waitForTimeout(duration);
    
    // Additional check for animation state if available
    await page.waitForFunction(() => {
      // Check if any animations are running
      const animatingElements = document.querySelectorAll('[data-animating="true"]');
      return animatingElements.length === 0;
    }, undefined, { timeout: 5000 }).catch(() => {
      // Ignore if no animation tracking is implemented
    });
  }

  /**
   * Combined initialization wait
   * 
   * Convenience method that waits for all critical 3D components
   * to be ready for testing.
   * 
   * @param page - Playwright page object
   * @param minNodes - Minimum nodes to wait for (default: 50, realistic for our data)
   * @returns Promise that resolves when everything is ready
   */
  static async waitForFullInitialization(page: Page, minNodes = 50): Promise<void> {
    await this.waitForSceneInitialization(page);
    await this.waitForDataLoad(page);
    await this.waitForNodeRendering(page, minNodes);
    await this.waitForCameraControls(page);
    await this.waitForAnimationComplete(page, 1000); // Short wait for initial positioning
  }
}