/**
 * Enhanced Logging Utilities for Production-Mirroring E2E Tests
 * 
 * Provides detailed logging, performance metrics, and error reporting
 * for comprehensive test debugging and analysis.
 */

const fs = require('fs').promises;
const path = require('path');

class E2ELogger {
  constructor(testName = 'unknown') {
    this.testName = testName;
    this.startTime = Date.now();
    this.logs = [];
    this.performance = [];
    this.errors = [];
    this.screenshots = [];
    this.networkRequests = [];
  }

  /**
   * Log an info message with timestamp
   * @param {string} message - Log message
   * @param {Object} data - Additional data
   */
  info(message, data = null) {
    const logEntry = {
      level: 'INFO',
      timestamp: new Date().toISOString(),
      elapsed: Date.now() - this.startTime,
      message,
      data
    };
    
    this.logs.push(logEntry);
    console.log(`ℹ️ [${this.testName}] ${message}`, data ? JSON.stringify(data) : '');
  }

  /**
   * Log a warning message
   * @param {string} message - Warning message
   * @param {Object} data - Additional data
   */
  warn(message, data = null) {
    const logEntry = {
      level: 'WARN',
      timestamp: new Date().toISOString(),
      elapsed: Date.now() - this.startTime,
      message,
      data
    };
    
    this.logs.push(logEntry);
    console.warn(`⚠️ [${this.testName}] ${message}`, data ? JSON.stringify(data) : '');
  }

  /**
   * Log an error message
   * @param {string} message - Error message
   * @param {Error|Object} error - Error object or data
   */
  error(message, error = null) {
    const errorEntry = {
      level: 'ERROR',
      timestamp: new Date().toISOString(),
      elapsed: Date.now() - this.startTime,
      message,
      error: error ? {
        name: error.name,
        message: error.message,
        stack: error.stack
      } : null
    };
    
    this.logs.push(errorEntry);
    this.errors.push(errorEntry);
    console.error(`❌ [${this.testName}] ${message}`, error);
  }

  /**
   * Log a success message
   * @param {string} message - Success message
   * @param {Object} data - Additional data
   */
  success(message, data = null) {
    const logEntry = {
      level: 'SUCCESS',
      timestamp: new Date().toISOString(),
      elapsed: Date.now() - this.startTime,
      message,
      data
    };
    
    this.logs.push(logEntry);
    console.log(`✅ [${this.testName}] ${message}`, data ? JSON.stringify(data) : '');
  }

  /**
   * Log performance metrics
   * @param {string} operation - Operation name
   * @param {number} duration - Duration in milliseconds
   * @param {Object} metrics - Additional metrics
   */
  performance(operation, duration, metrics = {}) {
    const perfEntry = {
      operation,
      duration,
      timestamp: new Date().toISOString(),
      elapsed: Date.now() - this.startTime,
      metrics
    };
    
    this.performance.push(perfEntry);
    console.log(`⚡ [${this.testName}] ${operation}: ${duration}ms`, metrics);
  }

  /**
   * Log network request
   * @param {string} url - Request URL
   * @param {string} method - HTTP method
   * @param {number} status - Response status
   * @param {number} duration - Request duration
   */
  networkRequest(url, method, status, duration) {
    const requestEntry = {
      url,
      method,
      status,
      duration,
      timestamp: new Date().toISOString(),
      elapsed: Date.now() - this.startTime
    };
    
    this.networkRequests.push(requestEntry);
    
    const statusIcon = status >= 400 ? '❌' : status >= 300 ? '🔄' : '✅';
    console.log(`🌐 [${this.testName}] ${statusIcon} ${method} ${url}: ${status} (${duration}ms)`);
  }

  /**
   * Record screenshot information
   * @param {string} filename - Screenshot filename
   * @param {string} description - Screenshot description
   */
  screenshot(filename, description = '') {
    const screenshotEntry = {
      filename,
      description,
      timestamp: new Date().toISOString(),
      elapsed: Date.now() - this.startTime
    };
    
    this.screenshots.push(screenshotEntry);
    console.log(`📸 [${this.testName}] Screenshot: ${filename} - ${description}`);
  }

