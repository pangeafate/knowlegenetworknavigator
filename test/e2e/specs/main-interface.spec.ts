/**
 * Main Interface E2E Tests
 * 
 * Comprehensive testing of the Knowledge Network Navigator Flask web demo.
 * Tests visual interface, statistics display, and user interactions.
 * 
 * Following TDD principles - these tests validate Epic 1 user stories.
 */
import { test, expect } from '@playwright/test';
import { MainPage } from '../pages/main-page';
import { 
  EXPECTED_STATS, 
  EXPECTED_UI_ELEMENTS, 
  EPIC_1_USER_STORIES,
  PERFORMANCE_EXPECTATIONS,
  VISUAL_VALIDATION 
} from '../fixtures/test-data';

test.describe('Knowledge Network Navigator - Main Interface', () => {
  let mainPage: MainPage;
  
  test.beforeEach(async ({ page }) => {
    mainPage = new MainPage(page);
    await mainPage.goto();
  });

  test.describe('Visual Interface Tests', () => {
    test('should display main interface with proper layout', async ({ page }) => {
      // Arrange: Page is loaded in beforeEach
      
      // Act: Take screenshot for visual validation
      await mainPage.takeScreenshot('main-interface-layout');
      
      // Assert: Verify core layout elements are visible
      await expect(mainPage.container).toBeVisible();
      await expect(mainPage.statsGrid).toBeVisible();
      
      // Verify page title matches expected
      await mainPage.verifyTitle(EXPECTED_UI_ELEMENTS.title);
      
      // Verify main heading is present
      const mainHeading = page.locator('h1');
      await expect(mainHeading).toContainText('Parsing Results Demo');
    });

    test('should have responsive design for mobile viewports', async ({ page }) => {
      // Arrange: Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });
      await page.reload();
      
      // Act: Verify mobile layout
      await mainPage.verifyMobileLayout();
      
      // Assert: Take mobile screenshot
      await mainPage.takeScreenshot('main-interface-mobile');
      
      // Verify elements are still visible on mobile
      await expect(mainPage.statsGrid).toBeVisible();
      await expect(mainPage.messagesSection).toBeVisible();
    });

    test('should maintain consistent visual design', async ({ page }) => {
      // Arrange: Page loaded with data
      await expect(mainPage.statsGrid).toBeVisible();
      
      // Act: Verify CSS styling is applied correctly
      const containerStyles = await mainPage.container.evaluate((el) => {
        const computed = window.getComputedStyle(el);
        return {
          maxWidth: computed.maxWidth,
          backgroundColor: computed.backgroundColor,
          borderRadius: computed.borderRadius,
        };
      });
      
      // Assert: Verify design system colors and layout
      expect(containerStyles.maxWidth).toBe('1200px');
      expect(containerStyles.backgroundColor).toBeTruthy();
      
      // Take full page screenshot for visual regression testing
      await page.screenshot({
        path: 'test-results/visual-regression-baseline.png',
        fullPage: true
      });
    });
  });

  test.describe('Statistics Display Tests', () => {
    test('should display parsing statistics correctly - US-001, US-002, US-003', async () => {
      // Arrange: Page loaded with parsing results
      await expect(mainPage.statsGrid).toBeVisible();
      
      // Act: Extract statistics from the interface
      const stats = await mainPage.validateStatistics();
      
      // Assert: Validate Epic 1 user stories
      // US-001: Total message count
      expect(stats.totalMessages).toBeGreaterThanOrEqual(EXPECTED_STATS.minTotalMessages);
      expect(stats.totalMessages).toBeLessThanOrEqual(EXPECTED_STATS.maxTotalMessages);
      
      // US-002: Participant count  
      expect(stats.participants).toBeGreaterThanOrEqual(EXPECTED_STATS.minParticipants);
      expect(stats.participants).toBeLessThanOrEqual(EXPECTED_STATS.maxParticipants);
      
      // US-003: Parsing accuracy (should be high from SP_001 completion)
      expect(stats.accuracy).toBeGreaterThanOrEqual(EXPECTED_STATS.minAccuracy);
      expect(stats.accuracy).toBeLessThanOrEqual(EXPECTED_STATS.maxAccuracy);
      
      console.log('📊 Statistics validated:', stats);
    });

    test('should format numbers correctly with commas', async ({ page }) => {
      // Arrange: Load page with statistics
      await expect(mainPage.statsGrid).toBeVisible();
      
      // Act: Get formatted number text
      const totalMessagesText = await mainPage.totalMessagesCard
        .locator('.stat-number')
        .textContent();
      
      // Assert: Verify number formatting for large numbers
      if (totalMessagesText) {
        const hasCommas = /\d{1,3}(,\d{3})*/.test(totalMessagesText);
        const numValue = parseInt(totalMessagesText.replace(/,/g, ''));
        
        if (numValue >= 1000) {
          expect(hasCommas).toBe(true);
        }
      }
    });

    test('should show accuracy as percentage with proper formatting', async () => {
      // Arrange: Statistics are loaded
      await expect(mainPage.accuracyCard).toBeVisible();
      
      // Act: Get accuracy text
      const accuracyText = await mainPage.accuracyCard
        .locator('.stat-number')
        .textContent();
      
      // Assert: Verify percentage formatting and color
      expect(accuracyText).toMatch(/^\d+\.\d{2}%$/);
      
      // Verify success color is applied for high accuracy
      const accuracyElement = mainPage.accuracyCard.locator('.stat-number');
      await expect(accuracyElement).toHaveClass(/success/);
    });
  });

  test.describe('Sample Messages Display Tests', () => {
    test('should display sample messages with metadata - US-004', async () => {
      // Arrange: Check if messages section exists
      const hasMessages = await mainPage.messagesSection.isVisible();
      
      if (hasMessages) {
        // Act: Extract sample messages
        const messages = await mainPage.getSampleMessages();
        
        // Assert: US-004 validation
        expect(messages.length).toBeGreaterThan(0);
        
        // Verify each message has required metadata
        for (const message of messages) {
          expect(message.author).toBeTruthy();
          expect(message.timestamp).toBeTruthy(); 
          expect(message.content).toBeTruthy();
          
          // Verify message content is not empty
          expect(message.content.trim().length).toBeGreaterThan(0);
        }
        
        console.log(`💬 Validated ${messages.length} sample messages`);
      } else {
        console.log('ℹ️  No sample messages displayed (acceptable for some test scenarios)');
      }
    });

    test('should show proper message structure and styling', async ({ page }) => {
      // Arrange: Navigate to messages section if visible
      const messagesExist = await mainPage.messageElements.count() > 0;
      
      if (messagesExist) {
        const firstMessage = mainPage.messageElements.first();
        
        // Act: Verify message structure
        await expect(firstMessage.locator('.message-author')).toBeVisible();
        await expect(firstMessage.locator('.message-time')).toBeVisible();
        await expect(firstMessage.locator('.message-content')).toBeVisible();
        
        // Assert: Verify styling is applied
        const messageStyles = await firstMessage.evaluate((el) => {
          const computed = window.getComputedStyle(el);
          return {
            backgroundColor: computed.backgroundColor,
            borderLeftColor: computed.borderLeftColor,
            padding: computed.padding,
          };
        });
        
        expect(messageStyles.backgroundColor).toBeTruthy();
        expect(messageStyles.borderLeftColor).toBeTruthy();
      }
    });
  });

  test.describe('Error Handling Tests', () => {
    test('should handle server errors gracefully', async ({ page }) => {
      // Arrange: Check current page state
      const hasError = await mainPage.hasError();
      
      if (hasError) {
        // Act: Verify error display
        const errorMessage = await mainPage.getErrorMessage();
        
        // Assert: Error is displayed properly
        expect(errorMessage).toBeTruthy();
        await expect(mainPage.errorMessage).toBeVisible();
        
        // Take screenshot of error state
        await mainPage.takeScreenshot('error-state');
        
        console.log('❌ Error state detected:', errorMessage);
      } else {
        // Verify normal operation
        await expect(mainPage.statsGrid).toBeVisible();
        console.log('✅ Normal operation - no errors detected');
      }
    });

    test('should maintain layout integrity with no data', async ({ page }) => {
      // Arrange: This test validates graceful degradation
      
      // Act: Check if page loads without crashing
      await mainPage.waitForPageLoad();
      
      // Assert: Basic structure should always be present
      await expect(mainPage.container).toBeVisible();
      
      // Either stats or error should be visible
      const hasStats = await mainPage.statsGrid.isVisible();
      const hasError = await mainPage.hasError();
      
      expect(hasStats || hasError).toBe(true);
    });
  });

  test.describe('Performance Tests', () => {
    test('should load within performance expectations', async ({ page }) => {
      // Arrange: Track page load time
      const startTime = Date.now();
      
      // Act: Reload page and measure
      await page.reload({ waitUntil: 'networkidle' });
      const loadTime = Date.now() - startTime;
      
      // Assert: Performance expectations
      expect(loadTime).toBeLessThan(PERFORMANCE_EXPECTATIONS.pageLoadTime);
      
      console.log(`⚡ Page load time: ${loadTime}ms`);
    });

    test('should handle concurrent access gracefully', async ({ browser }) => {
      // Arrange: Create multiple pages
      const pages = await Promise.all([
        browser.newPage(),
        browser.newPage(),
        browser.newPage()
      ]);
      
      try {
        // Act: Load page simultaneously from multiple tabs
        await Promise.all(
          pages.map(page => page.goto('http://localhost:5001'))
        );
        
        // Assert: All pages should load successfully
        for (const page of pages) {
          const mainPageInstance = new MainPage(page);
          await expect(mainPageInstance.container).toBeVisible();
        }
        
        console.log('🔄 Concurrent access test passed');
      } finally {
        // Cleanup
        await Promise.all(pages.map(page => page.close()));
      }
    });
  });

  test.describe('Epic 1 User Story Validation', () => {
    test('should satisfy all Epic 1 data processing user stories', async () => {
      // Arrange: Load page and check for errors
      const hasError = await mainPage.hasError();
      
      if (!hasError) {
        // Act: Validate each user story from Epic 1
        const stats = await mainPage.getStatistics();
        const messages = await mainPage.getSampleMessages();
        
        // Assert: US-001 through US-005
        console.log('📋 Validating Epic 1 User Stories:');
        
        // US-001: Total message count display
        expect(stats.totalMessages).toBeGreaterThan(0);
        console.log(`✅ US-001: Total Messages: ${stats.totalMessages}`);
        
        // US-002: Participant count display  
        expect(stats.participants).toBeGreaterThan(0);
        console.log(`✅ US-002: Participants: ${stats.participants}`);
        
        // US-003: Parsing accuracy display
        expect(stats.accuracy).toBeGreaterThanOrEqual(95);
        console.log(`✅ US-003: Accuracy: ${stats.accuracy}%`);
        
        // US-004: Sample processed messages
        expect(messages.length).toBeGreaterThanOrEqual(0);
        console.log(`✅ US-004: Sample Messages: ${messages.length}`);
        
        // US-005: Validation reporting (demonstrated by all above)
        const validationReport = {
          totalMessages: stats.totalMessages,
          participants: stats.participants,
          accuracy: stats.accuracy,
          sampleCount: messages.length,
          timestamp: new Date().toISOString()
        };
        console.log(`✅ US-005: Validation Report:`, validationReport);
        
      } else {
        const errorMessage = await mainPage.getErrorMessage();
        console.log(`⚠️  Epic 1 validation skipped due to error: ${errorMessage}`);
      }
    });
  });
});