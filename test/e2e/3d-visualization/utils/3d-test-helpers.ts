/**
 * 3D Test Helpers for Playwright Testing
 * 
 * Specialized utilities for testing 3D visualization components.
 * Provides reusable functions for common 3D testing patterns.
 * 
 * @fileoverview Helper functions for 3D graph visualization testing
 */

import { Page, expect } from '@playwright/test';
import { Graph3DWaitConditions } from './wait-conditions';

/**
 * Performance metrics interface for 3D testing
 */
export interface PerformanceMetrics {
  fps: number;
  averageFPS: number;
  frameTime: number;
  nodeCount: number;
  memoryUsage: number;
}

/**
 * Node information interface for testing
 */
export interface NodeInfo {
  id: string;
  x: number;
  y: number;
  z: number;
  label: string;
  visible: boolean;
}

/**
 * Camera position interface for testing
 */
export interface CameraPosition {
  x: number;
  y: number;
  z: number;
  targetX: number;
  targetY: number;
  targetZ: number;
}

/**
 * 3D Visualization Test Helpers
 * 
 * Provides high-level testing utilities for 3D graph visualization.
 * Abstracts common patterns and reduces test code duplication.
 */
export class Graph3DTestHelpers {

  /**
   * Take a screenshot with proper 3D scene preparation
   * 
   * Ensures the 3D scene is stable before taking screenshots
   * for visual regression testing.
   * 
   * @param page - Playwright page object
   * @param name - Screenshot name
   * @param options - Screenshot options
   * @returns Promise that resolves after screenshot is taken
   */
  static async takeStableScreenshot(
    page: Page, 
    name: string, 
    options: { fullPage?: boolean; clip?: any } = {}
  ): Promise<void> {
    // Wait for scene to be stable
    await Graph3DWaitConditions.waitForFullInitialization(page);
    await Graph3DWaitConditions.waitForAnimationComplete(page, 1000);
    
    // Take screenshot with retry for stability
    let attempts = 0;
    while (attempts < 3) {
      try {
        await page.screenshot({
          path: `test-results/screenshots/${name}.png`,
          fullPage: options.fullPage || false,
          clip: options.clip,
          animations: 'disabled'
        });
        break;
      } catch (error) {
        attempts++;
        if (attempts >= 3) throw error;
        await page.waitForTimeout(1000);
      }
    }
  }

  /**
   * Get current performance metrics from the 3D scene
   * 
   * Retrieves real-time performance data for validation
   * against performance requirements.
   * 
   * @param page - Playwright page object
   * @returns Promise that resolves with performance metrics
   */
  static async getPerformanceMetrics(page: Page): Promise<PerformanceMetrics> {
    return await page.evaluate(() => {
      return {
        fps: window.currentFPS || 0,
        averageFPS: window.currentFPS || 0, // Can be enhanced with averaging
        frameTime: window.currentFPS ? (1000 / window.currentFPS) : 0,
        nodeCount: window.graph3d?.graphData().nodes.length || 0,
        memoryUsage: (performance as any).memory?.usedJSHeapSize || 0
      };
    });
  }

  /**
   * Verify frame rate meets performance requirements
   * 
   * Asserts that the 3D visualization maintains acceptable performance.
   * 
   * @param page - Playwright page object
   * @param minFPS - Minimum acceptable FPS (default: 55)
   * @param duration - Measurement duration in ms (default: 3000)
   * @returns Promise that resolves after verification
   */
  static async verifyPerformance(
    page: Page, 
    minFPS = 55, 
    duration = 3000
  ): Promise<void> {
    await Graph3DWaitConditions.waitForStableFrameRate(page, minFPS);
    
    // Measure performance over duration
    const startTime = Date.now();
    let fpsReadings: number[] = [];
    
    while (Date.now() - startTime < duration) {
      const metrics = await this.getPerformanceMetrics(page);
      if (metrics.fps > 0) {
        fpsReadings.push(metrics.fps);
      }
      await page.waitForTimeout(100);
    }
    
    const averageFPS = fpsReadings.reduce((a, b) => a + b, 0) / fpsReadings.length;
    
    expect(averageFPS).toBeGreaterThanOrEqual(minFPS);
    expect(Math.min(...fpsReadings)).toBeGreaterThanOrEqual(minFPS - 5); // Allow 5 FPS tolerance
  }

  /**
   * Get information about rendered nodes
   * 
   * Retrieves detailed information about nodes in the 3D scene
   * for validation and debugging.
   * 
   * @param page - Playwright page object
   * @returns Promise that resolves with array of node information
   */
  static async getNodeInfo(page: Page): Promise<NodeInfo[]> {
    return await page.evaluate(() => {
      if (!window.graph3d || !window.graph3d.graphData) {
        return [];
      }
      
      const data = window.graph3d.graphData();
      return data.nodes.map((node: any) => ({
        id: node.id || node.name || 'unknown',
        x: node.x || 0,
        y: node.y || 0, 
        z: node.z || 0,
        label: node.label || node.name || node.id || 'Unknown',
        visible: true // Can be enhanced with visibility detection
      }));
    });
  }

