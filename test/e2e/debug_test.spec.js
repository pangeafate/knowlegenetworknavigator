import { test, expect } from '@playwright/test';

test('debug - check page loading and JavaScript errors', async ({ page }) => {
  const errors = [];
  const consoleMessages = [];

  // Capture JavaScript errors
  page.on('pageerror', (error) => {
    errors.push(error.toString());
  });

  // Capture console messages
  page.on('console', (msg) => {
    consoleMessages.push(`${msg.type()}: ${msg.text()}`);
  });

  // Navigate to the page
  await page.goto('/');
  
  // Wait for the redirect
  await page.waitForURL('**/graph');
  
  // Wait a bit for JavaScript to load
  await page.waitForTimeout(5000);

  // Check for JavaScript errors
  console.log('JavaScript errors:', errors);
  console.log('Console messages:', consoleMessages);

  // Check what global objects exist
  const windowObjects = await page.evaluate(() => {
    return {
      hasForceGraph3D: typeof ForceGraph3D !== 'undefined',
      hasGraph3d: typeof window.graph3d !== 'undefined',
      hasApp: typeof window.app !== 'undefined',
      hasGraphManager: typeof window.graphManager !== 'undefined',
      canvasExists: !!document.querySelector('canvas'),
      errorMessages: document.getElementById('error-message')?.style.display === 'block'
    };
  });

  console.log('Window objects:', windowObjects);

  // Check if there are any error messages displayed
  const errorMessage = await page.locator('#error-message').textContent();
  console.log('Error message:', errorMessage);

  expect(errors).toHaveLength(0);
});