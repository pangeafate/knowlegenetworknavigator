#!/bin/bash
# 3D Force Graph E2E Test Runner
# 
# Comprehensive test execution for SP_004 validation and Epic 2 completion
# Follows GL-TDD requirements with detailed reporting

set -e

echo "🌌 Knowledge Network Navigator - 3D Force Graph E2E Tests"
echo "========================================================="

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check prerequisites
echo -e "${BLUE}📋 Checking Prerequisites...${NC}"

# Check if Node.js is available
if ! command -v node &> /dev/null; then
    echo -e "${RED}❌ Node.js is required but not installed${NC}"
    exit 1
fi

# Check if npm is available
if ! command -v npm &> /dev/null; then
    echo -e "${RED}❌ npm is required but not installed${NC}"
    exit 1
fi

# Check if Flask server is running
if ! curl -s http://localhost:5001 > /dev/null; then
    echo -e "${YELLOW}⚠️  Flask server not running on port 5001${NC}"
    echo "   Starting Flask server..."
    cd /Users/sergeypodolskiy/CODEBASE/25\ 09\ 06\ Knowlege\ Network\ Navigator
    source venv/bin/activate
    FLASK_RUN_PORT=5001 python run_web_demo.py &
    SERVER_PID=$!
    echo "   Waiting for server startup..."
    sleep 5
else
    echo -e "${GREEN}✅ Flask server is running on port 5001${NC}"
fi

echo -e "${BLUE}🧪 Installing Playwright and Dependencies...${NC}"
npm install --silent
npx playwright install --with-deps > /dev/null 2>&1

echo -e "${BLUE}🚀 Running 3D Force Graph E2E Test Suite...${NC}"
echo ""

# Run different test categories
echo -e "${BLUE}1. WebGL Initialization and 3D Scene Tests${NC}"
npx playwright test test/e2e/specs/3d-force-graph.spec.ts --project=chromium --reporter=line

echo ""
echo -e "${BLUE}2. API Connectivity and Real Data Integration${NC}"
npx playwright test test/e2e/specs/api-connectivity.spec.ts --project=chromium --reporter=line

echo ""
echo -e "${BLUE}3. Performance and Cross-Browser Compatibility${NC}"
npx playwright test test/e2e/specs/performance-browser.spec.ts --reporter=line

echo ""
echo -e "${BLUE}4. Visual Regression Testing${NC}"
npx playwright test test/e2e/specs/3d-visual-regression.spec.ts --project=chromium --reporter=line

echo ""
echo -e "${BLUE}📊 Generating Comprehensive Test Report...${NC}"
npx playwright test test/e2e/specs/3d-*.spec.ts test/e2e/specs/api-*.spec.ts test/e2e/specs/performance-*.spec.ts --reporter=html --output-dir=test-results/3d-graph-tests

echo ""
echo -e "${GREEN}✅ 3D Force Graph E2E Testing Complete!${NC}"
echo ""
echo -e "${BLUE}📈 Test Results:${NC}"
echo "   • HTML Report: test-results/3d-graph-tests/index.html"
echo "   • Screenshots: test-results/artifacts/"
echo "   • Videos: test-results/artifacts/ (on failures)"
echo ""
echo -e "${BLUE}🎯 Validation Complete for:${NC}"
echo "   • SP_004: 3D Force Graph Foundation"
echo "   • Epic 2: Visual Exploration (US-008, US-009)"
echo "   • Performance: 60 FPS target validation"
echo "   • Cross-browser: Chrome, Firefox, Safari"
echo "   • API Integration: Real data loading"
echo ""

# Cleanup server if we started it
if [ ! -z "$SERVER_PID" ]; then
    echo -e "${YELLOW}🧹 Cleaning up Flask server...${NC}"
    kill $SERVER_PID 2>/dev/null || true
fi

echo -e "${GREEN}🎉 All tests completed successfully!${NC}"