  /**
   * Get comprehensive test summary
   * @returns {Object} Test summary
   */
  getSummary() {
    const totalDuration = Date.now() - this.startTime;
    
    return {
      testName: this.testName,
      startTime: new Date(this.startTime).toISOString(),
      endTime: new Date().toISOString(),
      totalDuration,
      
      // Log statistics
      logCounts: {
        total: this.logs.length,
        info: this.logs.filter(l => l.level === 'INFO').length,
        warn: this.logs.filter(l => l.level === 'WARN').length,
        error: this.logs.filter(l => l.level === 'ERROR').length,
        success: this.logs.filter(l => l.level === 'SUCCESS').length
      },
      
      // Performance summary
      performance: {
        operations: this.performance.length,
        totalOperationTime: this.performance.reduce((sum, p) => sum + p.duration, 0),
        averageOperationTime: this.performance.length > 0 ? 
          this.performance.reduce((sum, p) => sum + p.duration, 0) / this.performance.length : 0,
        slowestOperation: this.performance.length > 0 ? 
          this.performance.reduce((slowest, current) => 
            current.duration > slowest.duration ? current : slowest) : null
      },
      
      // Network summary
      network: {
        requests: this.networkRequests.length,
        successful: this.networkRequests.filter(r => r.status < 400).length,
        failed: this.networkRequests.filter(r => r.status >= 400).length,
        totalNetworkTime: this.networkRequests.reduce((sum, r) => sum + r.duration, 0)
      },
      
      // Error summary
      errors: this.errors.length,
      screenshots: this.screenshots.length,
      
      // Detailed logs (for debugging)
      logs: this.logs,
      performanceDetails: this.performance,
      networkDetails: this.networkRequests,
      errorDetails: this.errors,
      screenshotDetails: this.screenshots
    };
  }

  /**
   * Save comprehensive test log to file
   * @param {string} outputDir - Output directory
   */
  async saveLog(outputDir = 'test-results/logs') {
    try {
      // Ensure output directory exists
      await fs.mkdir(outputDir, { recursive: true });
      
      const summary = this.getSummary();
      const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
      const filename = `${this.testName}-${timestamp}.json`;
      const filepath = path.join(outputDir, filename);
      
      await fs.writeFile(filepath, JSON.stringify(summary, null, 2));
      
      console.log(`📄 [${this.testName}] Test log saved: ${filepath}`);
      return filepath;
      
    } catch (error) {
      console.error(`❌ [${this.testName}] Failed to save log:`, error);
      return null;
    }
  }

  /**
   * Generate HTML report
   * @param {string} outputDir - Output directory
   */
  async generateHtmlReport(outputDir = 'test-results/reports') {
    try {
      await fs.mkdir(outputDir, { recursive: true });
      
      const summary = this.getSummary();
      const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
      const filename = `${this.testName}-report-${timestamp}.html`;
      const filepath = path.join(outputDir, filename);
      
      const html = this.generateHtmlTemplate(summary);
      await fs.writeFile(filepath, html);
      
      console.log(`📊 [${this.testName}] HTML report generated: ${filepath}`);
      return filepath;
      
    } catch (error) {
      console.error(`❌ [${this.testName}] Failed to generate HTML report:`, error);
      return null;
    }
  }

