/**
 * Real Data Validation Utilities
 * 
 * Utilities for validating that real Neo4j data is displayed instead of mock patterns.
 * Provides validation functions for person names, message content, and statistical data.
 * 
 * Used by database explorer tests to verify data authenticity.
 * File size limit: 150 lines (GL-RDD requirement)
 */

// Real person names from Neo4j database (verified via MCP)
export const REAL_PERSON_NAMES = [
  'Сергей Подольский',
  'Julia Vakhidova', 
  'Ilyas Taytsenov',
  'Alexander Lapshin',
  'Alexander Bashmakov',
  'Sergey Podolskiy',
  'Pavel',
  'Yulia MY',
  'Ilya S',
  'Vladimir Smetanin',
  'Irina Lazukova',
  'Ирина',
  'K G'
];

// Mock/placeholder patterns that should NOT appear
export const MOCK_DATA_PATTERNS = [
  'Person 1',
  'Person 2', 
  'Person 3',
  'Mock message content',
  'Mock person',
  'Test data',
  'Sample message',
  'Placeholder text',
  'Lorem ipsum',
  'Test user'
];

// Real message content patterns (Russian conversation snippets)
export const REAL_MESSAGE_PATTERNS = [
  'коворкинг',
  'бизнес партнер',
  'Шелке',
  'коучинг центр',
  'прибыльный',
  'рентабельный'
];

// Expected database statistics
export const EXPECTED_STATISTICS = {
  personCount: 115,
  messageCount: 10,
  minPersonCount: 100, // Allow some margin
  minMessageCount: 5   // Allow some margin
};

/**
 * Validates that text content contains real person names, not mock patterns
 */
export function validateRealPersonNames(content: string): {
  realNamesFound: number;
  mockPatternsFound: number;
  isValid: boolean;
} {
  let realNamesFound = 0;
  let mockPatternsFound = 0;

  // Check for real person names
  for (const name of REAL_PERSON_NAMES) {
    if (content.includes(name)) {
      realNamesFound++;
    }
  }

  // Check for mock patterns (should be 0)
  for (const pattern of MOCK_DATA_PATTERNS) {
    if (content.includes(pattern)) {
      mockPatternsFound++;
    }
  }

  return {
    realNamesFound,
    mockPatternsFound,
    isValid: realNamesFound > 0 && mockPatternsFound === 0
  };
}

/**
 * Validates that message content is real conversation data, not mock placeholders
 */
export function validateRealMessageContent(content: string): {
  realPatternsFound: number;
  mockPatternsFound: number;
  isValid: boolean;
} {
  let realPatternsFound = 0;
  let mockPatternsFound = 0;

  // Check for real message patterns (Russian words/phrases)
  for (const pattern of REAL_MESSAGE_PATTERNS) {
    if (content.includes(pattern)) {
      realPatternsFound++;
    }
  }

  // Check for mock message patterns
  const mockMessagePatterns = MOCK_DATA_PATTERNS.filter(p => 
    p.includes('message') || p.includes('Mock') || p.includes('Test')
  );
  
  for (const pattern of mockMessagePatterns) {
    if (content.includes(pattern)) {
      mockPatternsFound++;
    }
  }

  return {
    realPatternsFound,
    mockPatternsFound,
    isValid: mockPatternsFound === 0
  };
}

/**
 * Validates that database statistics show real counts, not placeholder values
 */
export function validateDatabaseStatistics(statsText: string): {
  hasRealCounts: boolean;
  extractedCounts: { persons?: number; messages?: number };
  isValid: boolean;
} {
  const extractedCounts: { persons?: number; messages?: number } = {};
  
  // Extract person count
  const personMatch = statsText.match(/(\d+).*person|person.*(\d+)/i);
  if (personMatch) {
    extractedCounts.persons = parseInt(personMatch[1] || personMatch[2]);
  }

  // Extract message count  
  const messageMatch = statsText.match(/(\d+).*message|message.*(\d+)/i);
  if (messageMatch) {
    extractedCounts.messages = parseInt(messageMatch[1] || messageMatch[2]);
  }

  const hasRealCounts = (
    (extractedCounts.persons && extractedCounts.persons >= EXPECTED_STATISTICS.minPersonCount) ||
    (extractedCounts.messages && extractedCounts.messages >= EXPECTED_STATISTICS.minMessageCount)
  );

  const isValid = hasRealCounts && !statsText.includes('0 items') && !statsText.includes('No data');

  return {
    hasRealCounts: hasRealCounts || false,
    extractedCounts,
    isValid
  };
}

/**
 * Comprehensive validation of page content for real data patterns
 */
export function validatePageForRealData(pageContent: string): {
  personValidation: ReturnType<typeof validateRealPersonNames>;
  messageValidation: ReturnType<typeof validateRealMessageContent>;
  statisticsValidation: ReturnType<typeof validateDatabaseStatistics>;
  overallValid: boolean;
} {
  const personValidation = validateRealPersonNames(pageContent);
  const messageValidation = validateRealMessageContent(pageContent);
  const statisticsValidation = validateDatabaseStatistics(pageContent);

  const overallValid = (
    personValidation.isValid || 
    messageValidation.isValid ||
    statisticsValidation.isValid
  ) && (
    personValidation.mockPatternsFound === 0 &&
    messageValidation.mockPatternsFound === 0
  );

  return {
    personValidation,
    messageValidation,
    statisticsValidation,
    overallValid
  };
}

/**
 * Generate a validation report for test logging
 */
export function generateValidationReport(validation: ReturnType<typeof validatePageForRealData>): string {
  const lines = [
    '=== Data Validation Report ===',
    `Real person names found: ${validation.personValidation.realNamesFound}`,
    `Mock patterns found: ${validation.personValidation.mockPatternsFound}`,
    `Real message patterns: ${validation.messageValidation.realPatternsFound}`,
    `Statistics valid: ${validation.statisticsValidation.isValid}`,
    `Overall validation: ${validation.overallValid ? 'PASS' : 'FAIL'}`,
    '============================'
  ];
  
  return lines.join('\n');
}