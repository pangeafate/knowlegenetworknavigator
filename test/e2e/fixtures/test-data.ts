/**
 * Test Data Fixtures for E2E Tests
 * 
 * Provides expected test data for validating the Flask interface.
 * Based on Epic 1 user stories and SP_003 embedding pipeline completion.
 */

export interface ExpectedStatistics {
  minTotalMessages: number;
  maxTotalMessages: number;
  minParticipants: number;
  maxParticipants: number;
  minAccuracy: number;
  maxAccuracy: number;
}

export interface TestScenario {
  name: string;
  description: string;
  expectedStats: ExpectedStatistics;
  shouldHaveMessages: boolean;
}

/**
 * Expected statistics based on completed SP_001, SP_002, SP_003
 */
export const EXPECTED_STATS: ExpectedStatistics = {
  // Based on project roadmap: 400,000+ messages processed
  minTotalMessages: 1000,
  maxTotalMessages: 500000,
  
  // Based on project roadmap: 500+ unique contributors
  minParticipants: 100,
  maxParticipants: 1000,
  
  // Based on SP_001 completion: 98%+ extraction accuracy
  minAccuracy: 95.0,
  maxAccuracy: 100.0,
};

/**
 * Test scenarios for different interface states
 */
export const TEST_SCENARIOS: TestScenario[] = [
  {
    name: 'successful_data_processing',
    description: 'Normal operation with processed data from SP_003',
    expectedStats: EXPECTED_STATS,
    shouldHaveMessages: true,
  },
  {
    name: 'empty_data_state',
    description: 'Graceful handling of no data',
    expectedStats: {
      minTotalMessages: 0,
      maxTotalMessages: 0,
      minParticipants: 0,
      maxParticipants: 0,
      minAccuracy: 0,
      maxAccuracy: 100,
    },
    shouldHaveMessages: false,
  },
];

/**
 * Expected UI elements for Epic 1 user stories validation
 */
export const EXPECTED_UI_ELEMENTS = {
  title: 'Parsing Results Demo',
  mainHeading: '📊 Parsing Results Demo',
  sampleMessagesHeading: '💬 Sample Messages',
  
  // Statistics cards labels
  statsLabels: {
    totalMessages: 'Total Messages',
    participants: 'Participants', 
    accuracy: 'Parsing Accuracy',
  },
  
  // CSS selectors for validation
  selectors: {
    container: '.container',
    statsGrid: '.stats-grid',
    statCards: '.stat-card',
    statNumbers: '.stat-number',
    statLabels: '.stat-label',
    messagesSection: '.messages',
    messageElements: '.message',
    messageAuthor: '.message-author',
    messageTime: '.message-time',
    messageContent: '.message-content',
    errorSection: '.error',
  },
};

/**
 * Performance expectations
 */
export const PERFORMANCE_EXPECTATIONS = {
  pageLoadTime: 5000, // 5 seconds max
  navigationTimeout: 30000, // 30 seconds max
  elementTimeout: 10000, // 10 seconds max
};

/**
 * Visual validation thresholds
 */
export const VISUAL_VALIDATION = {
  // Screenshot comparison threshold
  threshold: 0.1,
  
  // Expected colors (CSS color values)
  colors: {
    primaryBlue: '#3498db',
    darkGray: '#2c3e50',
    lightGray: '#7f8c8d',
    background: '#f5f5f5',
    error: '#e74c3c',
    success: '#27ae60',
  },
  
  // Layout expectations
  layout: {
    containerMaxWidth: '1200px',
    statCardMinWidth: '200px',
    gridGap: '20px',
  },
};

/**
 * Test data for Epic 1 user story validation
 */
export const EPIC_1_USER_STORIES = {
  'US-001': {
    story: 'As a user, I want to see total message count',
    validation: 'Total Messages statistic is displayed and > 0',
  },
  'US-002': {
    story: 'As a user, I want to see participant count', 
    validation: 'Participants statistic is displayed and > 0',
  },
  'US-003': {
    story: 'As a user, I want to see parsing accuracy',
    validation: 'Parsing Accuracy is displayed as percentage >= 95%',
  },
  'US-004': {
    story: 'As a user, I want to see sample processed messages',
    validation: 'Sample messages are displayed with author, time, content',
  },
  'US-005': {
    story: 'As a user, I want to see validation reporting',
    validation: 'Statistics demonstrate successful data processing',
  },
};

/**
 * Browser compatibility test matrix
 */
export const BROWSER_MATRIX = [
  { name: 'chromium', displayName: 'Chrome' },
  { name: 'firefox', displayName: 'Firefox' },
  { name: 'webkit', displayName: 'Safari' },
];

/**
 * Mobile device test matrix
 */
export const MOBILE_MATRIX = [
  { name: 'mobile-chrome', displayName: 'Mobile Chrome' },
  { name: 'mobile-safari', displayName: 'Mobile Safari' },
];

/**
 * Test timeouts for different operations
 */
export const TIMEOUTS = {
  page_load: 30000,
  element_visible: 10000,
  network_idle: 30000,
  screenshot: 5000,
  api_response: 10000,
};