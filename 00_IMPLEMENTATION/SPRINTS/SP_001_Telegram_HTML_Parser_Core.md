# Sprint Plan: SP_001_Telegram_HTML_Parser_Core

## Sprint Information

**Sprint ID:** SP_001  
**Sprint Name:** Telegram HTML Parser Core  
**Duration:** 7 days (September 6-13, 2025)  
**Sprint Type:** Foundation Sprint  
**Priority:** P0 - Critical Path  

## Sprint Goal

Establish the core parsing infrastructure for extracting structured message data from Telegram HTML exports, focusing initially on two sample files (messages.html and messages2.html) with 98% extraction accuracy while following GL-RDD architecture and TDD principles.

## Scope

### In Scope
1. **HTML Structure Analysis**
   - Parse page_header with group name ("BCG CIS Club")
   - Extract message container hierarchy (page_body > history)
   - Handle pagination links between HTML files

2. **Message Type Processing**
   - Service messages (class="message service")
   - Regular user messages (class="message default clearfix")
   - Date separator messages (id="message-N" format)

3. **Data Extraction Features**
   - Message IDs (sequential and negative date markers)
   - Timestamps (UTC+02:00 format)
   - User information (name, initials, userpic data)
   - Message text content (including HTML entities)
   - Reply chains (reply_to references)
   - Links and media references

### Out of Scope
- Processing more than 2 specified HTML files
- External CSS/JS file parsing
- Media file downloads
- Real-time streaming processing
- Database persistence (deferred to SP_002)

## Technical Approach (GL-RDD Architecture)

### Layer Structure

```
src/
├── domain/
│   ├── entities/
│   │   ├── message.py         # Message entity (max 150 lines)
│   │   ├── user.py            # User entity (max 150 lines)
│   │   └── conversation.py    # Conversation entity (max 150 lines)
│   └── value_objects/
│       ├── message_id.py      # MessageID value object
│       ├── timestamp.py       # Timestamp value object
│       └── message_type.py    # MessageType enum
├── application/
│   ├── services/
│   │   ├── parser_service.py  # Orchestration service (max 150 lines)
│   │   └── validator_service.py # Validation service (max 150 lines)
│   └── ports/
│       ├── parser_port.py     # Parser interface
│       └── storage_port.py    # Storage interface (future use)
├── infrastructure/
│   ├── parsers/
│   │   ├── html_parser.py     # BeautifulSoup implementation (max 150 lines)
│   │   └── message_extractor.py # Message extraction logic (max 150 lines)
│   └── adapters/
│       └── file_reader.py     # File system adapter (max 150 lines)
└── tests/
    ├── unit/
    │   ├── test_message.py
    │   ├── test_parser_service.py
    │   └── test_html_parser.py
    ├── integration/
    │   └── test_end_to_end.py
    └── fixtures/
        └── sample_messages.html

```

### Key Design Decisions

1. **Parser Strategy Pattern**: Separate parsers for service vs user messages
2. **Value Objects**: Immutable objects for IDs and timestamps
3. **Port-Adapter Pattern**: Abstract HTML parsing implementation
4. **Builder Pattern**: For complex Message entity construction
5. **Repository Pattern**: Future-ready interface for data persistence

## Testing Strategy (GL-TDD)

### Test Coverage Targets
- Unit Test Coverage: 95%
- Integration Test Coverage: 85%
- Message Extraction Accuracy: 98%

### Test Pyramid

```
        /\
       /  \  E2E Tests (2)
      /____\ 
     /      \ Integration Tests (5)
    /________\
   /          \ Unit Tests (25+)
  /____________\
```

### TDD Workflow for Each Component

1. **Red Phase**: Write failing test for specific behavior
2. **Green Phase**: Implement minimal code to pass
3. **Refactor Phase**: Clean up while maintaining green tests

### Critical Test Cases

```python
# Example test structure
def test_service_message_extraction():
    """Service messages should extract action and actor"""
    html = '<div class="message service" id="message2">...</div>'
    # Assert extraction of join/leave events

def test_user_message_with_reply():
    """User messages should preserve reply chain references"""
    # Assert reply_to links are captured

def test_timestamp_parsing():
    """Timestamps should convert to UTC datetime"""
    # Assert "29.10.2019 10:34:17 UTC+02:00" -> datetime object

def test_message_id_continuity():
    """Message IDs should maintain sequence across files"""
    # Assert messages2.html continues from messages.html
```

## Task Breakdown

### Day 1: Foundation & Testing Setup
- [ ] T1.1: Create project structure with src/ folders (30 min)
- [ ] T1.2: Set up pytest configuration and fixtures (45 min)
- [ ] T1.3: Write failing tests for Message entity (1 hour)
- [ ] T1.4: Implement Message entity with TDD (2 hours)
- [ ] T1.5: Write failing tests for value objects (1 hour)
- [ ] T1.6: Implement value objects with TDD (2 hours)

