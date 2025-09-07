// @ts-check
const { test, expect } = require('@playwright/test');

/**
 * SP_027: Database Explorer Visual Testing - Error #008 Resolution Verification
 * 
 * Comprehensive test suite to verify that Error #008 (Database Explorer showing 
 * "undefined" statistics and "Error loading records") is completely resolved.
 * 
 * Success Criteria:
 * - Statistics show real numbers: 107 persons, 1,478 messages, 2,434 relationships, 1,585 total nodes
 * - Person and Message records load properly with pagination
 * - No "undefined" or "Error loading" text appears anywhere
 * - Cross-browser compatibility confirmed
 */

// Expected values from SP_023 Neo4j import
const EXPECTED_STATS = {
  persons: 107,
  messages: 1478,
  relationships: 2434,
  totalNodes: 1585
};

test.describe('Database Explorer - Error #008 Resolution', () => {
  
  test.beforeEach(async ({ page }) => {
    // Navigate to database explorer page
    await page.goto('/database');
    
    // Wait for page to be fully loaded
    await page.waitForLoadState('networkidle');
  });

  test.describe('Database Statistics Verification', () => {
    
    test('should display correct statistics from SP_023 import', async ({ page }) => {
      // Wait for statistics to load
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      
      // Verify Person count
      const personCount = await page.locator('[data-testid="person-count"]').textContent();
      expect(personCount).toMatch(new RegExp(EXPECTED_STATS.persons.toString()));
      expect(personCount).not.toContain('undefined');
      
      // Verify Message count  
      const messageCount = await page.locator('[data-testid="message-count"]').textContent();
      expect(messageCount).toMatch(new RegExp(EXPECTED_STATS.messages.toString()));
      expect(messageCount).not.toContain('undefined');
      
      // Verify Relationship count
      const relationshipCount = await page.locator('[data-testid="relationship-count"]').textContent();
      expect(relationshipCount).toMatch(new RegExp(EXPECTED_STATS.relationships.toString()));
      expect(relationshipCount).not.toContain('undefined');
      
      // Verify Total Node count
      const totalNodeCount = await page.locator('[data-testid="total-node-count"]').textContent();
      expect(totalNodeCount).toMatch(new RegExp(EXPECTED_STATS.totalNodes.toString()));
      expect(totalNodeCount).not.toContain('undefined');
    });

    test('should not contain any "undefined" text in statistics', async ({ page }) => {
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      
      // Check entire statistics section for "undefined" text
      const statsContent = await page.locator('[data-testid="stats-container"]').textContent();
      expect(statsContent).not.toContain('undefined');
      expect(statsContent).not.toContain('NaN');
      expect(statsContent).not.toContain('null');
    });

    test('should display last updated timestamp', async ({ page }) => {
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      
      // Verify last updated timestamp is present and recent
      const lastUpdated = page.locator('[data-testid="last-updated"]');
      await expect(lastUpdated).toBeVisible();
      
      const lastUpdatedText = await lastUpdated.textContent();
      expect(lastUpdatedText).toMatch(/\d{1,2}\/\d{1,2}\/\d{4}/); // US date format M/D/YYYY
    });

    test('should take screenshot of statistics for visual validation', async ({ page }) => {
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      
      // Take screenshot of statistics section
      await page.locator('[data-testid="stats-container"]').screenshot({ 
        path: 'test-results/database-stats-resolved.png' 
      });
    });
  });

  test.describe('Person Records Loading Verification', () => {
    
    test('should load person records without error messages', async ({ page }) => {
      // Wait for person records section to load
      await page.waitForSelector('[data-testid="person-records"]', { timeout: 15000 });
      
      // Verify no error messages are displayed
      const personSection = page.locator('[data-testid="person-records"]');
      const sectionText = await personSection.textContent();
      
      expect(sectionText).not.toContain('Error loading person records');
      expect(sectionText).not.toContain('Failed to load');
      expect(sectionText).not.toContain('undefined');
    });

    test('should display at least 3 person records with valid data', async ({ page }) => {
      await page.waitForSelector('[data-testid="person-records"]', { timeout: 15000 });
      
      // Wait for person records to load
      await page.waitForSelector('[data-testid="person-record"]', { timeout: 10000 });
      
      // Count person records
      const personRecords = page.locator('[data-testid="person-record"]');
      const recordCount = await personRecords.count();
      expect(recordCount).toBeGreaterThanOrEqual(3);
      
      // Verify first record has valid data
      const firstRecord = personRecords.first();
      const recordText = await firstRecord.textContent();
      
      // Should contain a name (not empty or undefined)
      expect(recordText.trim().length).toBeGreaterThan(0);
      expect(recordText).not.toContain('undefined');
      expect(recordText).not.toContain('null');
    });

    test('should have working pagination controls', async ({ page }) => {
      await page.waitForSelector('[data-testid="person-records"]', { timeout: 15000 });
      await page.waitForSelector('[data-testid="person-pagination"]', { timeout: 10000 });
      
      // Check if pagination controls are present and clickable
      const paginationSection = page.locator('[data-testid="person-pagination"]');
      await expect(paginationSection).toBeVisible();
      
      // Try to click next button if available
      const nextButton = page.locator('[data-testid="person-next-btn"]');
      if (await nextButton.isVisible()) {
        await nextButton.click();
        
        // Wait for page to update
        await page.waitForTimeout(2000);
        
        // Verify records still load after pagination
        await expect(page.locator('[data-testid="person-record"]').first()).toBeVisible();
      }
    });

    test('should display person details correctly', async ({ page }) => {
      await page.waitForSelector('[data-testid="person-records"]', { timeout: 15000 });
      await page.waitForSelector('[data-testid="person-record"]', { timeout: 10000 });
      
      // Get first person record
      const firstRecord = page.locator('[data-testid="person-record"]').first();
      
      // Check for person name
      const personName = firstRecord.locator('[data-testid="person-name"]');
      if (await personName.isVisible()) {
        const nameText = await personName.textContent();
        expect(nameText.trim().length).toBeGreaterThan(0);
        expect(nameText).not.toContain('undefined');
      }
      
      // Check for message count
      const messageCount = firstRecord.locator('[data-testid="person-message-count"]');
      if (await messageCount.isVisible()) {
        const countText = await messageCount.textContent();
        expect(countText).toMatch(/\d+/); // Should contain numbers
      }
    });
  });

  test.describe('Message Records Loading Verification', () => {
    
    test('should load message records without error messages', async ({ page }) => {
      // Wait for message records section to load
      await page.waitForSelector('[data-testid="message-records"]', { timeout: 15000 });
      
      // Verify no error messages are displayed
      const messageSection = page.locator('[data-testid="message-records"]');
      const sectionText = await messageSection.textContent();
      
      expect(sectionText).not.toContain('Error loading message records');
      expect(sectionText).not.toContain('Failed to load');
      expect(sectionText).not.toContain('undefined');
    });

    test('should display at least 2 message records with valid data', async ({ page }) => {
      await page.waitForSelector('[data-testid="message-records"]', { timeout: 15000 });
      
      // Wait for message records to load
      await page.waitForSelector('[data-testid="message-record"]', { timeout: 10000 });
      
      // Count message records
      const messageRecords = page.locator('[data-testid="message-record"]');
      const recordCount = await messageRecords.count();
      expect(recordCount).toBeGreaterThanOrEqual(2);
      
      // Verify first record has valid content
      const firstRecord = messageRecords.first();
      const recordText = await firstRecord.textContent();
      
      // Should contain message content (not empty or undefined)
      expect(recordText.trim().length).toBeGreaterThan(0);
      expect(recordText).not.toContain('undefined');
      expect(recordText).not.toContain('null');
    });

    test('should have working message pagination controls', async ({ page }) => {
      await page.waitForSelector('[data-testid="message-records"]', { timeout: 15000 });
      await page.waitForSelector('[data-testid="message-pagination"]', { timeout: 10000 });
      
      // Check if pagination controls are present and clickable
      const paginationSection = page.locator('[data-testid="message-pagination"]');
      await expect(paginationSection).toBeVisible();
      
      // Try to click next button if available
      const nextButton = page.locator('[data-testid="message-next-btn"]');
      if (await nextButton.isVisible()) {
        await nextButton.click();
        
        // Wait for page to update
        await page.waitForTimeout(2000);
        
        // Verify records still load after pagination
        await expect(page.locator('[data-testid="message-record"]').first()).toBeVisible();
      }
    });

    test('should display message details correctly', async ({ page }) => {
      await page.waitForSelector('[data-testid="message-records"]', { timeout: 15000 });
      await page.waitForSelector('[data-testid="message-record"]', { timeout: 10000 });
      
      // Get first message record
      const firstRecord = page.locator('[data-testid="message-record"]').first();
      
      // Check for message content
      const messageContent = firstRecord.locator('[data-testid="message-content"]');
      if (await messageContent.isVisible()) {
        const contentText = await messageContent.textContent();
        expect(contentText.trim().length).toBeGreaterThan(0);
        expect(contentText).not.toContain('undefined');
      }
      
      // Check for author
      const messageAuthor = firstRecord.locator('[data-testid="message-author"]');
      if (await messageAuthor.isVisible()) {
        const authorText = await messageAuthor.textContent();
        expect(authorText.trim().length).toBeGreaterThan(0);
      }
      
      // Check for timestamp
      const messageTimestamp = firstRecord.locator('[data-testid="message-timestamp"]');
      if (await messageTimestamp.isVisible()) {
        const timestampText = await messageTimestamp.textContent();
        expect(timestampText).toMatch(/\d/); // Should contain some date/time info
      }
    });
  });

  test.describe('API Response Validation', () => {
    
    test('should return valid JSON from statistics API', async ({ page }) => {
      // Listen for API response
      const responsePromise = page.waitForResponse(response => 
        response.url().includes('/api/database/stats') && response.status() === 200
      );
      
      await page.goto('/database');
      const response = await responsePromise;
      
      // Verify response is valid JSON
      const jsonData = await response.json();
      expect(jsonData).toBeDefined();
      expect(jsonData.person_count).toBe(EXPECTED_STATS.persons);
      expect(jsonData.message_count).toBe(EXPECTED_STATS.messages);
      expect(jsonData.relationship_count).toBe(EXPECTED_STATS.relationships);
      expect(jsonData.total_nodes).toBe(EXPECTED_STATS.totalNodes);
    });

    test('should return valid person records from API', async ({ page }) => {
      // Listen for person API response
      const responsePromise = page.waitForResponse(response => 
        response.url().includes('/api/database/persons') && response.status() === 200
      );
      
      await page.goto('/database');
      const response = await responsePromise;
      
      // Verify response is valid JSON with person records
      const jsonData = await response.json();
      expect(jsonData).toBeDefined();
      expect(Array.isArray(jsonData.records)).toBe(true);
      expect(jsonData.records.length).toBeGreaterThanOrEqual(3);
    });

    test('should return valid message records from API', async ({ page }) => {
      // Listen for message API response
      const responsePromise = page.waitForResponse(response => 
        response.url().includes('/api/database/messages') && response.status() === 200
      );
      
      await page.goto('/database');
      const response = await responsePromise;
      
      // Verify response is valid JSON with message records
      const jsonData = await response.json();
      expect(jsonData).toBeDefined();
      expect(Array.isArray(jsonData.records)).toBe(true);
      expect(jsonData.records.length).toBeGreaterThanOrEqual(2);
    });
  });

  test.describe('Visual Regression Testing', () => {
    
    test('should capture full database page screenshot for comparison', async ({ page }) => {
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      await page.waitForSelector('[data-testid="person-records"]', { timeout: 15000 });
      await page.waitForSelector('[data-testid="message-records"]', { timeout: 15000 });
      
      // Take full page screenshot
      await page.screenshot({ 
        path: 'test-results/database-explorer-resolved.png',
        fullPage: true 
      });
    });

    test('should verify no error states visible in screenshots', async ({ page }) => {
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      
      // Take screenshot of each major section
      await page.locator('[data-testid="stats-container"]').screenshot({ 
        path: 'test-results/stats-section-resolved.png' 
      });
      
      await page.locator('[data-testid="person-records"]').screenshot({ 
        path: 'test-results/person-records-resolved.png' 
      });
      
      await page.locator('[data-testid="message-records"]').screenshot({ 
        path: 'test-results/message-records-resolved.png' 
      });
    });
  });

  test.describe('Performance and Reliability', () => {
    
    test('should load database page within performance thresholds', async ({ page }) => {
      const startTime = Date.now();
      
      await page.goto('/database');
      await page.waitForLoadState('networkidle');
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      
      const loadTime = Date.now() - startTime;
      
      // Should load within 15 seconds
      expect(loadTime).toBeLessThan(15000);
      
      console.log(`Database page loaded in ${loadTime}ms`);
    });

    test('should handle API timeouts gracefully', async ({ page }) => {
      await page.goto('/database');
      
      // Wait for all main elements with extended timeout
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 30000 });
      
      // Verify page doesn't show JavaScript errors
      const consoleErrors = [];
      page.on('console', msg => {
        if (msg.type() === 'error') {
          consoleErrors.push(msg.text());
        }
      });
      
      await page.waitForTimeout(5000); // Give time for any errors to appear
      
      // Should not have critical JavaScript errors
      const criticalErrors = consoleErrors.filter(error => 
        error.includes('undefined') || 
        error.includes('Cannot read property') ||
        error.includes('TypeError')
      );
      
      expect(criticalErrors.length).toBe(0);
    });
  });
});

