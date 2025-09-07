/**
 * Page Object Model for Knowledge Network Navigator Main Interface
 * 
 * Encapsulates interactions with the Flask web demo interface.
 * Provides methods for testing statistics display and user interactions.
 */
import { Page, Locator, expect } from '@playwright/test';

export interface StatisticsData {
  totalMessages: number;
  participants: number;
  accuracy: number;
  sampleMessagesCount: number;
}

export interface MessageData {
  author: string;
  timestamp: string;
  content: string;
}

export class MainPage {
  readonly page: Page;
  
  // Locators for main interface elements
  readonly pageTitle: Locator;
  readonly container: Locator;
  readonly statsGrid: Locator;
  readonly errorMessage: Locator;
  
  // Statistics card locators
  readonly totalMessagesCard: Locator;
  readonly participantsCard: Locator;
  readonly accuracyCard: Locator;
  
  // Sample messages section
  readonly messagesSection: Locator;
  readonly messagesContainer: Locator;
  readonly messageElements: Locator;
  
  constructor(page: Page) {
    this.page = page;
    
    // Main page elements
    this.pageTitle = page.locator('title');
    this.container = page.locator('.container');
    this.statsGrid = page.locator('.stats-grid');
    this.errorMessage = page.locator('.error');
    
    // Statistics cards
    this.totalMessagesCard = page.locator('.stat-card').nth(0);
    this.participantsCard = page.locator('.stat-card').nth(1);
    this.accuracyCard = page.locator('.stat-card').nth(2);
    
    // Messages section
    this.messagesSection = page.locator('.messages');
    this.messagesContainer = page.locator('.messages');
    this.messageElements = page.locator('.message');
  }
  
  /**
   * Navigate to the main page
   */
  async goto() {
    await this.page.goto('/', { waitUntil: 'networkidle' });
    await this.waitForPageLoad();
  }
  
  /**
   * Wait for the page to fully load
   */
  async waitForPageLoad() {
    await expect(this.container).toBeVisible();
    // Wait for either stats grid or error message to be visible
    await Promise.race([
      expect(this.statsGrid).toBeVisible(),
      expect(this.errorMessage).toBeVisible()
    ]);
  }
  
  /**
   * Check if page has error
   */
  async hasError(): Promise<boolean> {
    return await this.errorMessage.isVisible();
  }
  
  /**
   * Get error message text
   */
  async getErrorMessage(): Promise<string | null> {
    if (await this.hasError()) {
      return await this.errorMessage.textContent();
    }
    return null;
  }
  
  /**
   * Extract statistics data from the page
   */
  async getStatistics(): Promise<StatisticsData> {
    // Wait for statistics to load
    await expect(this.statsGrid).toBeVisible();
    
    // Extract total messages
    const totalMessagesText = await this.totalMessagesCard
      .locator('.stat-number')
      .textContent();
    const totalMessages = parseInt(totalMessagesText?.replace(/,/g, '') || '0');
    
    // Extract participants
    const participantsText = await this.participantsCard
      .locator('.stat-number')
      .textContent();
    const participants = parseInt(participantsText || '0');
    
    // Extract accuracy
    const accuracyText = await this.accuracyCard
      .locator('.stat-number')
      .textContent();
    const accuracy = parseFloat(accuracyText?.replace('%', '') || '0');
    
    // Count sample messages
    const sampleMessagesCount = await this.messageElements.count();
    
    return {
      totalMessages,
      participants,
      accuracy,
      sampleMessagesCount
    };
  }
  
  /**
   * Get sample messages data
   */
  async getSampleMessages(): Promise<MessageData[]> {
    await expect(this.messagesSection).toBeVisible();
    
    const messageCount = await this.messageElements.count();
    const messages: MessageData[] = [];
    
    for (let i = 0; i < messageCount; i++) {
      const messageElement = this.messageElements.nth(i);
      
      const author = await messageElement
        .locator('.message-author')
        .textContent() || '';
      
      const timestamp = await messageElement
        .locator('.message-time')
        .textContent() || '';
      
      const content = await messageElement
        .locator('.message-content')
        .textContent() || '';
      
      messages.push({ author, timestamp, content });
    }
    
    return messages;
  }
  
  /**
   * Verify page title
   */
  async verifyTitle(expectedTitle: string) {
    await expect(this.page).toHaveTitle(expectedTitle);
  }
  
  /**
   * Take screenshot of the main interface
   */
  async takeScreenshot(name: string) {
    await this.page.screenshot({
      path: `test-results/${name}.png`,
      fullPage: true
    });
  }
  
  /**
   * Verify statistics values are reasonable
   */
  async validateStatistics() {
    const stats = await this.getStatistics();
    
    // Basic validation
    expect(stats.totalMessages).toBeGreaterThan(0);
    expect(stats.participants).toBeGreaterThan(0);
    expect(stats.accuracy).toBeGreaterThanOrEqual(0);
    expect(stats.accuracy).toBeLessThanOrEqual(100);
    expect(stats.sampleMessagesCount).toBeGreaterThanOrEqual(0);
    
    return stats;
  }
  
  /**
   * Verify responsive design for mobile
   */
  async verifyMobileLayout() {
    const viewport = this.page.viewportSize();
    if (viewport && viewport.width < 768) {
      // Mobile-specific assertions
      await expect(this.statsGrid).toBeVisible();
      await expect(this.messagesSection).toBeVisible();
    }
  }
}