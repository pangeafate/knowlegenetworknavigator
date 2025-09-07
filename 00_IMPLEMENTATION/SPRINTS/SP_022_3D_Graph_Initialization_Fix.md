# Sprint 022: 3D Graph Initialization Fix

## Overview
Fix JavaScript initialization timing issues in the 3D force graph visualization that are causing Playwright tests to fail. The core problem is that scene objects are not exposed to the global window object when tests run, preventing proper test execution.

## Problem Analysis

### Current Issues
1. **Timing Race Condition**: 3D scene objects (`window.graph3d.scene`, `window.graph3d.renderer`, `window.graph3d.camera`) are undefined when tests run
2. **Async Flow Breakdown**: API data loads successfully, but scene creation doesn't wait for data
3. **Global Object Exposure**: Scene objects not properly exposed to window for testing
4. **Invisible Nodes**: WebGL context works but no 3D nodes render visually

### Root Cause
The initialization sequence lacks proper async coordination:
- API data loading happens independently
- 3D scene creation starts before data is available  
- Global object exposure happens before scene is fully initialized
- No proper await/Promise chain tying everything together

## Technical Requirements

### 1. JavaScript Async Flow Fix
- Implement proper Promise-based initialization sequence
- Ensure data loading completes before scene creation
- Add proper error handling with try/catch blocks
- Use async/await instead of callback patterns

### 2. Scene Object Exposure  
- Expose `window.graph3d.scene`, `window.graph3d.renderer`, `window.graph3d.camera` AFTER full initialization
- Add initialization completion event/flag for tests to wait on
- Ensure objects are available synchronously once exposed

### 3. Visual Rendering Fix
- Debug why nodes don't render despite API data being available
- Ensure 3d-force-graph properly creates visible nodes
- Verify force simulation starts correctly
- Fix any WebGL context or Three.js compatibility issues

### 4. Test Integration
- Make US-008 and US-009 tests pass
- Ensure tests can reliably wait for full initialization
- Add debugging helpers for test troubleshooting

## Implementation Strategy

### Phase 1: API Data Loading (data-controller.js)
```javascript
// Convert to async/await pattern
async loadGraphData() {
    try {
        const response = await fetch('/api/graph-data');
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const data = await response.json();
        return this.validateAndCleanData(data);
    } catch (error) {
        console.error('Data loading failed:', error);
        throw error;
    }
}
```

### Phase 2: Scene Creation (graph-manager.js)  
```javascript
// Proper initialization sequence
async initializeGraph(data) {
    this.validateData(data);
    await this.createScene(data);
    await this.startForceSimulation();
    this.exposeGlobalObjects();
    this.dispatchInitializationComplete();
}
```

### Phase 3: Coordination (graph.html)
```javascript
// Main initialization coordinator
async function initializeVisualization() {
    try {
        const dataController = new DataController();
        const data = await dataController.loadGraphData();
        
        const graphManager = new GraphManager();
        await graphManager.initializeGraph(data);
        
        console.log('3D Graph fully initialized');
    } catch (error) {
        console.error('Initialization failed:', error);
        // Show user-friendly error message
    }
}
```

## File Modifications Required

### `/src/presentation/web/templates/graph.html`
- Replace synchronous initialization with async coordinator
- Add proper error handling and loading states
- Ensure DOMContentLoaded waits for full async initialization

### `/src/presentation/web/static/js/graph-manager.js` 
- Convert to async/await pattern
- Add proper scene object exposure timing
- Implement initialization completion signaling
- Fix node rendering issues

### `/src/presentation/web/static/js/data-controller.js`
- Convert fetch calls to async/await
- Add proper error handling and validation
- Return clean, validated data structures

## Success Criteria

### Functional Requirements ✅
- [ ] API endpoint returns proper JSON data (already working)
- [ ] WebGL context initializes correctly (already working) 
- [ ] 3D nodes are visible in browser
- [ ] Scene objects are available at window.graph3d.*
- [ ] Tests can wait for initialization completion

### Technical Requirements ✅
- [ ] All async operations use async/await patterns
- [ ] Proper error handling with user feedback
- [ ] No race conditions in initialization
- [ ] Files remain under 200 lines (GL-RDD compliance)

### Testing Requirements ✅
- [ ] US-008 test passes (WebGL initialization)
- [ ] US-009 test passes (Scene object availability)
- [ ] All existing tests continue to pass
- [ ] Visual regression tests show rendered nodes

## Risk Mitigation

### Performance Risks
- Large datasets may cause initialization delays
- **Mitigation**: Add loading progress indicators, consider data pagination

### Browser Compatibility  
- WebGL support varies across browsers/devices
- **Mitigation**: Add WebGL capability detection, graceful fallbacks

### Testing Reliability
- Async timing can still cause flaky tests  
- **Mitigation**: Implement explicit wait conditions, avoid hardcoded timeouts

## Timeline Estimate
- **Phase 1 (Data Loading)**: 2 hours
- **Phase 2 (Scene Creation)**: 3 hours  
- **Phase 3 (Coordination)**: 2 hours
- **Testing & Debugging**: 2 hours
- **Total**: 9 hours

## Definition of Done
1. All Playwright tests pass consistently
2. 3D nodes are visible when opening /graph in browser
3. No console errors during initialization  
4. Code follows async/await best practices
5. Files remain under 200 lines each
6. Documentation updated with new async patterns