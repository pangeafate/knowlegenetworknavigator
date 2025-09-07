#!/bin/bash

# Debug Graph Initialization Test Runner
# 
# This script runs the Playwright tests to debug the "spinning forever" issue
# on the graph page at localhost:5002/graph

echo "🚀 Graph Initialization Debug Test Runner"
echo "=========================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if server is running on port 5002
echo -e "${YELLOW}Checking if Flask server is running on port 5002...${NC}"
if curl -s http://localhost:5002 > /dev/null; then
    echo -e "${GREEN}✅ Server is running on port 5002${NC}"
else
    echo -e "${RED}❌ Server is NOT running on port 5002${NC}"
    echo ""
    echo "Please start the Flask server first:"
    echo '  cd "/Users/sergeypodolskiy/CODEBASE/25 09 06 Knowlege Network Navigator"'
    echo '  python -c "from src.presentation.web.app import create_app; app = create_app(); app.run(debug=True, host='\''0.0.0.0'\'', port=5002)"'
    echo ""
    exit 1
fi

# Check API endpoint
echo -e "${YELLOW}Checking API endpoint...${NC}"
if curl -s http://localhost:5002/api/graph/data > /dev/null; then
    echo -e "${GREEN}✅ API endpoint is accessible${NC}"
else
    echo -e "${RED}❌ API endpoint is not accessible${NC}"
    echo "This may be part of the problem we're debugging."
fi

echo ""

# Create test results directory
mkdir -p test-results

# Run the debug tests
echo -e "${YELLOW}Running Playwright debug tests...${NC}"
echo ""

npx playwright test --config=playwright.debug.config.ts --headed

echo ""
echo -e "${GREEN}🔍 Debug test completed!${NC}"
echo ""
echo "📋 Results Summary:"
echo "  - HTML Report: test-results/debug-html/index.html"
echo "  - JSON Report: test-results/debug-results.json"
echo "  - Screenshots: test-results/debug-artifacts/"
echo "  - Videos: test-results/debug-artifacts/"
echo ""
echo "📸 Key Debug Screenshots:"
echo "  - debug-graph-initial-state.png - Initial page load"
echo "  - debug-graph-after-network-idle.png - After network stabilizes"
echo "  - debug-spinner-check.png - Spinner detection"
echo "  - debug-after-spinner-wait.png - After waiting for spinner"
echo "  - debug-canvas-check.png - Canvas element inspection"
echo "  - debug-final-state.png - Final state"
echo ""
echo -e "${YELLOW}💡 Next Steps:${NC}"
echo "1. Open the HTML report to see detailed results"
echo "2. Review the screenshots to understand the current state"
echo "3. Check the browser console output in the test logs"
echo "4. Use the findings to identify the root cause of the spinning issue"
echo ""
echo "To view the HTML report:"
echo "  open test-results/debug-html/index.html"
echo ""