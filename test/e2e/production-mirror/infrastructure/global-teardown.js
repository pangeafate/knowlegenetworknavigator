/**
 * Global Teardown for Production-Mirroring E2E Tests
 * 
 * Cleans up test containers and Flask application after test execution.
 * Ensures clean state for subsequent test runs.
 */

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs').promises;

async function globalTeardown() {
  console.log('🧹 Starting production-mirroring E2E test teardown...');
  
  const teardownStartTime = Date.now();
  
  try {
    // 1. Clean up test data (before stopping containers)
    console.log('🗑️ Cleaning up test data...');
    await cleanupTestData();
    
    // 2. Stop test containers
    console.log('🛑 Stopping test containers...');
    await stopTestContainers();
    
    // 3. Clean up test artifacts
    console.log('📁 Cleaning up test artifacts...');
    await cleanupTestArtifacts();
    
    const teardownDuration = Date.now() - teardownStartTime;
    console.log(`✅ Global teardown completed in ${teardownDuration}ms`);
    
    // Write teardown status
    await fs.writeFile(
      path.join(__dirname, '..', 'test-results', 'teardown-status.json'),
      JSON.stringify({
        status: 'success',
        timestamp: new Date().toISOString(),
        duration: teardownDuration
      }, null, 2)
    );
    
  } catch (error) {
    console.error('❌ Global teardown failed:', error);
    
    // Write failure status
    try {
      await fs.writeFile(
        path.join(__dirname, '..', 'test-results', 'teardown-status.json'),
        JSON.stringify({
          status: 'failed',
          error: error.message,
          timestamp: new Date().toISOString()
        }, null, 2)
      );
    } catch (writeError) {
      console.error('Failed to write teardown status:', writeError);
    }
    
    // Don't throw in teardown to avoid masking test failures
    console.error('Teardown failed but continuing...');
  }
}

async function cleanupTestData() {
  try {
    // Clean up Qdrant collections
    const qdrantResponse = await fetch('http://localhost:6334/collections/test-embeddings', {
      method: 'DELETE'
    });
    
    // Accept 200 (deleted) or 404 (doesn't exist) as success
    if (qdrantResponse.status === 200 || qdrantResponse.status === 404) {
      console.log('✅ Qdrant test data cleaned');
    } else {
      console.warn(`⚠️ Qdrant cleanup returned status: ${qdrantResponse.status}`);
    }
    
    // Note: Neo4j cleanup would typically be done via Cypher
    // MATCH (n) DETACH DELETE n
    console.log('✅ Neo4j test data cleanup (would be done here)');
    
  } catch (error) {
    console.warn('⚠️ Test data cleanup failed:', error.message);
  }
}

async function stopTestContainers() {
  const composePath = path.join(__dirname, '..', 'docker-compose.test.yml');
  
  return new Promise((resolve, reject) => {
    const process = spawn('docker-compose', ['-f', composePath, 'down', '-v'], {
      stdio: ['ignore', 'pipe', 'pipe']
    });
    
    let stdout = '';
    let stderr = '';
    
    process.stdout.on('data', (data) => {
      stdout += data.toString();
    });
    
    process.stderr.on('data', (data) => {
      stderr += data.toString();
    });
    
    process.on('close', (code) => {
      if (code === 0) {
        console.log('✅ Test containers stopped successfully');
        resolve();
      } else {
        console.warn('⚠️ Container shutdown returned non-zero code:', code);
        console.warn('STDOUT:', stdout);
        console.warn('STDERR:', stderr);
        // Don't reject in teardown to avoid masking test failures
        resolve();
      }
    });
    
    // Timeout after 30 seconds
    setTimeout(() => {
      process.kill();
      console.warn('⚠️ Container shutdown timed out');
      resolve(); // Don't reject in teardown
    }, 30000);
  });
}

async function cleanupTestArtifacts() {
  try {
    const testResultsDir = path.join(__dirname, '..', 'test-results');
    
    // Create test-results directory if it doesn't exist
    try {
      await fs.mkdir(testResultsDir, { recursive: true });
    } catch (error) {
      // Directory might already exist, which is fine
    }
    
    // Clean up old test screenshots (keep only latest 10)
    try {
      const screenshotDir = path.join(testResultsDir, 'screenshots');
      const screenshots = await fs.readdir(screenshotDir);
      
      if (screenshots.length > 10) {
        // Sort by modification time and keep only latest 10
        const screenshotStats = await Promise.all(
          screenshots.map(async (file) => {
            const stat = await fs.stat(path.join(screenshotDir, file));
            return { file, mtime: stat.mtime };
          })
        );
        
        screenshotStats.sort((a, b) => b.mtime - a.mtime);
        
        // Delete older screenshots
        for (let i = 10; i < screenshotStats.length; i++) {
          const fileToDelete = path.join(screenshotDir, screenshotStats[i].file);
          await fs.unlink(fileToDelete);
        }
        
        console.log(`✅ Cleaned up ${screenshotStats.length - 10} old screenshots`);
      }
      
    } catch (error) {
      // Screenshot cleanup is not critical
      console.log('Screenshot cleanup skipped (directory might not exist)');
    }
    
    // Clean up old video recordings (keep only latest 5)
    try {
      const videoDir = path.join(testResultsDir, 'videos');
      const videos = await fs.readdir(videoDir);
      
      if (videos.length > 5) {
        const videoStats = await Promise.all(
          videos.map(async (file) => {
            const stat = await fs.stat(path.join(videoDir, file));
            return { file, mtime: stat.mtime };
          })
        );
        
        videoStats.sort((a, b) => b.mtime - a.mtime);
        
        // Delete older videos
        for (let i = 5; i < videoStats.length; i++) {
          const fileToDelete = path.join(videoDir, videoStats[i].file);
          await fs.unlink(fileToDelete);
        }
        
        console.log(`✅ Cleaned up ${videoStats.length - 5} old videos`);
      }
      
    } catch (error) {
      // Video cleanup is not critical
      console.log('Video cleanup skipped (directory might not exist)');
    }
    
    console.log('✅ Test artifact cleanup completed');
    
  } catch (error) {
    console.warn('⚠️ Test artifact cleanup failed:', error.message);
  }
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

module.exports = globalTeardown;