  /**
   * Generate HTML template for test report
   * @param {Object} summary - Test summary
   * @returns {string} HTML content
   */
  generateHtmlTemplate(summary) {
    return `
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>E2E Test Report - ${summary.testName}</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; }
        .header { border-bottom: 2px solid #3498db; padding-bottom: 20px; margin-bottom: 20px; }
        .summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin-bottom: 30px; }
        .metric { background: #ecf0f1; padding: 15px; border-radius: 5px; text-align: center; }
        .metric h3 { margin: 0 0 5px 0; color: #2c3e50; }
        .metric .value { font-size: 24px; font-weight: bold; color: #3498db; }
        .section { margin-bottom: 30px; }
        .section h2 { color: #2c3e50; border-bottom: 1px solid #bdc3c7; padding-bottom: 5px; }
        .log-entry { padding: 8px; margin: 5px 0; border-left: 4px solid #bdc3c7; background: #f8f9fa; }
        .log-entry.INFO { border-left-color: #3498db; }
        .log-entry.SUCCESS { border-left-color: #27ae60; }
        .log-entry.WARN { border-left-color: #f39c12; }
        .log-entry.ERROR { border-left-color: #e74c3c; }
        .timestamp { color: #7f8c8d; font-size: 0.9em; }
        .performance-item { display: flex; justify-content: space-between; padding: 5px 0; border-bottom: 1px solid #ecf0f1; }
        .network-item { display: flex; justify-content: space-between; padding: 5px 0; }
        .status-200 { color: #27ae60; }
        .status-300 { color: #f39c12; }
        .status-400 { color: #e74c3c; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>E2E Test Report: ${summary.testName}</h1>
            <p><strong>Duration:</strong> ${summary.totalDuration}ms</p>
            <p><strong>Start:</strong> ${summary.startTime}</p>
            <p><strong>End:</strong> ${summary.endTime}</p>
        </div>
        
        <div class="summary">
            <div class="metric">
                <h3>Total Logs</h3>
                <div class="value">${summary.logCounts.total}</div>
            </div>
            <div class="metric">
                <h3>Errors</h3>
                <div class="value" style="color: ${summary.errors > 0 ? '#e74c3c' : '#27ae60'}">${summary.errors}</div>
            </div>
            <div class="metric">
                <h3>Network Requests</h3>
                <div class="value">${summary.network.requests}</div>
            </div>
            <div class="metric">
                <h3>Screenshots</h3>
                <div class="value">${summary.screenshots}</div>
            </div>
            <div class="metric">
                <h3>Avg Operation Time</h3>
                <div class="value">${Math.round(summary.performance.averageOperationTime)}ms</div>
            </div>
        </div>
        
        <div class="section">
            <h2>Performance Operations</h2>
            ${summary.performanceDetails.map(p => `
                <div class="performance-item">
                    <span>${p.operation}</span>
                    <span><strong>${p.duration}ms</strong></span>
                </div>
            `).join('')}
        </div>
        
        <div class="section">
            <h2>Network Requests</h2>
            ${summary.networkDetails.map(r => `
                <div class="network-item">
                    <span>${r.method} ${r.url}</span>
                    <span class="status-${Math.floor(r.status / 100)}00"><strong>${r.status}</strong> (${r.duration}ms)</span>
                </div>
            `).join('')}
        </div>
        
        <div class="section">
            <h2>Test Logs</h2>
            ${summary.logs.map(log => `
                <div class="log-entry ${log.level}">
                    <div class="timestamp">[${new Date(log.timestamp).toLocaleTimeString()}] ${log.level}</div>
                    <div>${log.message}</div>
                    ${log.data ? `<pre>${JSON.stringify(log.data, null, 2)}</pre>` : ''}
                </div>
            `).join('')}
        </div>
        
        ${summary.errorDetails.length > 0 ? `
        <div class="section">
            <h2>Errors</h2>
            ${summary.errorDetails.map(error => `
                <div class="log-entry ERROR">
                    <div class="timestamp">[${new Date(error.timestamp).toLocaleTimeString()}]</div>
                    <div><strong>${error.message}</strong></div>
                    ${error.error ? `<pre>${error.error.stack}</pre>` : ''}
                </div>
            `).join('')}
        </div>
        ` : ''}
    </div>
</body>
</html>
    `.trim();
  }
}

/**
 * Create a new logger instance for a test
 * @param {string} testName - Name of the test
 * @returns {E2ELogger} Logger instance
 */
function createLogger(testName) {
  return new E2ELogger(testName);
}

/**
 * Setup page logging for network requests and console messages
 * @param {Page} page - Playwright page object
 * @param {E2ELogger} logger - Logger instance
 */
function setupPageLogging(page, logger) {
  // Log network requests
  page.on('response', (response) => {
    const startTime = response.request().timing()?.responseEnd || 0;
    const duration = startTime > 0 ? Date.now() - startTime : 0;
    
    logger.networkRequest(
      response.url(),
      response.request().method(),
      response.status(),
      duration
    );
  });
  
  // Log console messages
  page.on('console', (msg) => {
    const type = msg.type();
    const text = msg.text();
    
    if (type === 'error') {
      logger.error(`Console Error: ${text}`);
    } else if (type === 'warning') {
      logger.warn(`Console Warning: ${text}`);
    } else if (type === 'info') {
      logger.info(`Console Info: ${text}`);
    }
  });
  
  // Log page errors
  page.on('pageerror', (error) => {
    logger.error('Page Error', error);
  });
  
  // Log request failures
  page.on('requestfailed', (request) => {
    logger.error(`Request Failed: ${request.url()}`, {
      method: request.method(),
      failure: request.failure()?.errorText
    });
  });
}

module.exports = {
  E2ELogger,
  createLogger,
  setupPageLogging
};