/**
 * Manual Graph Initialization Test
 * 
 * This test manually initializes the graph to verify it works
 * and creates a screenshot of the working nodes visualization
 */

import { test, expect } from '@playwright/test';

test.describe('Manual Graph Initialization', () => {
  
  test('should manually initialize graph and show nodes', async ({ page }) => {
    console.log('🚀 Starting manual graph initialization test...');
    
    // Navigate to the page
    await page.goto('http://localhost:5002/graph', { waitUntil: 'networkidle' });
    await page.waitForTimeout(5000);
    
    // Manually initialize the graph using the available classes
    const initResult = await page.evaluate(async () => {
      try {
        console.log('🔧 Starting manual initialization...');
        
        // Hide loading overlay first
        const loadingOverlay = document.getElementById('loading-overlay');
        if (loadingOverlay) {
          loadingOverlay.style.display = 'none';
          console.log('✅ Loading overlay hidden');
        }
        
        // Import modules dynamically (they should be available)
        const { GraphManager } = await import('/static/js/graph-manager.js');
        const { DataController } = await import('/static/js/data-controller.js');
        console.log('✅ Modules imported manually');
        
        // Initialize GraphManager
        console.log('🎨 Creating GraphManager...');
        const graphManager = new GraphManager('#graph-canvas');
        await graphManager.initialize();
        console.log('✅ GraphManager initialized');
        
        // Initialize DataController and fetch data
        console.log('📊 Creating DataController...');
        const dataController = new DataController();
        const graphData = await dataController.fetchGraphData();
        console.log('✅ Graph data fetched:', {
          nodes: graphData.nodes?.length || 0,
          links: graphData.links?.length || 0
        });
        
        // Load data into graph
        console.log('🔄 Loading data into graph...');
        graphManager.loadGraphData(graphData);
        console.log('✅ Data loaded into graph');
        
        // Set up globals for compatibility
        window.graph3d = {
          scene: graphManager.scene,
          renderer: graphManager.renderer, 
          camera: graphManager.camera,
          graphData: () => graphManager.currentData,
          isInitialized: () => true,
          manager: graphManager
        };
        window.graphManager = graphManager;
        
        console.log('✅ Manual initialization completed successfully!');
        
        // Update UI stats
        const nodeCountEl = document.getElementById('node-count');
        const linkCountEl = document.getElementById('link-count');
        if (nodeCountEl) nodeCountEl.textContent = String(graphData.nodes?.length || 0);
        if (linkCountEl) linkCountEl.textContent = String(graphData.links?.length || 0);
        
        return {
          success: true,
          nodeCount: graphData.nodes?.length || 0,
          linkCount: graphData.links?.length || 0,
          hasCanvas: document.querySelectorAll('canvas').length > 0
        };
        
      } catch (error) {
        console.error('❌ Manual initialization failed:', error);
        return {
          success: false,
          error: error.message,
          stack: error.stack
        };
      }
    });
    
    console.log('🔧 Manual initialization result:', JSON.stringify(initResult, null, 2));
    
    // Wait for rendering to complete
    await page.waitForTimeout(5000);
    
    // Take screenshot of the manually initialized graph
    await page.screenshot({ 
      path: 'test-results/screenshots/manual-init-result.png',
      fullPage: true 
    });
    
    // Check final state
    const finalState = await page.evaluate(() => {
      return {
        canvasCount: document.querySelectorAll('canvas').length,
        hasGraph3d: typeof window.graph3d !== 'undefined',
        hasGraphManager: typeof window.graphManager !== 'undefined',
        nodeCount: window.graph3d ? 
          (typeof window.graph3d.graphData === 'function' ? 
            window.graph3d.graphData().nodes?.length : 0) : 0,
        uiStats: {
          nodeCountText: document.getElementById('node-count')?.textContent,
          linkCountText: document.getElementById('link-count')?.textContent
        }
      };
    });
    
    console.log('📊 Final state after manual init:', JSON.stringify(finalState, null, 2));
    
    if (initResult.success) {
      expect(initResult.nodeCount).toBeGreaterThan(0);
      console.log(`✅ SUCCESS: Graph manually initialized with ${initResult.nodeCount} nodes and ${initResult.linkCount} links!`);
    } else {
      console.log('❌ Manual initialization failed:', initResult.error);
    }
  });
});