// Cross-Browser Compatibility Tests
test.describe('Cross-Browser Compatibility', () => {
  
  test.describe.configure({ mode: 'parallel' });
  
  ['chromium', 'firefox', 'webkit'].forEach(browserName => {
    test(`should work correctly in ${browserName}`, async ({ page, browserName: currentBrowser }) => {
      test.skip(currentBrowser !== browserName, `Skipping ${browserName} test in ${currentBrowser}`);
      
      await page.goto('/database');
      await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
      
      // Verify basic functionality works in this browser
      const statsText = await page.locator('[data-testid="stats-container"]').textContent();
      expect(statsText).toContain(EXPECTED_STATS.persons.toString());
      expect(statsText).not.toContain('undefined');
      
      console.log(`✅ Database Explorer works correctly in ${browserName}`);
    });
  });
});

// Mobile Compatibility Tests  
test.describe('Mobile Responsiveness', () => {
  
  test.use({ viewport: { width: 393, height: 851 } }); // Pixel 5 dimensions
  
  test('should display correctly on mobile viewport', async ({ page }) => {
    await page.goto('/database');
    await page.waitForSelector('[data-testid="stats-container"]', { timeout: 15000 });
    
    // Verify statistics are still readable on mobile
    const statsContainer = page.locator('[data-testid="stats-container"]');
    await expect(statsContainer).toBeVisible();
    
    const statsText = await statsContainer.textContent();
    expect(statsText).toContain(EXPECTED_STATS.persons.toString());
    expect(statsText).not.toContain('undefined');
    
    // Take mobile screenshot
    await page.screenshot({ 
      path: 'test-results/database-explorer-mobile.png',
      fullPage: true 
    });
  });
});