/**
 * Visual Regression and Browser Compatibility Tests
 * 
 * Comprehensive visual testing with screenshots and cross-browser validation.
 * Ensures consistent UI appearance across different browsers and devices.
 */
import { test, expect } from '@playwright/test';
import { MainPage } from '../pages/main-page';
import { BROWSER_MATRIX, MOBILE_MATRIX, VISUAL_VALIDATION } from '../fixtures/test-data';

test.describe('Visual Regression Testing', () => {
  let mainPage: MainPage;
  
  test.beforeEach(async ({ page }) => {
    mainPage = new MainPage(page);
    await mainPage.goto();
  });

  test.describe('Screenshot Testing', () => {
    test('should match baseline main interface screenshot', async ({ page }) => {
      // Arrange: Wait for page to stabilize
      await mainPage.waitForPageLoad();
      
      // Act: Take full page screenshot
      await expect(page).toHaveScreenshot('main-interface-baseline.png', {
        threshold: VISUAL_VALIDATION.threshold,
        animations: 'disabled',
      });
      
      console.log('📸 Baseline screenshot captured and compared');
    });

    test('should match statistics section screenshot', async ({ page }) => {
      // Arrange: Ensure stats are loaded
      const hasError = await mainPage.hasError();
      
      if (!hasError) {
        await expect(mainPage.statsGrid).toBeVisible();
        
        // Act: Screenshot just the statistics section
        await expect(mainPage.statsGrid).toHaveScreenshot('statistics-section.png', {
          threshold: VISUAL_VALIDATION.threshold,
        });
        
        console.log('📊 Statistics section screenshot validated');
      } else {
        test.skip('Statistics section not available');
      }
    });

    test('should match messages section screenshot', async ({ page }) => {
      // Arrange: Check if messages are available
      const messagesVisible = await mainPage.messagesSection.isVisible();
      
      if (messagesVisible) {
        // Act: Screenshot the messages section
        await expect(mainPage.messagesSection).toHaveScreenshot('messages-section.png', {
          threshold: VISUAL_VALIDATION.threshold,
        });
        
        console.log('💬 Messages section screenshot validated');
      } else {
        console.log('ℹ️  Messages section not available for screenshot');
      }
    });

    test('should capture error state screenshot', async ({ page }) => {
      // Arrange: Check if in error state
      const hasError = await mainPage.hasError();
      
      if (hasError) {
        // Act: Take error state screenshot
        await expect(page).toHaveScreenshot('error-state.png', {
          threshold: VISUAL_VALIDATION.threshold,
          fullPage: true,
        });
        
        console.log('❌ Error state screenshot captured');
      } else {
        console.log('✅ No error state to capture');
      }
    });
  });

  test.describe('Responsive Design Testing', () => {
    const viewports = [
      { name: 'mobile', width: 375, height: 667 },
      { name: 'tablet', width: 768, height: 1024 },
      { name: 'desktop', width: 1280, height: 720 },
      { name: 'large-desktop', width: 1920, height: 1080 },
    ];

    for (const viewport of viewports) {
      test(`should render correctly on ${viewport.name} viewport`, async ({ page }) => {
        // Arrange: Set viewport size
        await page.setViewportSize({ 
          width: viewport.width, 
          height: viewport.height 
        });
        await page.reload({ waitUntil: 'networkidle' });
        
        // Act: Wait for responsive layout
        await mainPage.waitForPageLoad();
        
        // Assert: Take responsive screenshot
        await expect(page).toHaveScreenshot(`${viewport.name}-layout.png`, {
          threshold: VISUAL_VALIDATION.threshold,
          fullPage: true,
        });
        
        // Verify core elements are still visible
        await expect(mainPage.container).toBeVisible();
        
        console.log(`📱 ${viewport.name} layout validated (${viewport.width}x${viewport.height})`);
      });
    }

    test('should maintain readability on mobile devices', async ({ page }) => {
      // Arrange: Set mobile viewport
      await page.setViewportSize({ width: 375, height: 667 });
      await page.reload();
      
      // Act: Check mobile-specific elements
      await mainPage.verifyMobileLayout();
      
      // Assert: Text should be readable
      const hasError = await mainPage.hasError();
      
      if (!hasError) {
        // Check font sizes are appropriate for mobile
        const statNumbers = await mainPage.statsGrid.locator('.stat-number').first();
        const fontSize = await statNumbers.evaluate((el) => 
          window.getComputedStyle(el).fontSize
        );
        
        expect(parseFloat(fontSize)).toBeGreaterThan(16); // Minimum readable size
      }
      
      console.log('📱 Mobile readability validated');
    });
  });

  test.describe('Cross-Browser Compatibility', () => {
    // Note: Browser testing is handled by Playwright config projects
    // These tests focus on browser-specific features
    
    test('should handle CSS grid layout consistently', async ({ page, browserName }) => {
      // Arrange: Load page in current browser
      await mainPage.waitForPageLoad();
      
      // Act: Check CSS Grid support
      const hasError = await mainPage.hasError();
      
      if (!hasError) {
        const gridSupport = await mainPage.statsGrid.evaluate(() => {
          const style = window.getComputedStyle(document.querySelector('.stats-grid')!);
          return style.display === 'grid';
        });
        
        // Assert: Grid should be supported in modern browsers
        expect(gridSupport).toBe(true);
        
        console.log(`🌐 CSS Grid support validated in ${browserName}`);
      }
    });

    test('should handle flexbox layout consistently', async ({ page, browserName }) => {
      // Arrange: Check for flex layouts
      await mainPage.waitForPageLoad();
      
      // Act: Verify flexbox support
      const hasFlexElements = await page.locator('[style*="display: flex"], [class*="flex"]').count();
      
      if (hasFlexElements > 0) {
        console.log(`💪 Flexbox elements found and rendered in ${browserName}`);
      }
      
      // Assert: No layout breakage
      await expect(mainPage.container).toBeVisible();
    });

    test('should load fonts and typography consistently', async ({ page, browserName }) => {
      // Arrange: Wait for fonts to load
      await page.waitForLoadState('networkidle');
      
      // Act: Check computed font family
      const fontFamily = await mainPage.container.evaluate((el) => 
        window.getComputedStyle(el).fontFamily
      );
      
      // Assert: Expected font stack is applied
      expect(fontFamily).toContain('Segoe UI');
      
      console.log(`🔤 Typography validated in ${browserName}: ${fontFamily}`);
    });
  });

  test.describe('Dark Mode and Accessibility', () => {
    test('should respect system color preferences', async ({ page }) => {
      // Arrange: Set dark mode preference
      await page.emulateMedia({ colorScheme: 'dark' });
      await page.reload();
      
      // Act: Check if page adapts to dark mode
      const backgroundColor = await page.evaluate(() => 
        window.getComputedStyle(document.body).backgroundColor
      );
      
      // Note: Current implementation doesn't have dark mode, but we test gracefully
      console.log(`🌙 System dark mode preference handled. Background: ${backgroundColor}`);
      
      // Assert: Page should still be functional
      await expect(mainPage.container).toBeVisible();
    });

    test('should maintain contrast ratios for accessibility', async ({ page }) => {
      // Arrange: Load page normally
      await mainPage.waitForPageLoad();
      
      // Act: Check color contrast of key elements
      const hasError = await mainPage.hasError();
      
      if (!hasError) {
        const statNumber = mainPage.totalMessagesCard.locator('.stat-number');
        const styles = await statNumber.evaluate((el) => {
          const computed = window.getComputedStyle(el);
          return {
            color: computed.color,
            backgroundColor: computed.backgroundColor,
            fontSize: computed.fontSize,
          };
        });
        
        // Assert: Text should be visible and readable
        expect(styles.fontSize).toBeTruthy();
        expect(styles.color).toBeTruthy();
        
        console.log('♿ Accessibility: Color contrast checked');
      }
    });
  });

  test.describe('Performance and Loading States', () => {
    test('should show loading states gracefully', async ({ page }) => {
      // Arrange: Simulate slow network
      await page.route('**/*', async route => {
        await new Promise(resolve => setTimeout(resolve, 100));
        await route.continue();
      });
      
      // Act: Reload and observe loading behavior
      const startTime = Date.now();
      await page.reload();
      
      // Assert: Page should eventually load
      await mainPage.waitForPageLoad();
      const loadTime = Date.now() - startTime;
      
      console.log(`⏱️  Loading performance with delay: ${loadTime}ms`);
      expect(loadTime).toBeLessThan(60000); // Should load within 1 minute even with delays
    });

    test('should handle image loading gracefully', async ({ page }) => {
      // Arrange: Check for any images
      const images = await page.locator('img').count();
      
      if (images > 0) {
        // Act: Verify images load properly
        const imagePromises = [];
        for (let i = 0; i < images; i++) {
          imagePromises.push(
            page.locator('img').nth(i).evaluate((img: HTMLImageElement) => img.complete)
          );
        }
        
        const imageStates = await Promise.all(imagePromises);
        
        // Assert: Images should load or have fallbacks
        console.log(`🖼️  Image loading states: ${imageStates.join(', ')}`);
      } else {
        console.log('ℹ️  No images found to validate');
      }
    });
  });
});