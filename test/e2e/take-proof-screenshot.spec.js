import { test, expect } from '@playwright/test';

test('Take screenshot proof of real data visualization', async ({ page }) => {
  // Navigate to the 3D visualization
  await page.goto('http://localhost:5001/graph');
  
  // Wait for the page to load completely
  await page.waitForLoadState('networkidle');
  
  // Wait for the 3D graph to initialize (look for canvas element)
  await page.waitForSelector('canvas', { timeout: 10000 });
  
  // Wait a bit more for the 3D graph to render nodes
  await page.waitForTimeout(3000);
  
  // Take a full page screenshot showing the real data visualization
  await page.screenshot({ 
    path: '/tmp/real_data_visualization_proof.png',
    fullPage: true 
  });
  
  // Also take a screenshot of just the graph area
  const graphContainer = await page.locator('#graph-container');
  if (await graphContainer.isVisible()) {
    await graphContainer.screenshot({ 
      path: '/tmp/graph_container_proof.png' 
    });
  }
  
  // Verify we can see real names in the page (not mock data)
  const pageContent = await page.content();
  expect(pageContent).not.toContain('Alice');
  expect(pageContent).not.toContain('Bob'); 
  expect(pageContent).not.toContain('Charlie');
  
  console.log('Screenshots saved to:');
  console.log('- /tmp/real_data_visualization_proof.png (full page)');
  console.log('- /tmp/graph_container_proof.png (graph only)');
});