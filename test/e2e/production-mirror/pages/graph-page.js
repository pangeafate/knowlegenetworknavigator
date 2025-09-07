/**
 * Graph Page Object for Production-Mirroring E2E Tests
 * 
 * Provides methods to interact with the 3D graph visualization.
 * Tests actual WebGL rendering, Three.js functionality, and graph data.
 */

class GraphPage {
  constructor(page) {
    this.page = page;
    this.url = '/graph';
    
    // Selectors for graph page elements
    this.selectors = {
      graphContainer: '[data-testid="graph-container"], #graph-container, .graph-container',
      canvas: 'canvas',
      loadingIndicator: '[data-testid="loading"], .loading',
      errorMessage: '[data-testid="error"], .error',
      nodeInfo: '[data-testid="node-info"], .node-info',
      searchBox: '[data-testid="search"], input[type="search"]',
      searchButton: '[data-testid="search-button"], .search-button',
      statsPanel: '[data-testid="stats"], .stats-panel',
      controlsPanel: '[data-testid="controls"], .controls-panel'
    };
    
    this.performance = {
      frameCount: 0,
      lastFrameTime: 0,
      fps: 0
    };
  }

  /**
   * Navigate to graph page
   * @param {Object} options - Navigation options
   * @returns {Promise<void>}
   */
  async goto(options = {}) {
    const navigationOptions = {
      waitUntil: 'networkidle',
      timeout: 15000, // Longer timeout for graph loading
      ...options
    };
    
    await this.page.goto(this.url, navigationOptions);
  }

  /**
   * Wait for graph to be fully loaded and rendered
   * @returns {Promise<void>}
   */
  async waitForGraphLoad() {
    // Wait for page structure
    await this.page.waitForSelector(this.selectors.graphContainer, { timeout: 15000 });
    
    // Wait for canvas to be present (WebGL context)
    await this.page.waitForSelector(this.selectors.canvas, { timeout: 10000 });
    
    // Wait for loading indicator to disappear
    try {
      await this.page.waitForSelector(this.selectors.loadingIndicator, { 
        state: 'hidden', 
        timeout: 10000 
      });
    } catch (error) {
      // Loading indicator might not be present
    }
    
    // Wait for WebGL initialization
    await this.waitForWebGLReady();
    
    // Wait for graph data to load
    await this.waitForGraphData();
  }

  /**
   * Wait for WebGL context to be initialized
   * @returns {Promise<void>}
   */
  async waitForWebGLReady() {
    const webglReady = await this.page.evaluate(() => {
      const canvas = document.querySelector('canvas');
      if (!canvas) return false;
      
      const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
      return gl !== null;
    });
    
    if (!webglReady) {
      throw new Error('WebGL context failed to initialize');
    }
  }

  /**
   * Wait for graph data to be loaded and rendered
   * @returns {Promise<void>}
   */
  async waitForGraphData() {
    // Wait for API call to complete
    await this.page.waitForResponse(response => 
      response.url().includes('/api/graph') && response.status() === 200,
      { timeout: 10000 }
    );
    
    // Wait for nodes to be rendered
    await this.page.waitForFunction(() => {
      return window.graphData && window.graphData.nodes && window.graphData.nodes.length > 0;
    }, { timeout: 10000 });
  }

  /**
   * Check if graph is fully loaded and functional
   * @returns {Promise<boolean>}
   */
  async isGraphLoaded() {
    try {
      await this.waitForGraphLoad();
      
      // Check for errors
      const hasError = await this.hasError();
      if (hasError) {
        return false;
      }
      
      // Verify graph data
      const hasData = await this.hasGraphData();
      if (!hasData) {
        return false;
      }
      
      return true;
      
    } catch (error) {
      console.error('Graph load check failed:', error);
      return false;
    }
  }

  /**
   * Check if there's an error on the page
   * @returns {Promise<boolean>}
   */
  async hasError() {
    try {
      const errorElement = await this.page.$(this.selectors.errorMessage);
      return errorElement !== null;
    } catch (error) {
      return false;
    }
  }

  /**
   * Check if graph has data loaded
   * @returns {Promise<boolean>}
   */
  async hasGraphData() {
    return await this.page.evaluate(() => {
      return window.graphData && 
             window.graphData.nodes && 
             window.graphData.nodes.length > 0;
    });
  }

  /**
   * Get graph statistics
   * @returns {Promise<Object>}
   */
  async getGraphStats() {
    return await this.page.evaluate(() => {
      if (!window.graphData) {
        return { nodes: 0, links: 0, error: 'No graph data' };
      }
      
      return {
        nodes: window.graphData.nodes ? window.graphData.nodes.length : 0,
        links: window.graphData.links ? window.graphData.links.length : 0,
        nodeTypes: window.graphData.nodes ? 
          [...new Set(window.graphData.nodes.map(n => n.type))] : []
      };
    });
  }