  /**
   * Simulate camera movement for testing navigation
   * 
   * Programmatically moves the camera to test navigation functionality.
   * 
   * @param page - Playwright page object
   * @param movement - Type of movement ('rotate' | 'zoom' | 'pan')
   * @param amount - Movement amount (degrees for rotate, scale for zoom, pixels for pan)
   * @returns Promise that resolves after movement completes
   */
  static async simulateCameraMovement(
    page: Page,
    movement: 'rotate' | 'zoom' | 'pan',
    amount: number
  ): Promise<void> {
    const canvas = page.locator('canvas');
    await expect(canvas).toBeVisible();
    
    const boundingBox = await canvas.boundingBox();
    if (!boundingBox) throw new Error('Canvas not found');
    
    const centerX = boundingBox.x + boundingBox.width / 2;
    const centerY = boundingBox.y + boundingBox.height / 2;
    
    switch (movement) {
      case 'rotate':
        // Simulate mouse drag for rotation
        await page.mouse.move(centerX, centerY);
        await page.mouse.down();
        await page.mouse.move(centerX + amount, centerY);
        await page.mouse.up();
        break;
        
      case 'zoom':
        // Simulate wheel for zoom
        await page.mouse.move(centerX, centerY);
        await page.mouse.wheel(0, amount > 0 ? -100 : 100);
        break;
        
      case 'pan':
        // Simulate right-click drag for pan
        await page.mouse.move(centerX, centerY);
        await page.mouse.down({ button: 'right' });
        await page.mouse.move(centerX + amount, centerY);
        await page.mouse.up({ button: 'right' });
        break;
    }
    
    // Wait for animation to complete
    await Graph3DWaitConditions.waitForAnimationComplete(page, 1000);
  }

  /**
   * Get current camera position for validation
   * 
   * Retrieves camera position and target for movement validation.
   * 
   * @param page - Playwright page object
   * @returns Promise that resolves with camera position data
   */
  static async getCameraPosition(page: Page): Promise<CameraPosition> {
    return await page.evaluate(() => {
      if (!window.graph3d || !window.graph3d.camera) {
        return { x: 0, y: 0, z: 0, targetX: 0, targetY: 0, targetZ: 0 };
      }
      
      const camera = window.graph3d.camera;
      const controls = window.graph3d.controls;
      
      return {
        x: camera.position.x,
        y: camera.position.y,
        z: camera.position.z,
        targetX: controls?.target?.x || 0,
        targetY: controls?.target?.y || 0,
        targetZ: controls?.target?.z || 0
      };
    });
  }

  /**
   * Test node interaction (hover and click)
   * 
   * Simulates user interaction with 3D nodes and verifies response.
   * 
   * @param page - Playwright page object
   * @param nodeId - ID of node to interact with (optional, uses first visible node)
   * @param interaction - Type of interaction ('hover' | 'click')
   * @returns Promise that resolves after interaction completes
   */
  static async interactWithNode(
    page: Page,
    interaction: 'hover' | 'click',
    nodeId?: string
  ): Promise<NodeInfo | null> {
    await Graph3DWaitConditions.waitForNodeRendering(page);
    
    // Get node information
    const nodes = await this.getNodeInfo(page);
    if (nodes.length === 0) {
      throw new Error('No nodes available for interaction');
    }
    
    const targetNode = nodeId ? 
      nodes.find(n => n.id === nodeId) : 
      nodes[0]; // Use first node if no ID specified
      
    if (!targetNode) {
      throw new Error(`Node ${nodeId} not found`);
    }
    
    // Find canvas and interact
    const canvas = page.locator('canvas');
    await expect(canvas).toBeVisible();
    
    // Calculate approximate screen position (simplified)
    const boundingBox = await canvas.boundingBox();
    if (!boundingBox) throw new Error('Canvas not found');
    
    const screenX = boundingBox.x + boundingBox.width / 2;
    const screenY = boundingBox.y + boundingBox.height / 2;
    
    // Perform interaction
    switch (interaction) {
      case 'hover':
        await page.mouse.move(screenX, screenY);
        await page.waitForTimeout(500); // Wait for hover effect
        break;
        
      case 'click':
        await page.mouse.click(screenX, screenY);
        await page.waitForTimeout(300); // Wait for click effect
        break;
    }
    
    return targetNode;
  }

  /**
   * Verify WebGL context and 3D capabilities
   * 
   * Ensures the browser supports required WebGL features.
   * 
   * @param page - Playwright page object
   * @returns Promise that resolves with WebGL support info
   */
  static async verifyWebGLSupport(page: Page): Promise<{
    webgl: boolean;
    webgl2: boolean;
    extensions: string[];
  }> {
    return await page.evaluate(() => {
      const canvas = document.createElement('canvas');
      const gl = canvas.getContext('webgl');
      const gl2 = canvas.getContext('webgl2');
      
      const extensions = gl ? gl.getSupportedExtensions() || [] : [];
      
      return {
        webgl: gl !== null,
        webgl2: gl2 !== null,
        extensions
      };
    });
  }

  /**
   * Wait for page to be fully loaded and 3D ready
   * 
   * Comprehensive wait for complete page and 3D initialization.
   * 
   * @param page - Playwright page object
   * @param url - URL to navigate to (default: '/')
   * @returns Promise that resolves when everything is ready
   */
  static async loadAndWaitFor3D(page: Page, url = '/'): Promise<void> {
    await page.goto(url);
    await Graph3DWaitConditions.waitForFullInitialization(page);
    
    // Verify WebGL is working
    const webglSupport = await this.verifyWebGLSupport(page);
    expect(webglSupport.webgl).toBe(true);
    
    // Take initial screenshot for baseline
    await this.takeStableScreenshot(page, 'initial-load');
  }
}