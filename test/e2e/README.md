# Knowledge Network Navigator - E2E Testing Suite

Comprehensive Playwright E2E tests for the Flask web demo interface validating Epic 1 user stories and SP_003 completion.

## Test Suite Overview

### Test Files Structure

```
test/e2e/
├── specs/
│   ├── main-interface.spec.ts      # Core UI and statistics testing
│   ├── database-health.spec.ts     # Database connectivity and health
│   ├── visual-regression.spec.ts   # Screenshots and cross-browser
│   ├── 3d-force-graph.spec.ts     # 3D visualization SP_004 tests ⭐️ NEW
│   ├── api-connectivity.spec.ts   # Graph API endpoint tests ⭐️ NEW
│   ├── performance-browser.spec.ts # Performance & compatibility ⭐️ NEW
│   └── 3d-visual-regression.spec.ts # 3D screenshot tests ⭐️ NEW
├── pages/
│   ├── main-page.ts               # Page Object Model
│   └── graph-page.ts              # 3D Graph Page Object ⭐️ NEW
├── fixtures/
│   └── test-data.ts              # Test data and expectations
├── setup/
│   ├── global-setup.ts           # Pre-test environment setup
│   └── global-teardown.ts        # Post-test cleanup
├── scripts/
│   └── run-3d-tests.sh           # 3D test runner script ⭐️ NEW
└── README.md                     # This file
```

## Test Categories

### 1. Visual Interface Tests (`main-interface.spec.ts`)
- **Layout validation**: Container, grid, responsive design
- **Statistics display**: Total messages, participants, accuracy
- **Sample messages**: Author, timestamp, content validation
- **Error handling**: Graceful error state display
- **Performance**: Page load times and concurrent access
- **Epic 1 validation**: All user stories US-001 through US-005

### 2. Database Health Tests (`database-health.spec.ts`)
- **Data processing health**: SP_001, SP_002, SP_003 completion
- **Neo4j integration**: Graph database connectivity
- **Qdrant integration**: Vector storage health
- **Import progress**: Large dataset handling (400k+ messages)
- **Semantic search readiness**: Prerequisites for Phase 2

### 3. Visual Regression Tests (`visual-regression.spec.ts`)
- **Screenshot testing**: Baseline comparison with threshold
- **Responsive design**: Mobile, tablet, desktop viewports
- **Cross-browser compatibility**: Chrome, Firefox, Safari
- **Accessibility**: Color contrast, font sizing
- **Performance**: Loading states and image handling

### 4. 3D Force Graph Tests (`3d-force-graph.spec.ts`) ⭐️ NEW
- **WebGL initialization**: Scene creation and WebGL support validation
- **Epic 2 US-008**: Galaxy view with real data from Neo4j
- **Epic 2 US-009**: Node interactions (hover, click, camera movement)
- **Performance validation**: 60 FPS target during interactions
- **Data integration**: Real graph data from SP_001-003 pipeline

### 5. API Connectivity Tests (`api-connectivity.spec.ts`) ⭐️ NEW
- **Graph data endpoints**: /api/graph/data, /api/graph/stats
- **Real data validation**: Neo4j connectivity and 174+ participants
- **Error handling**: Database failures and API timeouts
- **Performance**: Data loading within 5 seconds
- **Memory management**: < 200MB usage requirement

### 6. Performance & Browser Tests (`performance-browser.spec.ts`) ⭐️ NEW
- **Frame rate monitoring**: 60 FPS during zoom/pan operations
- **Memory usage**: Heap size tracking and limits
- **Cross-browser WebGL**: Chrome, Firefox, Safari compatibility
- **Responsive 3D**: Mobile, tablet, desktop viewports
- **Touch interactions**: Mobile 3D navigation

### 7. 3D Visual Regression (`3d-visual-regression.spec.ts`) ⭐️ NEW
- **3D scene screenshots**: Consistent visual rendering
- **UI overlay testing**: Controls and info panels
- **Loading states**: Initialization and error displays
- **Cross-browser visuals**: Rendering consistency
- **Responsive layouts**: 3D graph on different screen sizes

## Running Tests

### Prerequisites
- Node.js 18+ installed
- Flask server running on localhost:5001
- Playwright browsers installed