### Day 2: Domain Layer Completion
- [ ] T2.1: Write tests for User entity (45 min)
- [ ] T2.2: Implement User entity (1.5 hours)
- [ ] T2.3: Write tests for Conversation entity (45 min)
- [ ] T2.4: Implement Conversation entity (1.5 hours)
- [ ] T2.5: Domain layer integration tests (2 hours)

### Day 3: Parser Infrastructure
- [ ] T3.1: Write tests for HTML parser interface (1 hour)
- [ ] T3.2: Implement BeautifulSoup parser (2 hours)
- [ ] T3.3: Write tests for message extractor (1 hour)
- [ ] T3.4: Implement service message extraction (2 hours)
- [ ] T3.5: Implement user message extraction (2 hours)

### Day 4: Application Services
- [ ] T4.1: Write tests for parser service (1 hour)
- [ ] T4.2: Implement parser orchestration (2 hours)
- [ ] T4.3: Write tests for validator service (1 hour)
- [ ] T4.4: Implement validation logic (2 hours)
- [ ] T4.5: Service layer integration tests (2 hours)

### Day 5: File Processing & Edge Cases
- [ ] T5.1: Write tests for file reader adapter (45 min)
- [ ] T5.2: Implement file reading with encoding handling (1.5 hours)
- [ ] T5.3: Handle Russian/English content tests (1 hour)
- [ ] T5.4: Implement Unicode/emoji handling (2 hours)
- [ ] T5.5: Edge case testing (malformed HTML) (2 hours)

### Day 6: Integration & Accuracy Testing
- [ ] T6.1: End-to-end test for messages.html (2 hours)
- [ ] T6.2: End-to-end test for messages2.html (2 hours)
- [ ] T6.3: Accuracy measurement implementation (2 hours)
- [ ] T6.4: Performance benchmarking (1 hour)

### Day 7: Optimization & Documentation
- [ ] T7.1: Refactor for 150-line limit compliance (2 hours)
- [ ] T7.2: Performance optimization (2 hours)
- [ ] T7.3: API documentation (1 hour)
- [ ] T7.4: Final accuracy validation (1 hour)
- [ ] T7.5: Sprint retrospective documentation (1 hour)

## Success Criteria

### Functional Requirements
- ✓ Successfully parse both messages.html and messages2.html
- ✓ Extract 98% of messages accurately
- ✓ Handle all message types (service, user, date markers)
- ✓ Preserve message relationships (replies, threads)
- ✓ Correctly parse timestamps and user information

### Non-Functional Requirements
- ✓ No file exceeds 150 lines of code
- ✓ All tests written before implementation (TDD)
- ✓ Clean architecture with clear layer boundaries
- ✓ Processing time < 2 seconds per file
- ✓ Memory usage < 100MB for both files

### Quality Metrics
- Code coverage > 95%
- Cyclomatic complexity < 10 per method
- No critical linting errors
- All type hints properly defined

## Risks and Mitigations

### Risk Matrix

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| HTML structure variations | Medium | High | Create flexible CSS selector strategy |
| Unicode/encoding issues | High | Medium | Use proper encoding detection, test with actual data |
| Message ID discontinuity | Low | High | Implement ID mapping between files |
| Performance with large files | Medium | Medium | Use streaming parser if needed |
| 150-line limit constraints | High | Low | Plan modular design upfront |

### Contingency Plans

1. **If accuracy < 98%**: Focus on most common message types first
2. **If performance issues**: Implement lazy loading for large files
3. **If structure varies**: Create adapter pattern for different formats
4. **If TDD slows progress**: Timebox test writing to 25% of task time

## Dependencies

### Technical Dependencies
- Python 3.9+
- BeautifulSoup4 for HTML parsing
- pytest for testing framework
- Optional: lxml for faster parsing

### Data Dependencies
- messages.html (666KB)
- messages2.html (762KB)
- Both files must remain unchanged during sprint

## Definition of Done

A task is considered complete when:
1. All tests are written and passing
2. Code follows GL-RDD architecture
3. File size < 150 lines
4. Code review completed
5. Documentation updated
6. Integration tests passing
7. Accuracy metrics met (98%)

## Sprint Deliverables

1. **Core Parser Module**: Fully functional HTML parser for Telegram exports
2. **Test Suite**: Comprehensive tests with >95% coverage
3. **Documentation**: API docs and usage examples
4. **Metrics Report**: Accuracy and performance benchmarks
5. **Architecture Diagram**: Visual representation of module structure

## Notes

- This sprint establishes the foundation for the entire Knowledge Network Navigator
- Focus on correctness over performance in this iteration
- Maintain flexibility for future message format variations
- Consider future needs for real-time processing in design decisions