import { chromium } from 'playwright';

async function captureScreenshots() {
    console.log('Starting screenshot capture...');
    
    const browser = await chromium.launch({ 
        headless: false,
        slowMo: 1000 
    });
    
    try {
        const page = await browser.newPage();
        
        // Enable console logging
        page.on('console', msg => console.log('PAGE LOG:', msg.text()));
        
        console.log('Navigating to graph...');
        await page.goto('http://localhost:5001/graph');
        
        // Wait for basic page load
        await page.waitForSelector('#graph-container', { timeout: 10000 });
        console.log('Graph container found');
        
        // Wait for loading to disappear
        await page.waitForSelector('#loading-overlay', { state: 'hidden', timeout: 15000 });
        console.log('Loading overlay hidden');
        
        // Wait for graph data to load
        await page.waitForFunction(() => {
            return window.graph3d && window.graph3d.scene && window.graph3d.renderer;
        }, { timeout: 15000 });
        console.log('3D scene objects available');
        
        // Additional wait for full rendering
        await page.waitForTimeout(3000);
        
        // Capture main screenshot
        console.log('Capturing main screenshot...');
        await page.screenshot({ 
            path: 'graph_rendering_proof.png', 
            fullPage: true 
        });
        
        // Check node count
        const nodeCount = await page.textContent('#node-count');
        const linkCount = await page.textContent('#link-count');
        console.log(`Graph stats - Nodes: ${nodeCount}, Links: ${linkCount}`);
        
        // Capture close-up of graph canvas
        console.log('Capturing canvas close-up...');
        await page.locator('#graph-canvas').screenshot({ 
            path: 'graph_canvas_detail.png' 
        });
        
        console.log('Screenshots captured successfully!');
        console.log('Files saved: graph_rendering_proof.png, graph_canvas_detail.png');
        
    } catch (error) {
        console.error('Screenshot capture error:', error);
    } finally {
        await browser.close();
    }
}

captureScreenshots().catch(console.error);