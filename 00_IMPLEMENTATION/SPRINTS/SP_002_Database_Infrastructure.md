# Sprint SP_002: Database Infrastructure & Data Import Pipeline

## Sprint Goal

Build complete data import pipeline to transform parsed Telegram messages from SP_001 into Neo4j graph entities and Qdrant vector storage, achieving 10k messages/minute import rate while maintaining 100% data integrity.

## Sprint Details
- **Duration:** September 13-19, 2025 (7 days)
- **Epic:** Epic 1 - Data Processing & Import  
- **Features:** F-016 to F-020
- **Story Points:** 35 points
- **Status:** In Progress

## Features
- F-016: Data transformation layer (domain entities → database format)
- F-017: Neo4j graph import with relationship preservation  
- F-018: Qdrant vector import with metadata linking
- F-019: Batch processing for performance (10k msgs/minute target)
- F-020: Migration service orchestration with error handling

## Technical Approach

### Data Flow Architecture
```
Parsed Messages (SP_001) 
    ↓
DataTransformer (maps domain → DB entities)
    ↓
BatchProcessor (groups for efficiency)
    ├─→ GraphImporter → Neo4j (nodes & relationships)
    └─→ VectorImporter → Qdrant (embeddings + metadata)
```

### Component Design
Following GL-RDD principles (max 150 lines per file):

1. **DataTransformer**: Maps domain.entities → database formats
2. **GraphImporter**: Handles Neo4j bulk imports using existing integration
3. **VectorImporter**: Manages Qdrant storage with placeholder embeddings  
4. **BatchProcessor**: Optimizes throughput with configurable batch sizes
5. **DataMigrationService**: Orchestrates end-to-end import process

### Performance Strategy
- Batch Neo4j imports using UNWIND queries (1000 nodes/batch)
- Parallel Qdrant uploads with connection pooling
- Memory-efficient streaming for large datasets
- Progress tracking with rollback capability

## Success Criteria
- [ ] Transform 1,478 SP_001 messages with 100% accuracy
- [ ] Import rate exceeds 10,000 messages/minute  
- [ ] All Neo4j relationships preserved (Person→Message, Message→Thread)
- [ ] Qdrant vectors stored with correct metadata linking
- [ ] Zero data loss during import process
- [ ] Comprehensive error handling and recovery
- [ ] 100% test coverage for all components

## Deliverables

| Component | Purpose | Test Coverage | Performance Target |
|-----------|---------|---------------|-------------------|
| DataTransformer | Domain → DB mapping | 100% unit tests | < 1ms per message |
| GraphImporter | Neo4j bulk import | Integration tests | 10k nodes/minute |
| VectorImporter | Qdrant storage | Integration tests | 5k vectors/minute |
| BatchProcessor | Efficient processing | Performance tests | Configurable batching |
| MigrationService | End-to-end orchestration | E2E tests | Complete pipeline |

## Technical Implementation

### Database Schema Alignment
```python
# Neo4j Nodes (using existing node_models.py)
PersonNode: {id, name, first_seen, last_seen, message_count}
MessageNode: {id, content, timestamp, type, language, thread_id}
ThreadNode: {id, title, started_at, participant_count}

# Relationships
(Person)-[:SENT]->(Message)
(Message)-[:REPLIED_TO]->(Message) 
(Message)-[:BELONGS_TO]->(Thread)
(Person)-[:PARTICIPATED_IN]->(Thread)
```

### Qdrant Collections
```python
# Using existing vector_models.py structure
messages_collection: {
    vector: [768-dim placeholder zeros],
    payload: {message_id, person_id, thread_id, content, timestamp}
}

persons_collection: {
    vector: [768-dim aggregated placeholder],
    payload: {person_id, name, message_count, topics}
}
```

## File Structure
```
src/infrastructure/importers/
├── __init__.py
├── data_transformer.py       # Domain entity mapping
├── graph_importer.py         # Neo4j integration  
├── vector_importer.py        # Qdrant integration
└── batch_processor.py        # Batch optimization

src/application/services/
└── data_migration_service.py # Orchestration service

test/integration/importers/
├── test_data_transformer.py
├── test_graph_importer.py  
├── test_vector_importer.py
├── test_batch_processor.py
└── test_migration_service.py
```

## Dependencies
- **Internal:** Existing domain entities, Neo4j/Qdrant integration layers
- **External:** neo4j-driver, qdrant-client, pandas for data manipulation
- **Test Data:** 1,478 messages from SP_001 parser output

## Risks & Mitigations
- **Risk:** Neo4j performance degradation with large batches
  - **Mitigation:** Configurable batch sizes, connection pooling
- **Risk:** Memory exhaustion with 400k+ messages  
  - **Mitigation:** Streaming processing, garbage collection
- **Risk:** Data integrity issues during parallel imports
  - **Mitigation:** Transaction boundaries, rollback mechanisms

## Testing Strategy
- **Unit Tests:** Each component isolated with mocks (100% coverage)
- **Integration Tests:** Real database connections with test containers
- **Performance Tests:** Benchmark against 10k messages/minute target
- **E2E Tests:** Complete pipeline with SP_001 parser output

## Definition of Done
- All components implemented following GL-TDD (tests first)
- Import pipeline processes 1,478 test messages successfully
- Performance benchmarks meet or exceed targets
- Integration with existing Neo4j/Qdrant layers confirmed
- Code review completed with < 150 lines per file
- Documentation updated in PROJECT_ROADMAP.md and PROGRESS.md