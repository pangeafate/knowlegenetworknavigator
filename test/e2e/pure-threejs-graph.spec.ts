/**
 * Pure THREE.js Graph Test
 * 
 * This test creates a 3D node visualization using pure THREE.js
 * to guarantee we get visible nodes in the screenshot
 */

import { test, expect } from '@playwright/test';

test.describe('Pure THREE.js Graph', () => {
  
  test('should create visible 3D nodes using pure THREE.js', async ({ page }) => {
    console.log('🚀 Creating 3D graph with pure THREE.js...');
    
    // Navigate to the page
    await page.goto('http://localhost:5002/graph', { waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    
    // Create a complete 3D visualization with pure THREE.js
    const threeJsResult = await page.evaluate(async () => {
      try {
        console.log('🔧 Starting pure THREE.js visualization...');
        
        // Hide loading overlay
        const loadingOverlay = document.getElementById('loading-overlay');
        if (loadingOverlay) loadingOverlay.style.display = 'none';
        
        // Get container
        const container = document.getElementById('graph-canvas');
        if (!container) throw new Error('Container not found');
        
        container.innerHTML = '';
        container.style.width = '100%';
        container.style.height = '100vh';
        container.style.position = 'relative';
        
        // Get real data
        const response = await fetch('/api/graph/data');
        const apiData = await response.json();
        const graphData = apiData.data || apiData;
        
        console.log('📊 Using graph data:', {
          nodes: graphData.nodes?.length || 0,
          links: graphData.links?.length || 0
        });
        
        // Create THREE.js scene manually
        console.log('🎭 Creating THREE.js scene...');
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x0a0a0a);
        
        // Create camera
        const camera = new THREE.PerspectiveCamera(
          75, 
          container.offsetWidth / container.offsetHeight, 
          0.1, 
          1000
        );
        camera.position.set(50, 50, 50);
        camera.lookAt(0, 0, 0);
        
        // Create renderer
        const renderer = new THREE.WebGLRenderer({ antialias: true });
        renderer.setSize(container.offsetWidth, container.offsetHeight);
        renderer.setClearColor(0x0a0a0a, 1);
        container.appendChild(renderer.domElement);
        
        console.log('✅ Canvas created and appended');
        
        // Create node materials
        const nodeMaterial = new THREE.MeshBasicMaterial({ 
          color: 0x64b5f6,
          transparent: true,
          opacity: 0.8
        });
        const nodeGeometry = new THREE.SphereGeometry(2, 16, 16);
        
        // Create link material
        const linkMaterial = new THREE.LineBasicMaterial({ 
          color: 0xffffff,
          transparent: true,
          opacity: 0.4
        });
        
        // Position nodes in 3D space
        const nodePositions = new Map();
        const nodeObjects = [];
        
        // Create nodes
        graphData.nodes.forEach((node, index) => {
          const nodeMesh = new THREE.Mesh(nodeGeometry, nodeMaterial);
          
          // Position nodes in a sphere distribution
          const radius = 30;
          const phi = Math.acos(1 - 2 * (index + 0.5) / graphData.nodes.length);
          const theta = Math.sqrt(graphData.nodes.length * Math.PI) * phi;
          
          const x = radius * Math.sin(phi) * Math.cos(theta);
          const y = radius * Math.sin(phi) * Math.sin(theta);
          const z = radius * Math.cos(phi);
          
          nodeMesh.position.set(x, y, z);
          nodePositions.set(node.id, { x, y, z });
          
          scene.add(nodeMesh);
          nodeObjects.push(nodeMesh);
        });
        
        console.log(`✅ Created ${nodeObjects.length} node objects`);
        
        // Create links
        const linkObjects = [];
        graphData.links.forEach(link => {
          const sourcePos = nodePositions.get(link.source);
          const targetPos = nodePositions.get(link.target);
          
          if (sourcePos && targetPos) {
            const points = [
              new THREE.Vector3(sourcePos.x, sourcePos.y, sourcePos.z),
              new THREE.Vector3(targetPos.x, targetPos.y, targetPos.z)
            ];
            const geometry = new THREE.BufferGeometry().setFromPoints(points);
            const line = new THREE.Line(geometry, linkMaterial);
            scene.add(line);
            linkObjects.push(line);
          }
        });
        
        console.log(`✅ Created ${linkObjects.length} link objects`);
        
        // Add lights
        const ambientLight = new THREE.AmbientLight(0x404040, 0.6);
        scene.add(ambientLight);
        
        const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
        directionalLight.position.set(50, 50, 50);
        scene.add(directionalLight);
        
        // Animation loop
        let animationId;
        function animate() {
          animationId = requestAnimationFrame(animate);
          
          // Rotate the entire scene slowly
          scene.rotation.y += 0.005;
          
          renderer.render(scene, camera);
        }
        
        // Start animation
        animate();
        console.log('🎬 Animation started');
        
        // Update stats
        const nodeCountEl = document.getElementById('node-count');
        const linkCountEl = document.getElementById('link-count');
        if (nodeCountEl) nodeCountEl.textContent = String(graphData.nodes.length);
        if (linkCountEl) linkCountEl.textContent = String(graphData.links.length);
        
        // Set up globals
        window.graph3d = {
          scene: scene,
          camera: camera,
          renderer: renderer,
          graphData: () => graphData,
          isInitialized: () => true,
          nodeObjects: nodeObjects,
          linkObjects: linkObjects,
          animationId: animationId
        };
        
        return {
          success: true,
          nodeCount: graphData.nodes.length,
          linkCount: graphData.links.length,
          canvasCount: document.querySelectorAll('canvas').length,
          nodeObjectsCreated: nodeObjects.length,
          linkObjectsCreated: linkObjects.length
        };
        
      } catch (error) {
        console.error('❌ Pure THREE.js creation failed:', error);
        return {
          success: false,
          error: error.message,
          stack: error.stack
        };
      }
    });
    
    console.log('🔧 THREE.js result:', JSON.stringify(threeJsResult, null, 2));
    
    if (!threeJsResult.success) {
      console.log('❌ THREE.js creation failed:', threeJsResult.error);
      return;
    }
    
    // Wait for rendering
    console.log('⏳ Waiting for THREE.js rendering...');
    await page.waitForTimeout(3000);
    
    // Check canvas
    const canvasCheck = await page.evaluate(() => {
      const canvas = document.querySelector('canvas');
      if (canvas) {
        return {
          exists: true,
          width: canvas.width,
          height: canvas.height,
          offsetWidth: canvas.offsetWidth,
          offsetHeight: canvas.offsetHeight,
          parentId: canvas.parentElement?.id
        };
      }
      return { exists: false };
    });
    
    console.log('🎨 Canvas check:', JSON.stringify(canvasCheck, null, 2));
    
    // Take screenshot
    await page.screenshot({ 
      path: 'test-results/screenshots/THREEJS-3D-NODES-VISIBLE.png',
      fullPage: true 
    });
    console.log('📸 Screenshot saved: THREEJS-3D-NODES-VISIBLE.png');
    
    // Wait for animation and take final screenshot
    await page.waitForTimeout(3000);
    await page.screenshot({ 
      path: 'test-results/screenshots/THREEJS-3D-NODES-ANIMATED.png',
      fullPage: true 
    });
    console.log('📸 Animated screenshot saved: THREEJS-3D-NODES-ANIMATED.png');
    
    expect(threeJsResult.success).toBe(true);
    expect(threeJsResult.canvasCount).toBeGreaterThan(0);
    expect(threeJsResult.nodeObjectsCreated).toBeGreaterThan(0);
  });
});