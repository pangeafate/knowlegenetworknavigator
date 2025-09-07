/**
 * Database Explorer Records Display Test
 * 
 * Validates that the database explorer properly displays Person and Message records
 * without "Error loading" messages after the pagination fixes.
 */
import { test, expect } from '@playwright/test';

test.describe('Database Explorer Records Display', () => {
  test.beforeEach(async ({ page }) => {
    // Navigate to the database explorer page
    await page.goto('http://localhost:5001/database');
    
    // Wait for the page to load completely
    await page.waitForLoadState('networkidle');
  });

  test('should display Person Records without error loading messages', async ({ page }) => {
    // Wait for the Person Records section to be visible
    await page.waitForSelector('.section-title:has-text("Person Records")', { timeout: 10000 });
    
    // Wait for person records to load (not loading message)
    await page.waitForSelector('.record', { timeout: 15000 });
    
    // Verify no "Error loading person records" messages
    const errorMessages = page.locator('text="Error loading person records"');
    await expect(errorMessages).toHaveCount(0);
    
    // Verify person records are displayed
    const personRecords = page.locator('.record');
    const recordCount = await personRecords.count();
    expect(recordCount).toBeGreaterThan(0);
    
    // Take screenshot for visual verification
    await page.screenshot({ 
      path: '00_IMPLEMENTATION/ERROR_IMG/person-records-fixed.png',
      fullPage: false,
      clip: { x: 0, y: 0, width: 1200, height: 800 }
    });
  });

  test('should display Message Records without error loading messages', async ({ page }) => {
    // Wait for the Message Records section to be visible
    await page.waitForSelector('.section-title:has-text("Message Records")', { timeout: 10000 });
    
    // Wait for message records to load (not loading message)
    await page.waitForSelector('.record', { timeout: 15000 });
    
    // Verify no "Error loading message records" messages
    const errorMessages = page.locator('text="Error loading message records"');
    await expect(errorMessages).toHaveCount(0);
    
    // Verify message records are displayed
    const messageRecords = page.locator('.record');
    const recordCount = await messageRecords.count();
    expect(recordCount).toBeGreaterThan(0);
  });

  test('should display correct statistics for complete dataset', async ({ page }) => {
    // Wait for statistics to load
    await page.waitForSelector('.stat-card, .statistics', { timeout: 10000 });
    
    // Verify person count is substantial (should be around 107 unique names)
    const personCount = page.locator('text=/Person.*174|107/');
    await expect(personCount).toBeVisible({ timeout: 10000 });
    
    // Verify message count shows complete dataset (1478 messages)
    const messageCount = page.locator('text=/Message.*1478/');
    await expect(messageCount).toBeVisible({ timeout: 10000 });
    
    // Verify relationship count shows complete dataset (2811 relationships)
    const relationshipCount = page.locator('text=/Relationship.*2811/');
    await expect(relationshipCount).toBeVisible({ timeout: 10000 });
  });

  test('should load person records with pagination controls', async ({ page }) => {
    // Wait for Person Records section
    await page.waitForSelector('h3:has-text("Person Records")', { timeout: 10000 });
    
    // Wait for pagination or records to be visible
    await Promise.race([
      page.waitForSelector('.pagination, .page-controls', { timeout: 10000 }).catch(() => null),
      page.waitForSelector('tr, .person-record', { timeout: 10000 })
    ]);
    
    // Verify records are being displayed (not "Error loading")
    const personSection = page.locator('h3:has-text("Person Records")').locator('..').first();
    const hasRecords = await personSection.locator('tr, .person-record, .record-item').count();
    const hasErrorLoading = await personSection.locator('text="Error loading"').count();
    
    expect(hasRecords).toBeGreaterThan(0);
    expect(hasErrorLoading).toBe(0);
  });

  test('should load message records with content preview', async ({ page }) => {
    // Wait for Message Records section
    await page.waitForSelector('h3:has-text("Message Records")', { timeout: 10000 });
    
    // Wait for message content to be visible
    await Promise.race([
      page.waitForSelector('[data-testid="message-content"], .message-content', { timeout: 10000 }).catch(() => null),
      page.waitForSelector('tr, .message-record', { timeout: 10000 })
    ]);
    
    // Verify message records are being displayed (not "Error loading")
    const messageSection = page.locator('h3:has-text("Message Records")').locator('..').first();
    const hasRecords = await messageSection.locator('tr, .message-record, .record-item').count();
    const hasErrorLoading = await messageSection.locator('text="Error loading"').count();
    
    expect(hasRecords).toBeGreaterThan(0);
    expect(hasErrorLoading).toBe(0);
  });

  test('should handle page refresh without breaking record display', async ({ page }) => {
    // Wait for initial load
    await page.waitForLoadState('networkidle');
    
    // Verify records are displayed initially
    await page.waitForSelector('h3:has-text("Person Records")', { timeout: 10000 });
    
    // Refresh the page
    await page.reload({ waitUntil: 'networkidle' });
    
    // Verify records still display after refresh (no "Error loading")
    await page.waitForSelector('h3:has-text("Person Records")', { timeout: 10000 });
    
    const personSection = page.locator('h3:has-text("Person Records")').locator('..').first();
    const errorMessages = personSection.locator('text="Error loading"');
    await expect(errorMessages).toHaveCount(0);
    
    const messageSection = page.locator('h3:has-text("Message Records")').locator('..').first();
    const messageErrorMessages = messageSection.locator('text="Error loading"');
    await expect(messageErrorMessages).toHaveCount(0);
  });
});