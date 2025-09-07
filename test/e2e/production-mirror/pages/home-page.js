/**
 * Home Page Object for Production-Mirroring E2E Tests
 * 
 * Provides methods to interact with the home page and basic navigation.
 * Tests actual Flask routes and redirects.
 */

class HomePage {
  constructor(page) {
    this.page = page;
    this.url = '/';
    
    // Selectors for home page elements
    this.selectors = {
      body: 'body',
      title: 'title',
      errorMessage: '[data-testid="error-message"]',
      loadingIndicator: '[data-testid="loading"]'
    };
  }

  /**
   * Navigate to home page
   * @param {Object} options - Navigation options
   * @returns {Promise<void>}
   */
  async goto(options = {}) {
    const navigationOptions = {
      waitUntil: 'networkidle',
      timeout: 10000,
      ...options
    };
    
    await this.page.goto(this.url, navigationOptions);
  }

  /**
   * Wait for page to be fully loaded
   * @returns {Promise<void>}
   */
  async waitForPageLoad() {
    // Wait for basic page structure
    await this.page.waitForSelector(this.selectors.body, { timeout: 10000 });
    
    // Wait for any loading indicators to disappear
    try {
      await this.page.waitForSelector(this.selectors.loadingIndicator, { 
        state: 'hidden', 
        timeout: 5000 
      });
    } catch (error) {
      // Loading indicator might not exist, which is fine
    }
  }

  /**
   * Check if home page loaded successfully
   * @returns {Promise<boolean>}
   */
  async isLoaded() {
    try {
      await this.waitForPageLoad();
      
      // Check for error messages
      const hasError = await this.hasError();
      if (hasError) {
        return false;
      }
      
      // Verify basic page structure
      const body = await this.page.$(this.selectors.body);
      return body !== null;
      
    } catch (error) {
      return false;
    }
  }

  /**
   * Check if there's an error message on the page
   * @returns {Promise<boolean>}
   */
  async hasError() {
    try {
      const errorElement = await this.page.$(this.selectors.errorMessage);
      return errorElement !== null;
    } catch (error) {
      return false;
    }
  }

  /**
   * Get error message text if present
   * @returns {Promise<string|null>}
   */
  async getErrorMessage() {
    try {
      const errorElement = await this.page.$(this.selectors.errorMessage);
      if (errorElement) {
        return await errorElement.textContent();
      }
      return null;
    } catch (error) {
      return null;
    }
  }

  /**
   * Get page title
   * @returns {Promise<string>}
   */
  async getTitle() {
    return await this.page.title();
  }

  /**
   * Check for console errors in browser
   * @returns {Promise<Array>}
   */
  async getConsoleErrors() {
    const errors = [];
    
    this.page.on('console', (msg) => {
      if (msg.type() === 'error') {
        errors.push(msg.text());
      }
    });
    
    // Small delay to catch any immediate console errors
    await this.page.waitForTimeout(1000);
    
    return errors;
  }

  /**
   * Check if page redirects to graph visualization
   * This is expected behavior for the home page
   * @returns {Promise<boolean>}
   */
  async redirectsToGraph() {
    try {
      await this.goto();
      
      // Wait for navigation to complete
      await this.page.waitForURL('**/graph', { timeout: 10000 });
      
      const currentUrl = this.page.url();
      return currentUrl.includes('/graph');
      
    } catch (error) {
      return false;
    }
  }

  /**
   * Measure page load performance
   * @returns {Promise<Object>}
   */
  async measurePerformance() {
    const startTime = Date.now();
    
    // Start performance measurement
    await this.page.evaluate(() => {
      window.performance.mark('home-page-start');
    });
    
    await this.goto();
    await this.waitForPageLoad();
    
    const endTime = Date.now();
    
    // End performance measurement
    const performanceMetrics = await this.page.evaluate(() => {
      window.performance.mark('home-page-end');
      window.performance.measure('home-page-load', 'home-page-start', 'home-page-end');
      
      const measure = window.performance.getEntriesByName('home-page-load')[0];
      const navigation = window.performance.getEntriesByType('navigation')[0];
      
      return {
        loadTime: measure ? measure.duration : null,
        domContentLoaded: navigation ? navigation.domContentLoadedEventEnd - navigation.domContentLoadedEventStart : null,
        firstContentfulPaint: null, // Would need additional APIs
        networkRequests: window.performance.getEntriesByType('resource').length
      };
    });
    
    return {
      ...performanceMetrics,
      totalTime: endTime - startTime
    };
  }

  /**
   * Take screenshot of current page state
   * @param {string} filename - Screenshot filename
   * @returns {Promise<void>}
   */
  async takeScreenshot(filename = 'home-page') {
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const screenshotPath = `test-results/screenshots/${filename}-${timestamp}.png`;
    
    await this.page.screenshot({
      path: screenshotPath,
      fullPage: true
    });
    
    console.log(`📸 Screenshot saved: ${screenshotPath}`);
  }

  /**
   * Verify all static assets load correctly
   * @returns {Promise<Object>}
   */
  async verifyAssets() {
    const assetResults = {
      css: [],
      js: [],
      images: [],
      errors: []
    };
    
    // Listen for network responses
    this.page.on('response', (response) => {
      const url = response.url();
      const status = response.status();
      
      if (url.includes('.css')) {
        assetResults.css.push({ url, status, success: status === 200 });
      } else if (url.includes('.js')) {
        assetResults.js.push({ url, status, success: status === 200 });
      } else if (url.match(/\.(png|jpg|jpeg|gif|svg)$/)) {
        assetResults.images.push({ url, status, success: status === 200 });
      }
      
      if (status >= 400) {
        assetResults.errors.push({ url, status });
      }
    });
    
    await this.goto();
    await this.waitForPageLoad();
    
    // Wait a bit more for all assets to load
    await this.page.waitForTimeout(2000);
    
    return assetResults;
  }
}

module.exports = HomePage;