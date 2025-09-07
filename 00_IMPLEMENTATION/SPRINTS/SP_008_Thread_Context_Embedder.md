# Sprint Plan: SP_008_Thread_Context_Embedder

## Sprint Information

**Sprint ID:** SP_008  
**Sprint Name:** Thread Context Embedder  
**Duration:** 3 days (September 6-8, 2025)  
**Sprint Type:** Embedding Enhancement Sprint  
**Priority:** P1 - Core Feature  

## Sprint Goal

Implement thread-level embedding generation for conversation sequences with participant contribution weighting and conversational context extraction, building on SP_001 reply chains to create comprehensive thread summaries for semantic search.

## Scope

### In Scope
1. **ThreadEmbedding Dataclass**
   - Thread-level vector representation
   - Participant contribution metrics
   - Thread summary and context

2. **ThreadEmbedder Service**  
   - Process ChatSession and Message sequences
   - Generate thread summaries with conversational context
   - Weight participant contributions by message count and engagement
   - Create contextual embeddings using LaBSE encoder

3. **Thread Analysis Features**
   - Thread summary generation from message sequences
   - Participant contribution weighting algorithms
   - Conversational dynamics analysis
   - Integration with existing ChatSession domain model

### Out of Scope
- Real-time thread embedding updates
- Advanced NLP topic extraction (deferred to later sprints)
- Thread relationship analysis across multiple sessions
- Performance optimization for large datasets

## Technical Approach (GL-RDD Architecture)

### Implementation Structure

```
src/infrastructure/embeddings/generators/
├── thread_embedder.py         # Main ThreadEmbedder class (max 150 lines)
└── thread_embedding.py        # ThreadEmbedding dataclass (max 150 lines)

test/unit/embeddings/
└── test_thread_embedder.py    # Comprehensive TDD tests (max 150 lines)
```

### Key Design Decisions

1. **Dependency Injection**: ThreadEmbedder takes LaBSEEncoder as dependency
2. **Immutable DataClass**: ThreadEmbedding follows domain entity patterns
3. **Conversation Context**: Focus on thread-level semantics vs individual messages
4. **Participant Weighting**: Algorithm based on message count and reply engagement
5. **Integration**: Works with existing ChatSession and Message domain models

## Testing Strategy (GL-TDD)

### Test Coverage Targets
- Unit Test Coverage: 100%
- Thread Processing Accuracy: 95%
- Edge Case Handling: Complete

### Critical Test Cases

```python
# Core functionality tests
def test_thread_embedding_creation():
    """ThreadEmbedding should validate and store thread context"""
    
def test_embed_thread_with_chat_session():
    """embed_thread should process ChatSession and Messages into ThreadEmbedding"""
    
def test_create_thread_summary():
    """Thread summary should capture conversational context"""
    
def test_weight_participant_contributions():
    """Participant weighting should reflect message count and engagement"""
    
def test_thread_embedder_with_labse_encoder():
    """ThreadEmbedder should integrate with existing LaBSE encoder"""

# Edge cases and validation
def test_empty_message_list():
    """Should handle empty message sequences gracefully"""
    
def test_single_participant_thread():
    """Should handle threads with only one participant"""
    
def test_encoder_dependency_validation():
    """Should validate LaBSE encoder dependency"""
```

## Task Breakdown

### Phase 1: TDD Foundation (Day 1)
- [ ] T1.1: Write failing tests for ThreadEmbedding dataclass (45 min)
- [ ] T1.2: Implement ThreadEmbedding with validation (1 hour) 
- [ ] T1.3: Write failing tests for ThreadEmbedder constructor (30 min)
- [ ] T1.4: Implement ThreadEmbedder with LaBSE dependency (45 min)

### Phase 2: Core Methods (Day 2)
- [ ] T2.1: Write failing tests for create_thread_summary (45 min)
- [ ] T2.2: Implement thread summary generation (1.5 hours)
- [ ] T2.3: Write failing tests for weight_participant_contributions (30 min)
- [ ] T2.4: Implement participant weighting algorithm (1 hour)

### Phase 3: Integration (Day 3) 
- [ ] T3.1: Write failing tests for embed_thread method (1 hour)
- [ ] T3.2: Implement embed_thread with ChatSession integration (1.5 hours)
- [ ] T3.3: Integration tests with existing domain models (1 hour)
- [ ] T3.4: Validation and edge case testing (30 min)

## Success Criteria

### Functional Requirements
- ✓ ThreadEmbedding dataclass with proper validation
- ✓ ThreadEmbedder processes ChatSession and Message sequences
- ✓ Thread summaries capture conversational context effectively
- ✓ Participant contribution weighting reflects engagement levels
- ✓ Integration with existing LaBSE encoder and domain models

### Non-Functional Requirements
- ✓ No file exceeds 150 lines of code
- ✓ 100% test-driven development approach
- ✓ Clean architecture with clear dependencies
- ✓ Processing time < 1 second per thread
- ✓ Memory efficient for typical thread sizes

### Quality Metrics
- Code coverage = 100%
- All type hints properly defined
- Clean separation of concerns
- No circular dependencies

## Implementation Details

### ThreadEmbedding Dataclass
```python
@dataclass(frozen=True)
class ThreadEmbedding:
    thread_id: str
    thread_summary: str
    participant_weights: Dict[str, float]
    message_count: int
    vector: List[float]
    chat_session_name: str
```

### ThreadEmbedder Core Methods
```python
class ThreadEmbedder:
    def __init__(self, encoder: LaBSEEncoder)
    def embed_thread(self, chat_session: ChatSession, messages: List[Message]) -> ThreadEmbedding
    def create_thread_summary(self, messages: List[Message]) -> str
    def weight_participant_contributions(self, messages: List[Message]) -> Dict[str, float]
```

## Dependencies

### Technical Dependencies
- Existing LaBSE encoder from SP_003
- ChatSession and Message domain entities from SP_001
- ThreadVector model from database layer
- Python typing for type hints

### Data Dependencies  
- Valid ChatSession instances
- Message sequences with reply chains
- Participant information from domain models

## Definition of Done

A task is considered complete when:
1. All tests written and passing (TDD)
2. Code follows 150-line limit
3. Integration with existing domain models works
4. Thread processing accuracy validated
5. Performance meets requirements
6. Documentation complete

## Notes

- This sprint builds directly on SP_001 reply chains and SP_003 LaBSE encoder
- Focus on conversational context rather than individual message semantics
- Participant weighting algorithm should be simple but effective
- Thread summaries should capture the essence of conversations
- Design for future integration with topic extraction in later sprints