/**
 * Database Explorer Fix Verification
 * 
 * Verifies that the database explorer displays records properly 
 * after fixing the pagination endpoint errors.
 */
import { test, expect } from '@playwright/test';

test.describe('Database Explorer Fix Verification', () => {
  test('should display database records without error messages', async ({ page }) => {
    // Navigate to database explorer
    await page.goto('http://localhost:5001/database');
    
    // Wait for the page to load
    await page.waitForLoadState('networkidle');
    
    // Wait for records to load (instead of showing "Loading..." or "Error loading")
    await page.waitForSelector('.record', { timeout: 20000 });
    
    // Take screenshot showing the working database explorer
    await page.screenshot({ 
      path: '00_IMPLEMENTATION/ERROR_IMG/database-explorer-fixed.png',
      fullPage: true
    });
    
    // Verify no error loading messages
    const errorLoading = page.locator('text="Error loading"');
    await expect(errorLoading).toHaveCount(0);
    
    // Verify statistics are loaded (should show the complete dataset)
    const statCards = page.locator('.stat-card');
    const statCount = await statCards.count();
    expect(statCount).toBeGreaterThan(0);
    
    // Verify records are displayed
    const records = page.locator('.record');
    const recordCount = await records.count();
    expect(recordCount).toBeGreaterThan(0);
    
    console.log(`✅ Database explorer is working: ${recordCount} records displayed`);
  });
});