# SP_026: 3D Graph Initialization Debug

## Sprint Overview
**Sprint ID**: SP_026  
**Duration**: Current debugging sprint  
**Priority**: Critical - Tests failing due to timing issues  

## Problem Statement
The 3D force graph visualization is experiencing initialization timing issues causing Playwright tests to timeout. Symptoms include:
- Tests timeout waiting for `window.graph3d.scene`, `window.graph3d.renderer`, and `window.graph3d.camera` objects
- WebGL canvas shows (black background) but no 3D nodes are visible
- Global objects are undefined when tests run
- API endpoint returns data (5 nodes, 3 links) but they aren't rendered

## Root Cause Analysis Plan

### 1. Async Initialization Flow Issues
The current flow has these potential race conditions:
```
DOM Ready → GraphManager.initialize() → waitForSceneObjects() → exposeGlobalsForTesting()
```

**Potential Issues**:
- `waitForSceneObjects()` might be timing out (5s limit)
- `exposeGlobalsForTesting()` only called AFTER complete initialization
- Tests start before global objects are available

### 2. Scene Object Creation Timing
3d-force-graph library creates scene objects asynchronously:
```javascript
this.graph = ForceGraph3D()(this.container);
// Scene objects may not be immediately available
const scene = this.graph.scene(); // Might be null initially
```

### 3. Data Loading Race Condition
Current sequence:
1. GraphManager initializes
2. Data loads from API
3. Graph data applied
4. Scene objects become available

## Implementation Strategy (TDD)

### Phase 1: Write Failing Test (Current)
Create a minimal test that reproduces the exact timing issue:
```javascript
test('should initialize WebGL context immediately', async ({ page }) => {
  await page.goto('/graph');
  
  // This should pass but currently times out
  await page.waitForFunction(() => {
    return window.graph3d && 
           window.graph3d.scene && 
           window.graph3d.renderer && 
           window.graph3d.camera;
  }, undefined, { timeout: 5000 });
});
```

### Phase 2: Fix Async Initialization
**Root Cause**: Global objects exposed too late in initialization sequence

**Solution**: Expose globals progressively during initialization:
1. Expose placeholder globals immediately 
2. Update globals as objects become available
3. Use proper async/await throughout the chain

### Phase 3: Improve Scene Object Waiting
**Current Issue**: `waitForSceneObjects()` uses polling with 100ms intervals
**Enhancement**: 
- Reduce polling interval to 50ms
- Increase timeout to 10s for complex scenes
- Add better error logging for debugging

### Phase 4: Add Initialization Events
**Enhancement**: Dispatch events at each initialization stage:
```javascript
// In GraphManager
window.dispatchEvent(new CustomEvent('graph3d-webgl-ready'));
window.dispatchEvent(new CustomEvent('graph3d-scene-ready'));  
window.dispatchEvent(new CustomEvent('graph3d-data-loaded'));
```

## Acceptance Criteria

### ✅ Success Metrics
1. **Test Reliability**: Playwright tests pass consistently (>95% success rate)
2. **Initialization Speed**: Scene objects available within 3 seconds
3. **Error Handling**: Clear error messages for WebGL/initialization failures
4. **Visual Rendering**: 3D nodes visible and interactive after initialization

### 🔬 Debug Requirements
1. **Console Logging**: Comprehensive logging following GL-ERROR-LOGGING.md
2. **Timing Metrics**: Log initialization stage durations
3. **Error Recovery**: Graceful handling of initialization failures

## Technical Constraints
- **File Size**: Keep all files under 150 lines per GL-RDD requirements
- **Performance**: Maintain 60 FPS target during rendering
- **Browser Support**: WebGL 1.0 minimum requirement
- **Dependencies**: Use existing 3d-force-graph@1.79.0 without upgrades

## Risk Mitigation
- **Timeout Handling**: Progressive timeouts with clear error messages
- **Fallback Rendering**: Show meaningful errors when WebGL unavailable
- **Memory Management**: Proper cleanup of WebGL contexts on errors

## Dependencies
- 3d-force-graph library (CDN loaded)
- Neo4j backend API (/api/graph/data)
- Playwright test infrastructure
- WebGL 1.0 browser support

## Success Definition
This sprint is complete when:
1. ✅ All Playwright 3D tests pass reliably
2. ✅ 3D nodes are visually rendered and interactive
3. ✅ Console shows clear initialization progress
4. ✅ Error cases are handled gracefully

## Next Sprint Planning
After SP_022 completion:
- **SP_007**: Performance optimization for large datasets
- **SP_008**: Advanced 3D interaction patterns (VR/AR preparedness)