  /**
   * Test graph interactions (hover, click, zoom)
   * @returns {Promise<Object>}
   */
  async testInteractions() {
    const interactions = {
      hover: false,
      click: false,
      zoom: false,
      pan: false
    };
    
    const canvas = await this.page.$(this.selectors.canvas);
    if (!canvas) {
      return interactions;
    }
    
    // Test hover
    try {
      await canvas.hover();
      await this.page.waitForTimeout(500);
      interactions.hover = true;
    } catch (error) {
      console.warn('Hover interaction failed:', error.message);
    }
    
    // Test click
    try {
      await canvas.click();
      await this.page.waitForTimeout(500);
      interactions.click = true;
    } catch (error) {
      console.warn('Click interaction failed:', error.message);
    }
    
    // Test zoom (wheel)
    try {
      await canvas.hover();
      await this.page.mouse.wheel(0, -100); // Zoom in
      await this.page.waitForTimeout(500);
      interactions.zoom = true;
    } catch (error) {
      console.warn('Zoom interaction failed:', error.message);
    }
    
    // Test pan (drag)
    try {
      const box = await canvas.boundingBox();
      await this.page.mouse.move(box.x + 100, box.y + 100);
      await this.page.mouse.down();
      await this.page.mouse.move(box.x + 150, box.y + 150);
      await this.page.mouse.up();
      await this.page.waitForTimeout(500);
      interactions.pan = true;
    } catch (error) {
      console.warn('Pan interaction failed:', error.message);
    }
    
    return interactions;
  }

  /**
   * Measure rendering performance (FPS)
   * @param {number} duration - Duration to measure in milliseconds
   * @returns {Promise<Object>}
   */
  async measurePerformance(duration = 5000) {
    // Start performance measurement
    const performanceData = await this.page.evaluate((measureDuration) => {
      return new Promise((resolve) => {
        let frameCount = 0;
        let startTime = performance.now();
        let lastTime = startTime;
        let minFrameTime = Infinity;
        let maxFrameTime = 0;
        
        function measureFrame() {
          const currentTime = performance.now();
          const frameTime = currentTime - lastTime;
          
          frameCount++;
          lastTime = currentTime;
          
          minFrameTime = Math.min(minFrameTime, frameTime);
          maxFrameTime = Math.max(maxFrameTime, frameTime);
          
          if (currentTime - startTime < measureDuration) {
            requestAnimationFrame(measureFrame);
          } else {
            const totalTime = currentTime - startTime;
            const avgFps = (frameCount / totalTime) * 1000;
            
            resolve({
              avgFps: Math.round(avgFps),
              minFps: Math.round(1000 / maxFrameTime),
              maxFps: Math.round(1000 / minFrameTime),
              frameCount,
              totalTime: Math.round(totalTime)
            });
          }
        }
        
        requestAnimationFrame(measureFrame);
      });
    }, duration);
    
    return performanceData;
  }

  /**
   * Test search functionality
   * @param {string} query - Search query
   * @returns {Promise<Object>}
   */
  async testSearch(query) {
    const searchResults = {
      success: false,
      resultCount: 0,
      responseTime: 0,
      error: null
    };
    
    try {
      const searchBox = await this.page.$(this.selectors.searchBox);
      if (!searchBox) {
        searchResults.error = 'Search box not found';
        return searchResults;
      }
      
      const startTime = Date.now();
      
      // Enter search query
      await searchBox.fill(query);
      
      // Trigger search (either button click or Enter key)
      const searchButton = await this.page.$(this.selectors.searchButton);
      if (searchButton) {
        await searchButton.click();
      } else {
        await searchBox.press('Enter');
      }
      
      // Wait for search results
      await this.page.waitForResponse(response => 
        response.url().includes('/api/graph/search') && response.status() === 200,
        { timeout: 5000 }
      );
      
      const endTime = Date.now();
      searchResults.responseTime = endTime - startTime;
      searchResults.success = true;
      
      // Get result count (implementation depends on UI)
      // This would need to be adapted based on actual search UI
      
    } catch (error) {
      searchResults.error = error.message;
    }
    
    return searchResults;
  }

  /**
   * Take screenshot of graph visualization
   * @param {string} filename - Screenshot filename
   * @returns {Promise<void>}
   */
  async takeScreenshot(filename = 'graph-page') {
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const screenshotPath = `test-results/screenshots/${filename}-${timestamp}.png`;
    
    await this.page.screenshot({
      path: screenshotPath,
      fullPage: true
    });
    
    console.log(`📸 Graph screenshot saved: ${screenshotPath}`);
  }

  /**
   * Get WebGL context information
   * @returns {Promise<Object>}
   */
  async getWebGLInfo() {
    return await this.page.evaluate(() => {
      const canvas = document.querySelector('canvas');
      if (!canvas) return { error: 'No canvas found' };
      
      const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
      if (!gl) return { error: 'No WebGL context' };
      
      return {
        vendor: gl.getParameter(gl.VENDOR),
        renderer: gl.getParameter(gl.RENDERER),
        version: gl.getParameter(gl.VERSION),
        shadingLanguageVersion: gl.getParameter(gl.SHADING_LANGUAGE_VERSION),
        maxTextureSize: gl.getParameter(gl.MAX_TEXTURE_SIZE),
        maxVertexAttribs: gl.getParameter(gl.MAX_VERTEX_ATTRIBS)
      };
    });
  }

  /**
   * Check for browser console errors
   * @returns {Promise<Array>}
   */
  async getConsoleErrors() {
    const errors = [];
    
    this.page.on('console', (msg) => {
      if (msg.type() === 'error') {
        errors.push({
          text: msg.text(),
          type: msg.type(),
          timestamp: new Date().toISOString()
        });
      }
    });
    
    // Wait a bit to catch any errors
    await this.page.waitForTimeout(2000);
    
    return errors;
  }
}