### Quick Start
```bash
# Install dependencies
npm install

# Install Playwright browsers
npx playwright install

# Run all tests
npm run test:e2e

# Run tests with UI mode (interactive)
npx playwright test --ui

# Run specific test file
npx playwright test test/e2e/specs/main-interface.spec.ts

# Run tests in headed mode (visible browser)
npx playwright test --headed

# Run tests on specific browser
npx playwright test --project=chromium

# Run 3D Force Graph tests specifically ⭐️ NEW
./test/e2e/scripts/run-3d-tests.sh

# Run individual 3D test suites
npx playwright test test/e2e/specs/3d-force-graph.spec.ts
npx playwright test test/e2e/specs/api-connectivity.spec.ts
npx playwright test test/e2e/specs/performance-browser.spec.ts
npx playwright test test/e2e/specs/3d-visual-regression.spec.ts
```

### Test Results
Results are saved in:
- `test-results/html/` - HTML report
- `test-results/results.json` - JSON results
- `test-results/artifacts/` - Screenshots and videos
- `test-results/` - Individual test artifacts

## Test Data Expectations

### Statistics Validation
Based on project roadmap and SP_003 completion:
- **Messages**: 1,000 - 500,000 (400k+ target)
- **Participants**: 100 - 1,000 (500+ target)  
- **Accuracy**: 95% - 100% (98%+ from SP_001)

### Epic 1 User Stories Validation
- **US-001**: Total message count displayed
- **US-002**: Participant count displayed
- **US-003**: Parsing accuracy shown as percentage
- **US-004**: Sample messages with metadata
- **US-005**: Validation reporting demonstrates success

### Performance Expectations
- **Page load**: < 5 seconds
- **Navigation**: < 30 seconds timeout
- **Elements**: < 10 seconds visibility
- **Screenshots**: < 5 seconds capture

## Browser Support Matrix

### Desktop Browsers
- ✅ **Chromium** (Chrome/Edge)
- ✅ **Firefox** 
- ✅ **WebKit** (Safari)

### Mobile Browsers  
- ✅ **Mobile Chrome** (Pixel 5)
- ✅ **Mobile Safari** (iPhone 12)

### Viewport Testing
- 📱 **Mobile**: 375x667
- 📱 **Tablet**: 768x1024  
- 💻 **Desktop**: 1280x720
- 🖥️ **Large**: 1920x1080

## CI/CD Integration

### GitHub Actions
```yaml
- name: Run E2E Tests
  run: |
    npm install
    npx playwright install --with-deps
    npm run test:e2e
    
- name: Upload Test Results
  uses: actions/upload-artifact@v3
  with:
    name: playwright-report
    path: test-results/
```

### Test Reporting
- **HTML Report**: Interactive results viewer
- **JSON Results**: Machine-readable test data
- **Screenshots**: Visual failure evidence
- **Videos**: Test execution recordings

## Debugging Failed Tests

### Local Debugging
```bash
# Run tests in debug mode
npx playwright test --debug

# Run specific failing test
npx playwright test --grep "should display main interface"

# Generate trace files
npx playwright test --trace on

# View trace files
npx playwright show-trace test-results/trace.zip
```

### Common Issues

1. **Server not running**: Ensure Flask server on localhost:5001
2. **Timeout errors**: Check database connectivity
3. **Screenshot differences**: Verify font/browser consistency
4. **Element not found**: Check CSS selectors in page object

## Test Maintenance

### Updating Baselines
```bash
# Update all screenshots
npx playwright test --update-snapshots

# Update specific test screenshots  
npx playwright test visual-regression.spec.ts --update-snapshots
```

### Adding New Tests
1. Create test in appropriate spec file
2. Follow Page Object Model pattern
3. Use test data from fixtures
4. Include proper assertions and logging
5. Update this README if needed

## Performance Monitoring

### Metrics Tracked
- Page load time
- Element visibility time  
- Screenshot capture time
- Database response time
- Memory usage (future)

### Performance Thresholds
- **Critical**: Page loads in < 5 seconds
- **Warning**: Page loads in 5-10 seconds  
- **Failure**: Page loads in > 10 seconds

## Contributing

### Test Writing Guidelines
1. **Follow TDD**: Write failing test first
2. **Use Page Objects**: Encapsulate element interactions
3. **Clear naming**: Descriptive test and function names
4. **Proper assertions**: Validate user-facing behavior
5. **Error handling**: Test both success and failure paths
6. **Documentation**: Comment complex test logic

### File Size Limits
Following project standards:
- **Max 150 lines per file**
- Break large files into focused modules
- Use imports for shared functionality

## Integration with Development

### Sprint Integration
- **SP_001**: HTML parsing validation
- **SP_002**: Database health monitoring  
- **SP_003**: Embedding pipeline verification
- **SP_004+**: Future 3D visualization tests

### Quality Gates
Tests must pass before:
- Pull request merge
- Sprint completion
- Production deployment
- Major feature releases