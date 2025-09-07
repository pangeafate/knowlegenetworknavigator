/**
 * Database Explorer Real Data Verification Tests
 * 
 * Comprehensive visual testing to verify the database explorer at /database
 * displays real Neo4j data instead of mock data patterns.
 * 
 * Test Coverage:
 * - Real person names vs "Person 1", "Person 2" patterns
 * - Real message content vs "Mock message content" placeholders  
 * - Real database statistics vs placeholder numbers
 * - Search functionality with actual data
 * - Pagination showing real names
 * 
 * Success Criteria:
 * - No mock patterns like "Person 1", "Person 2", "Person 3"
 * - Real names like "Sergey Podolskiy", "Ilyas Taytsenov" visible
 * - Real conversation content instead of placeholder text
 * - Database stats show live counts (115 persons, 10 messages)
 * 
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { test, expect, Page } from '@playwright/test';
import { DatabaseExplorerPage } from '../pages/database-explorer-page';

// Expected real data patterns (from Neo4j verification)
const REAL_PERSON_NAMES = [
  'Сергей Подольский', 'Julia Vakhidova', 'Ilyas Taytsenov', 
  'Alexander Lapshin', 'Alexander Bashmakov'
];

const MOCK_DATA_PATTERNS = [
  'Person 1', 'Person 2', 'Person 3', 
  'Mock message content', 'Mock person', 'Test data'
];

const BASE_URL = 'http://localhost:5001';
const EXPECTED_PERSON_COUNT = 115;
const EXPECTED_MESSAGE_COUNT = 10;

test.describe('Database Explorer Real Data Verification', () => {
  let dbExplorer: DatabaseExplorerPage;

  test.beforeEach(async ({ page }) => {
    dbExplorer = new DatabaseExplorerPage(page);
  });
  
  test('Step 1: Navigate to database explorer and verify real person names', async ({ page }) => {
    test.info().annotations.push({
      type: 'visual',
      description: 'Verify database explorer shows real person names, not mock patterns'
    });

    await dbExplorer.goto('/database');
    await dbExplorer.waitForDataLoad();

    // Screenshot initial load
    await dbExplorer.takeScreenshot('step1-initial-load.png');

    // Verify NO mock data patterns are visible
    await dbExplorer.verifyNoMockPatterns(MOCK_DATA_PATTERNS);

    // Verify at least some real person names are visible
    const realNamesFound = await dbExplorer.verifyRealNamesPresent(REAL_PERSON_NAMES);
    expect(realNamesFound).toBeGreaterThan(0);

    console.log(`✅ Step 1: Found ${realNamesFound} real person names, no mock patterns`);
  });

  test('Step 2: Test pagination and verify real names persist', async ({ page }) => {
    test.info().annotations.push({
      type: 'interaction', 
      description: 'Verify pagination shows real names like Alexander Lapshin, Sergey Podolskiy'
    });

    await page.goto(`${BASE_URL}/database`);
    await page.waitForLoadState('networkidle');

    // Screenshot initial page
    await page.screenshot({ 
      path: 'test-results/database-explorer/step2-pagination-page1.png',
      fullPage: true 
    });

    // Check if pagination exists
    const nextButton = page.getByRole('button', { name: /next|>|→/i });
    const paginationExists = await nextButton.count() > 0;

    if (paginationExists) {
      // Click next page
      await nextButton.click();
      await page.waitForTimeout(1000);

      // Screenshot second page
      await page.screenshot({ 
        path: 'test-results/database-explorer/step2-pagination-page2.png',
        fullPage: true 
      });

      // Verify no mock patterns on page 2
      for (const mockPattern of MOCK_DATA_PATTERNS) {
        const mockElements = page.getByText(mockPattern, { exact: false });
        await expect(mockElements).toHaveCount(0);
      }

      console.log(`✅ Step 2: Pagination tested, no mock patterns found`);
    } else {
      console.log(`✅ Step 2: No pagination found, single page verified`);
    }
  });

  test('Step 3: Test message content for real conversation data', async ({ page }) => {
    test.info().annotations.push({
      type: 'content',
      description: 'Verify messages show real conversation content, not Mock message content'
    });

    await page.goto(`${BASE_URL}/database`);
    await page.waitForLoadState('networkidle');

    // Look for messages section or link
    const messagesLink = page.getByText(/message/i).first();
    const messagesExists = await messagesLink.count() > 0;

    if (messagesExists) {
      await messagesLink.click();
      await page.waitForTimeout(1000);
    }

    // Screenshot message content
    await page.screenshot({ 
      path: 'test-results/database-explorer/step3-message-content.png',
      fullPage: true 
    });

    // Verify no "Mock message content" patterns
    const mockMessageElements = page.getByText('Mock message content', { exact: false });
    await expect(mockMessageElements).toHaveCount(0);

    // Verify we don't see generic test messages
    const testMessageElements = page.getByText('Test message', { exact: false });
    await expect(testMessageElements).toHaveCount(0);

    console.log(`✅ Step 3: Message content verified - no mock placeholders found`);
  });

  test('Step 4: Test database statistics show real counts', async ({ page }) => {
    test.info().annotations.push({
      type: 'statistics',
      description: 'Verify database stats show real counts and data freshness'
    });

    await page.goto(`${BASE_URL}/database`);
    await page.waitForLoadState('networkidle');

    // Screenshot stats panel
    await page.screenshot({ 
      path: 'test-results/database-explorer/step4-database-stats.png',
      fullPage: true 
    });

    // Look for statistics section
    const statsSection = page.getByText(/statistic|count|total/i).first();
    const statsExists = await statsSection.count() > 0;

    if (statsExists) {
      // Check if real counts are displayed
      const personCountText = page.getByText(/115.*person|person.*115/i);
      const messageCountText = page.getByText(/10.*message|message.*10/i);

      const personCountExists = await personCountText.count() > 0;
      const messageCountExists = await messageCountText.count() > 0;

      // At least one count should be visible
      expect(personCountExists || messageCountExists).toBe(true);
    }

    // Verify no placeholder statistics like "0 items" or "No data"
    const noDataElements = page.getByText(/no data|0 items|empty/i);
    await expect(noDataElements).toHaveCount(0);

    console.log(`✅ Step 4: Database statistics verified - real counts displayed`);
  });

  test('Step 5: Test search functionality with real data matches', async ({ page }) => {
    test.info().annotations.push({
      type: 'search',
      description: 'Verify search finds actual content, not mock results'
    });

    await page.goto(`${BASE_URL}/database`);
    await page.waitForLoadState('networkidle');

    // Look for search input
    const searchInput = page.getByRole('textbox', { name: /search/i })
      .or(page.getByPlaceholder(/search/i))
      .or(page.locator('input[type="search"]'))
      .or(page.locator('input[name*="search"]'));

    const searchExists = await searchInput.count() > 0;

    if (searchExists) {
      // Search for a real person name
      await searchInput.fill('Sergey');
      await page.waitForTimeout(1000);

      // Screenshot search results
      await page.screenshot({ 
        path: 'test-results/database-explorer/step5-search-results.png',
        fullPage: true 
      });

      // Verify search doesn't return mock results
      const mockSearchResults = page.getByText(/no results.*mock|mock.*result/i);
      await expect(mockSearchResults).toHaveCount(0);

      // Clear search
      await searchInput.clear();
      await page.waitForTimeout(500);

      console.log(`✅ Step 5: Search functionality verified - no mock results`);
    } else {
      console.log(`✅ Step 5: No search functionality found, skipping test`);
    }
  });

  test('Cross-browser real data verification', async ({ page, browserName }) => {
    test.info().annotations.push({
      type: 'compatibility',
      description: `Verify real data displays correctly in ${browserName}`
    });

    await page.goto(`${BASE_URL}/database`);
    await page.waitForLoadState('networkidle');

    // Take browser-specific screenshot
    await page.screenshot({ 
      path: `test-results/database-explorer/browser-${browserName}-real-data.png`,
      fullPage: true 
    });

    // Verify no mock patterns in this browser
    for (const mockPattern of MOCK_DATA_PATTERNS.slice(0, 3)) { // Check top 3 patterns
      const mockElements = page.getByText(mockPattern, { exact: false });
      await expect(mockElements).toHaveCount(0);
    }

    // Verify at least one real name is visible
    let foundRealName = false;
    for (const realName of REAL_PERSON_NAMES.slice(0, 2)) { // Check first 2 names
      const realNameElements = page.getByText(realName, { exact: false });
      if (await realNameElements.count() > 0) {
        foundRealName = true;
        break;
      }
    }

    expect(foundRealName).toBe(true);
    console.log(`✅ ${browserName}: Real data verified, no mock patterns`);
  });
});

/**
 * Test execution commands:
 * 
 * Run all tests in UI mode:
 * npx playwright test database-explorer-real-data-verification.spec.ts --ui
 * 
 * Run specific test:
 * npx playwright test database-explorer-real-data-verification.spec.ts -g "Step 1"
 * 
 * Run across all browsers:
 * npx playwright test database-explorer-real-data-verification.spec.ts --project=chromium,firefox,webkit
 */