/**
 * Database Explorer Page Object Model
 * 
 * Page object for interacting with the database explorer interface at /database.
 * Provides methods to verify real Neo4j data vs mock data patterns.
 * 
 * Follows GL-TDD requirements with semantic locators and clear abstractions.
 * File size limit: 150 lines (GL-RDD requirement)
 */

import { Page, Locator, expect } from '@playwright/test';

export class DatabaseExplorerPage {
  private page: Page;
  
  // Locators for common elements
  private searchInput: Locator;
  private pagination: Locator;
  private statsSection: Locator;
  private dataTable: Locator;
  private messagesSection: Locator;

  constructor(page: Page) {
    this.page = page;
    this.initializeLocators();
  }

  private initializeLocators() {
    // Search functionality
    this.searchInput = this.page.getByRole('textbox', { name: /search/i })
      .or(this.page.getByPlaceholder(/search/i))
      .or(this.page.locator('input[type="search"]'));

    // Pagination controls
    this.pagination = this.page.locator('[role="navigation"]')
      .or(this.page.locator('.pagination'))
      .or(this.page.getByRole('button', { name: /next|previous|page/i }));

    // Statistics section
    this.statsSection = this.page.getByText(/statistic|count|total/i)
      .or(this.page.locator('.stats'))
      .or(this.page.locator('[data-testid*="stats"]'));

    // Data display areas
    this.dataTable = this.page.getByRole('table')
      .or(this.page.locator('.data-table'))
      .or(this.page.locator('[data-testid*="table"]'));

    // Messages section
    this.messagesSection = this.page.getByText(/message/i)
      .or(this.page.locator('.messages'))
      .or(this.page.locator('[data-testid*="message"]'));
  }

  async goto(path = '/database') {
    await this.page.goto(`http://localhost:5001${path}`);
    await this.page.waitForLoadState('networkidle');
  }

  async waitForDataLoad(timeoutMs = 5000) {
    // Wait for any loading indicators to disappear
    const loadingIndicator = this.page.getByText(/loading|wait/i).first();
    await loadingIndicator.waitFor({ state: 'hidden', timeout: timeoutMs }).catch(() => {
      // Loading indicator might not exist, continue
    });
    
    // Additional wait for network activity to settle
    await this.page.waitForLoadState('networkidle');
  }

  async verifyNoMockPatterns(mockPatterns: string[]): Promise<void> {
    for (const pattern of mockPatterns) {
      const elements = this.page.getByText(pattern, { exact: false });
      await expect(elements).toHaveCount(0);
    }
  }

  async verifyRealNamesPresent(realNames: string[]): Promise<number> {
    let foundCount = 0;
    for (const name of realNames) {
      const elements = this.page.getByText(name, { exact: false });
      const count = await elements.count();
      if (count > 0) {
        foundCount++;
      }
    }
    return foundCount;
  }

  async searchFor(query: string): Promise<void> {
    if (await this.searchInput.count() > 0) {
      await this.searchInput.fill(query);
      await this.page.keyboard.press('Enter');
      await this.waitForDataLoad(2000);
    } else {
      throw new Error('Search input not found on page');
    }
  }

  async clearSearch(): Promise<void> {
    if (await this.searchInput.count() > 0) {
      await this.searchInput.clear();
      await this.waitForDataLoad(2000);
    }
  }

  async clickNextPage(): Promise<boolean> {
    const nextButton = this.page.getByRole('button', { name: /next|>|→/i });
    if (await nextButton.count() > 0) {
      await nextButton.click();
      await this.waitForDataLoad();
      return true;
    }
    return false;
  }

  async clickPreviousPage(): Promise<boolean> {
    const prevButton = this.page.getByRole('button', { name: /previous|<|←/i });
    if (await prevButton.count() > 0) {
      await prevButton.click();
      await this.waitForDataLoad();
      return true;
    }
    return false;
  }

  async getVisiblePersonCount(): Promise<number> {
    // Try different selectors for person/user data
    const personElements = this.page.getByText(/person|user|name/i);
    return await personElements.count();
  }

  async getVisibleMessageCount(): Promise<number> {
    // Try different selectors for message data
    const messageElements = this.page.getByText(/message|content|conversation/i);
    return await messageElements.count();
  }

  async getStatisticsText(): Promise<string> {
    if (await this.statsSection.count() > 0) {
      return await this.statsSection.first().textContent() || '';
    }
    return '';
  }

  async navigateToMessages(): Promise<void> {
    if (await this.messagesSection.count() > 0) {
      await this.messagesSection.first().click();
      await this.waitForDataLoad();
    }
  }

  async takeScreenshot(filename: string): Promise<void> {
    await this.page.screenshot({
      path: `test-results/database-explorer/${filename}`,
      fullPage: true
    });
  }

  async getPageTitle(): Promise<string> {
    return await this.page.title();
  }

  async isDataEmpty(): Promise<boolean> {
    // Check for common "no data" indicators
    const emptyIndicators = [
      this.page.getByText(/no data|empty|0 items/i),
      this.page.getByText(/nothing to show/i),
      this.page.locator('.empty-state')
    ];

    for (const indicator of emptyIndicators) {
      if (await indicator.count() > 0) {
        return true;
      }
    }

    return false;
  }

  async verifyDatabaseConnection(): Promise<boolean> {
    // Check if page loads without connection errors
    const errorMessages = this.page.getByText(/connection error|database unavailable|cannot connect/i);
    return await errorMessages.count() === 0;
  }

  async getVisibleTextContent(): Promise<string> {
    // Get all visible text on the page for pattern analysis
    const bodyText = await this.page.locator('body').textContent();
    return bodyText || '';
  }
}

/**
 * Usage example:
 * 
 * const dbExplorer = new DatabaseExplorerPage(page);
 * await dbExplorer.goto();
 * await dbExplorer.waitForDataLoad();
 * await dbExplorer.verifyNoMockPatterns(['Person 1', 'Mock message']);
 * const realNamesCount = await dbExplorer.verifyRealNamesPresent(['Sergey Podolskiy']);
 * await dbExplorer.takeScreenshot('real-data-verification.png');
 */