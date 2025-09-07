import { test, expect } from '@playwright/test';
import fs from 'fs/promises';
import { join } from 'path';

test.describe('3D Graph Visual Analysis', () => {
  let page;
  let screenshotDir;

  test.beforeAll(async ({ browser }) => {
    page = await browser.newPage();
    
    // Create screenshots directory
    screenshotDir = join(process.cwd(), 'test/visual/screenshots');
    await fs.mkdir(screenshotDir, { recursive: true });
    
    // Setup console logging
    page.on('console', msg => {
      console.log(`BROWSER LOG [${msg.type()}]:`, msg.text());
    });
    
    // Setup error logging
    page.on('pageerror', err => {
      console.error('PAGE ERROR:', err.message);
    });
    
    // Setup network monitoring
    page.on('response', response => {
      if (!response.ok()) {
        console.log(`FAILED REQUEST: ${response.status()} ${response.url()}`);
      }
    });
  });

  test('should capture comprehensive visual analysis', async () => {
    console.log('🔍 Starting comprehensive visual analysis of 3D graph...');
    
    // Step 1: Navigate and capture initial state
    console.log('📍 Step 1: Navigating to localhost:5001...');
    await page.goto('http://localhost:5001', { waitUntil: 'networkidle' });
    
    // Take initial screenshot
    await page.screenshot({
      path: join(screenshotDir, '01-initial-load.png'),
      fullPage: true
    });
    console.log('📸 Screenshot saved: 01-initial-load.png');
    
    // Step 2: Wait and capture after 2 seconds
    console.log('📍 Step 2: Waiting 2 seconds for initial rendering...');
    await page.waitForTimeout(2000);
    await page.screenshot({
      path: join(screenshotDir, '02-after-2seconds.png'),
      fullPage: true
    });
    console.log('📸 Screenshot saved: 02-after-2seconds.png');
    
    // Step 3: Navigate to /graph specifically
    console.log('📍 Step 3: Navigating to /graph endpoint...');
    await page.goto('http://localhost:5001/graph', { waitUntil: 'networkidle' });
    await page.screenshot({
      path: join(screenshotDir, '03-graph-endpoint.png'),
      fullPage: true
    });
    console.log('📸 Screenshot saved: 03-graph-endpoint.png');
    
    // Step 4: Wait for Three.js to initialize
    console.log('📍 Step 4: Waiting for Three.js initialization...');
    await page.waitForTimeout(3000);
    await page.screenshot({
      path: join(screenshotDir, '04-after-threejs-init.png'),
      fullPage: true
    });
    console.log('📸 Screenshot saved: 04-after-threejs-init.png');
    
    // Step 5: Check for canvas element and WebGL context
    console.log('📍 Step 5: Analyzing canvas and WebGL context...');
    const canvasExists = await page.$('#three-canvas') !== null;
    console.log(`Canvas element exists: ${canvasExists}`);
    
    if (canvasExists) {
      const webglSupported = await page.evaluate(() => {
        const canvas = document.getElementById('three-canvas');
        if (!canvas) return false;
        
        try {
          const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
          return !!gl;
        } catch (e) {
          return false;
        }
      });
      console.log(`WebGL supported: ${webglSupported}`);
      
      // Get canvas dimensions
      const canvasDimensions = await page.evaluate(() => {
        const canvas = document.getElementById('three-canvas');
        return {
          width: canvas.width,
          height: canvas.height,
          clientWidth: canvas.clientWidth,
          clientHeight: canvas.clientHeight
        };
      });
      console.log('Canvas dimensions:', canvasDimensions);
    }
    
    // Step 6: Check for scene objects
    console.log('📍 Step 6: Checking for 3D scene objects...');
    const sceneAnalysis = await page.evaluate(() => {
      if (typeof window.scene === 'undefined') {
        return { sceneExists: false };
      }
      
      return {
        sceneExists: true,
        childrenCount: window.scene.children.length,
        hasNodes: window.scene.children.some(child => 
          child.userData && child.userData.type === 'node'
        ),
        hasEdges: window.scene.children.some(child => 
          child.userData && child.userData.type === 'edge'
        ),
        cameraPosition: window.camera ? {
          x: window.camera.position.x,
          y: window.camera.position.y,
          z: window.camera.position.z
        } : null
      };
    });
    console.log('Scene analysis:', sceneAnalysis);
    
    // Step 7: Capture final state
    console.log('📍 Step 7: Capturing final state after 5 seconds...');
    await page.waitForTimeout(5000);
    await page.screenshot({
      path: join(screenshotDir, '05-final-state.png'),
      fullPage: true
    });
    console.log('📸 Screenshot saved: 05-final-state.png');
    
    // Step 8: Focus on canvas only
    console.log('📍 Step 8: Capturing canvas-only screenshot...');
    if (canvasExists) {
      await page.locator('#three-canvas').screenshot({
        path: join(screenshotDir, '06-canvas-only.png')
      });
      console.log('📸 Screenshot saved: 06-canvas-only.png');
    }
    
    // Step 9: Check network requests
    console.log('📍 Step 9: Analyzing network requests...');
    const responses = [];
    page.on('response', response => {
      responses.push({
        url: response.url(),
        status: response.status(),
        contentType: response.headers()['content-type']
      });
    });
    
    // Trigger a fresh reload to capture network activity
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForTimeout(2000);
    
    console.log('Network responses:', responses.slice(-10)); // Last 10 responses
    
    // Step 10: Console logs analysis
    console.log('📍 Step 10: Checking for JavaScript errors...');
    const consoleLogs = [];
    page.on('console', msg => {
      consoleLogs.push({
        type: msg.type(),
        text: msg.text()
      });
    });
    
    // Step 11: Final comprehensive screenshot
    await page.screenshot({
      path: join(screenshotDir, '07-final-comprehensive.png'),
      fullPage: true
    });
    console.log('📸 Screenshot saved: 07-final-comprehensive.png');
    
    // Generate analysis report
    const report = {
      timestamp: new Date().toISOString(),
      url: 'http://localhost:5001/graph',
      analysis: {
        canvasExists,
        webglSupported: canvasExists ? await page.evaluate(() => {
          const canvas = document.getElementById('three-canvas');
          const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
          return !!gl;
        }) : false,
        sceneAnalysis,
        consoleLogs: consoleLogs.slice(-20), // Last 20 console messages
        networkResponses: responses.slice(-10)
      }
    };
    
    await fs.writeFile(
      join(screenshotDir, 'analysis-report.json'),
      JSON.stringify(report, null, 2)
    );
    console.log('📊 Analysis report saved: analysis-report.json');
    
    console.log('✅ Visual analysis complete! Check the screenshots directory.');
  });
  
  test.afterAll(async () => {
    if (page) {
      await page.close();
    }
  });
});