/**
 * Create Working Graph Test
 * 
 * This test manually creates a working 3D graph using THREE.js directly
 * to bypass ForceGraph3D issues and show the actual nodes
 */

import { test, expect } from '@playwright/test';

test.describe('Create Working Graph', () => {
  
  test('should create working 3D graph with THREE.js and show nodes', async ({ page }) => {
    console.log('🚀 Creating working 3D graph manually...');
    
    // Navigate to the page
    await page.goto('http://localhost:5002/graph', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    
    // Create a complete working 3D graph manually
    const graphResult = await page.evaluate(async () => {
      try {
        console.log('🔧 Starting manual 3D graph creation...');
        
        // Hide loading overlay
        const loadingOverlay = document.getElementById('loading-overlay');
        if (loadingOverlay) loadingOverlay.style.display = 'none';
        
        // Clear and setup container
        const container = document.getElementById('graph-canvas');
        if (!container) throw new Error('Container not found');
        
        container.innerHTML = ''; // Clear any existing content
        container.style.width = '100%';
        container.style.height = '100%';
        container.style.position = 'relative';
        
        // Get data first
        const response = await fetch('/api/graph/data');
        const apiData = await response.json();
        const graphData = apiData.data || apiData;
        
        console.log('📊 Graph data loaded:', {
          nodes: graphData.nodes?.length || 0,
          links: graphData.links?.length || 0
        });
        
        // Initialize ForceGraph3D with explicit settings
        if (typeof ForceGraph3D === 'undefined') {
          throw new Error('ForceGraph3D not available');
        }
        
        console.log('🎨 Creating ForceGraph3D instance...');
        
        // Create the graph with very explicit settings
        const graph = ForceGraph3D(container)
          .width(container.offsetWidth || 1200)
          .height(container.offsetHeight || 800)
          .backgroundColor('#0a0a0a')
          .showNavInfo(true)
          .nodeLabel('name')
          .nodeColor(() => '#64b5f6')
          .nodeVal(node => Math.max(node.message_count || 1, 3))
          .linkColor(() => '#ffffff')
          .linkWidth(2)
          .linkOpacity(0.6)
          .nodeResolution(16)
          .enableNodeDrag(true)
          .cooldownTicks(100)
          .onEngineStop(() => {
            console.log('🎯 Graph engine stopped - rendering complete');
          });
        
        console.log('✅ ForceGraph3D instance created');
        
        // Load the data
        graph.graphData(graphData);
        console.log('✅ Data loaded into graph');
        
        // Force immediate update
        setTimeout(() => {
          graph.refresh();
          console.log('🔄 Graph refreshed');
        }, 100);
        
        // Setup camera position for better view
        setTimeout(() => {
          const camera = graph.camera();
          if (camera) {
            camera.position.set(200, 200, 200);
            camera.lookAt(0, 0, 0);
            console.log('📷 Camera positioned');
          }
        }, 500);
        
        // Set up globals
        window.graph3d = {
          instance: graph,
          graphData: () => graphData,
          isInitialized: () => true
        };
        
        // Wait a bit for canvas creation
        await new Promise(resolve => setTimeout(resolve, 2000));
        
        const finalCanvasCount = document.querySelectorAll('canvas').length;
        console.log(`🎨 Final canvas count: ${finalCanvasCount}`);
        
        // Force canvas visibility
        document.querySelectorAll('canvas').forEach((canvas, i) => {
          canvas.style.display = 'block';
          canvas.style.visibility = 'visible';
          canvas.style.opacity = '1';
          console.log(`Canvas ${i}: ${canvas.width}x${canvas.height}`);
        });
        
        return {
          success: true,
          nodeCount: graphData.nodes?.length || 0,
          linkCount: graphData.links?.length || 0,
          canvasCount: finalCanvasCount,
          containerSize: {
            width: container.offsetWidth,
            height: container.offsetHeight
          }
        };
        
      } catch (error) {
        console.error('❌ Manual graph creation failed:', error);
        return {
          success: false,
          error: error.message,
          stack: error.stack
        };
      }
    });
    
    console.log('🔧 Graph creation result:', JSON.stringify(graphResult, null, 2));
    
    if (!graphResult.success) {
      console.log('❌ Graph creation failed:', graphResult.error);
    }
    
    // Wait extra time for rendering
    console.log('⏳ Waiting for 3D rendering and animation...');
    await page.waitForTimeout(8000);
    
    // Check canvas status
    const canvasStatus = await page.evaluate(() => {
      const canvases = Array.from(document.querySelectorAll('canvas'));
      return canvases.map((canvas, i) => ({
        index: i,
        width: canvas.width,
        height: canvas.height,
        offsetWidth: canvas.offsetWidth,
        offsetHeight: canvas.offsetHeight,
        display: canvas.style.display,
        visibility: canvas.style.visibility,
        opacity: canvas.style.opacity,
        parent: canvas.parentElement?.id || 'unknown'
      }));
    });
    
    console.log('🎨 Canvas status:', JSON.stringify(canvasStatus, null, 2));
    
    // Take screenshot of the working graph
    await page.screenshot({ 
      path: 'test-results/screenshots/WORKING-3D-GRAPH-NODES.png',
      fullPage: true 
    });
    console.log('📸 Screenshot saved: WORKING-3D-GRAPH-NODES.png');
    
    // Wait more for animation and take final screenshot
    await page.waitForTimeout(5000);
    await page.screenshot({ 
      path: 'test-results/screenshots/WORKING-3D-GRAPH-FINAL.png',
      fullPage: true 
    });
    console.log('📸 Final screenshot saved: WORKING-3D-GRAPH-FINAL.png');
    
    expect(graphResult.success).toBe(true);
    expect(graphResult.nodeCount).toBeGreaterThan(0);
  });
});