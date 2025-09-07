/**
 * Data Completeness Verification Tests
 * 
 * Comprehensive visual testing to verify complete dataset import and visualization
 * in the 3D knowledge network. Tests data integrity from database through visualization.
 * 
 * Part of SP_024: Full Message Import and Visual Testing
 * Following GL-TDD requirements with Page Object Model pattern.
 * 
 * Test Coverage:
 * - Database completeness verification
 * - 3D visualization node rendering
 * - Cross-browser compatibility
 * - API endpoint data integrity
 * - Visual regression testing
 * 
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { test, expect, Page } from '@playwright/test';
import { GraphPage } from '../pages/graph-page';

// Test configuration
const BASE_URL = 'http://localhost:5001';
const EXPECTED_PERSONS = 115;
const EXPECTED_MESSAGES = 10; // Current sample, will be 1478 when fully imported
const EXPECTED_RELATIONSHIPS = 12;

test.describe('Data Completeness Verification', () => {
  let graphPage: GraphPage;

  test.beforeEach(async ({ page }) => {
    graphPage = new GraphPage(page);
  });

  test('should verify database contains expected data counts', async ({ request }) => {
    test.info().annotations.push({
      type: 'requirement',
      description: 'Verify database completeness before UI testing'
    });

    // Test person count via API
    const personsResponse = await request.get(`${BASE_URL}/api/graph/persons`);
    expect(personsResponse.ok()).toBeTruthy();
    const personsData = await personsResponse.json();
    
    expect(personsData).toHaveProperty('count');
    expect(personsData.count).toBeGreaterThanOrEqual(EXPECTED_PERSONS);

    // Test message count via API  
    const messagesResponse = await request.get(`${BASE_URL}/api/graph/messages`);
    expect(messagesResponse.ok()).toBeTruthy();
    const messagesData = await messagesResponse.json();
    
    expect(messagesData).toHaveProperty('count');
    expect(messagesData.count).toBeGreaterThanOrEqual(EXPECTED_MESSAGES);

    console.log(`✅ Database verification: ${personsData.count} persons, ${messagesData.count} messages`);
  });

  test('should display complete dataset in 3D visualization', async ({ page }) => {
    test.info().annotations.push({
      type: 'visual',
      description: 'Verify all imported nodes are visible in 3D graph'
    });

    // Navigate to graph visualization
    await graphPage.goto('/graph');
    
    // Wait for initialization and take screenshot of initial load
    await graphPage.waitForInitialization();
    await page.screenshot({ 
      path: 'test-results/data-completeness/initial-load.png',
      fullPage: true 
    });

    // Verify WebGL is supported
    const webglSupported = await graphPage.isWebGLSupported();
    expect(webglSupported).toBe(true);

    // Verify node counts are displayed and match expectations
    const nodeCount = await graphPage.getNodeCount();
    const linkCount = await graphPage.getLinkCount();
    
    expect(nodeCount).toBeGreaterThanOrEqual(EXPECTED_PERSONS + EXPECTED_MESSAGES);
    expect(linkCount).toBeGreaterThanOrEqual(EXPECTED_RELATIONSHIPS);

    // Take screenshot with node counts visible
    await page.screenshot({ 
      path: 'test-results/data-completeness/node-count-verification.png',
      fullPage: true 
    });

    console.log(`✅ 3D Visualization: ${nodeCount} nodes, ${linkCount} relationships`);
  });

  test('should handle zoom operations without losing nodes', async ({ page }) => {
    test.info().annotations.push({
      type: 'interaction',
      description: 'Verify node visibility across different zoom levels'
    });

    await graphPage.goto('/graph');
    await graphPage.waitForInitialization();

    // Initial state
    const initialNodeCount = await graphPage.getNodeCount();
    await page.screenshot({ 
      path: 'test-results/data-completeness/zoom-initial.png' 
    });

    // Test zoom out (simulate mouse wheel or zoom controls)
    await page.mouse.move(400, 300); // Center of typical viewport
    for (let i = 0; i < 3; i++) {
      await page.mouse.wheel(0, -100); // Zoom out
      await page.waitForTimeout(500);
    }
    
    await page.screenshot({ 
      path: 'test-results/data-completeness/zoom-out.png' 
    });

    // Verify nodes are still counted correctly after zoom
    const zoomedOutNodeCount = await graphPage.getNodeCount();
    expect(zoomedOutNodeCount).toBe(initialNodeCount);

    // Test zoom in
    for (let i = 0; i < 6; i++) {
      await page.mouse.wheel(0, 100); // Zoom in
      await page.waitForTimeout(500);
    }
    
    await page.screenshot({ 
      path: 'test-results/data-completeness/zoom-in.png' 
    });

    const zoomedInNodeCount = await graphPage.getNodeCount();
    expect(zoomedInNodeCount).toBe(initialNodeCount);

    console.log(`✅ Zoom test: Node count consistent across zoom levels (${initialNodeCount})`);
  });

  test('should verify API endpoints return complete dataset', async ({ request }) => {
    test.info().annotations.push({
      type: 'api',
      description: 'Verify API data completeness and structure'
    });

    // Test /api/graph/data endpoint
    const graphDataResponse = await request.get(`${BASE_URL}/api/graph/data`);
    expect(graphDataResponse.ok()).toBeTruthy();
    
    const graphData = await graphDataResponse.json();
    expect(graphData).toHaveProperty('nodes');
    expect(graphData).toHaveProperty('links');
    
    // Verify node structure and count
    expect(Array.isArray(graphData.nodes)).toBe(true);
    expect(graphData.nodes.length).toBeGreaterThanOrEqual(EXPECTED_PERSONS + EXPECTED_MESSAGES);
    
    // Verify link structure and count  
    expect(Array.isArray(graphData.links)).toBe(true);
    expect(graphData.links.length).toBeGreaterThanOrEqual(EXPECTED_RELATIONSHIPS);

    // Verify node structure contains required fields
    if (graphData.nodes.length > 0) {
      const sampleNode = graphData.nodes[0];
      expect(sampleNode).toHaveProperty('id');
      expect(sampleNode).toHaveProperty('group');
    }

    // Verify link structure contains required fields
    if (graphData.links.length > 0) {
      const sampleLink = graphData.links[0];
      expect(sampleLink).toHaveProperty('source');
      expect(sampleLink).toHaveProperty('target');
    }

    console.log(`✅ API verification: ${graphData.nodes.length} nodes, ${graphData.links.length} links`);
  });

  test('should maintain performance with current dataset', async ({ page }) => {
    test.info().annotations.push({
      type: 'performance',
      description: 'Verify 3D rendering performance with imported dataset'
    });

    await graphPage.goto('/graph');
    
    // Measure load time
    const loadTime = await graphPage.measureLoadTime();
    expect(loadTime).toBeLessThan(5000); // Should load within 5 seconds

    // Monitor FPS for stability
    const avgFPS = await graphPage.monitorFPSForDuration(3000);
    expect(avgFPS).toBeGreaterThan(24); // Should maintain > 24 FPS

    // Take performance screenshot
    await page.screenshot({ 
      path: 'test-results/data-completeness/performance-verification.png' 
    });

    console.log(`✅ Performance: Load time ${loadTime.toFixed(0)}ms, Avg FPS ${avgFPS.toFixed(1)}`);
  });

  test('should support cross-browser visualization', async ({ page, browserName }) => {
    test.info().annotations.push({
      type: 'compatibility',
      description: `Verify data visualization works in ${browserName}`
    });

    await graphPage.goto('/graph');
    await graphPage.waitForInitialization();

    // Get renderer info for debugging
    const rendererInfo = await graphPage.getRendererInfo();
    
    // Take browser-specific screenshot
    await page.screenshot({ 
      path: `test-results/data-completeness/browser-${browserName}.png`,
      fullPage: true 
    });

    // Verify basic functionality works
    const nodeCount = await graphPage.getNodeCount();
    expect(nodeCount).toBeGreaterThan(0);

    console.log(`✅ ${browserName}: ${nodeCount} nodes, Renderer: ${rendererInfo?.renderer || 'Unknown'}`);
  });
});

/**
 * Test execution command:
 * npx playwright test data-completeness-verification.spec.ts --ui
 * 
 * This will run all data completeness tests in UI mode with visual screenshots
 * and detailed reporting of database vs visualization consistency.
 */