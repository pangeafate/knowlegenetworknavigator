# Complete Telegram to Neo4j+Qdrant Processing Pipeline

## System Architecture Overview

**Data Flow**: HTML Files → Parser → Structured Data → Parallel Loading → Neo4j (Graph) + Qdrant (Vectors) → Query API → 3D Visualization

**Key Principles**:

- Generate embeddings during initial processing, not after
- Maintain synchronized IDs across both databases
- Use Claude API sparingly for high-value analysis only
- Process messages in batches to manage memory

## ID Strategy (Critical for Synchronization)

**Message ID Format**: `{file_number}_{line_number}_{timestamp_unix}`

- Example: `file_03_12450_1679564820`

**Person ID Format**: `{exact_name_as_in_html}`

- Example: `Alex Tuz` (no normalization)

**Thread ID Format**: `thread_{first_message_id}`

- Example: `thread_file_03_12450_1679564820`

**Vector ID Format**: Same as Message ID for messages, Person ID for person profiles

## Phase 1: HTML Analysis and Parser Development

**Duration**: 2 days  
**Goal**: Build robust parser handling all message types

**Tasks for coding agent**:

1. Analyze 3 sample HTML files (beginning, middle, end of date range)
    
2. Identify all HTML patterns:
    
    - Regular messages: `**Author Name**\nMessage content`
    - Timestamps: `DD Month YYYY` and `HH:MM`
    - Replies: `In reply to this message`
    - Reactions: Emoji lines with counts
    - System events: `User joined group by link`
    - Forwarded messages: `**Original Author DD.MM.YYYY HH:MM:SS**`
3. Build parser outputting structured JSON:
    

```json
{
  "file_id": "file_03",
  "messages": [{
    "id": "file_03_12450_1679564820",
    "author": "Alex Tuz",
    "timestamp": "2023-03-23T06:46:00Z",
    "content": "Message text here",
    "type": "reply",
    "reply_to_id": "file_03_12445_1679564700",
    "reactions": [{"emoji": "👍", "count": 5}],
    "language": "ru"
  }]
}
```

4. Validate parser accuracy:
    - Test on 100 random messages
    - Verify 98%+ extraction rate
    - Check timestamp consistency
    - Ensure reaction counts match

## Phase 2: Full Data Extraction

**Duration**: 2 days  
**Goal**: Process all 40 HTML files

**Tasks**:

1. Run parser on all 40 files sequentially
    
2. Store output in structured JSON files (one per HTML)
    
3. Generate extraction report per file:
    
    - Messages extracted
    - Date range
    - Unique participants
    - Reactions count
    - Reply percentage
4. Combine into master dataset:
    
    - Create participant registry
    - Build message timeline
    - Log parsing errors

**Expected output**: 200,000-400,000 messages

## Phase 3: Embedding Generation

**Duration**: 2 days  
**Goal**: Create all vector representations

**Embedding Model Selection**:

- Use `sentence-transformers/LaBSE` for multilingual support
- 768-dimensional vectors
- Run locally to avoid API costs

**Tasks**:

1. Generate message embeddings:
    
    - Process in batches of 1000
    - Include message content only (not metadata)
    - Save as HDF5 files with message IDs
2. Create aggregated embeddings:
    
    - **Person profiles**: Concatenate all messages per person, create single embedding
    - **Daily summaries**: Combine all messages per day
    - **Thread embeddings**: Aggregate messages in same thread
3. Store embeddings temporarily:
    

```
embeddings/
  messages/
    file_01_embeddings.h5
    file_02_embeddings.h5
  profiles/
    person_embeddings.h5
  threads/
    thread_embeddings.h5
```

**Quality check**: Verify embedding dimensions and ID matching

## Phase 4: Thread Reconstruction

**Duration**: 2 days  
**Goal**: Identify conversation structures

**Tasks**:

1. Build reply chains:
    
    - Start from messages with no `reply_to_id`
    - Follow reply references
    - Group into threads
2. Identify thread boundaries:
    
    - Time gap > 2 hours = new thread
    - Topic shift detected by embedding similarity < 0.4
    - New question marks thread boundary
3. Calculate thread metrics:
    
    - Participant count
    - Message count
    - Thread duration
    - Max depth (longest reply chain)
4. Handle orphaned replies:
    
    - Mark replies with missing original
    - Create placeholder threads
    - Log for manual review

## Phase 5: Database Setup

**Duration**: 1 day  
**Goal**: Prepare both databases

**Neo4j Setup**:

1. Install Neo4j Community Edition
2. Create schema:

```
Nodes:
- Person (name, first_seen, last_seen, message_count, vector_id)
- Message (id, content, timestamp, type, vector_id)
- Thread (id, started_at, participant_count)
- Reaction (emoji, total_uses)

Relationships:
- SENT (Person → Message)
- REPLIED_TO (Message → Message)
- REACTED_WITH (Person → Message, properties: emoji)
- PARTICIPATED_IN (Person → Thread)
- CONTAINS (Thread → Message)
```

3. Create indexes:
    - Person.name
    - Message.id
    - Message.timestamp
    - Message.vector_id

**Qdrant Setup**:

1. Install Qdrant locally
2. Create collections:

```
messages_collection:
  - vector_size: 768
  - distance: Cosine

person_profiles_collection:
  - vector_size: 768
  - distance: Cosine

threads_collection:
  - vector_size: 768
  - distance: Cosine
```

## Phase 6: Parallel Data Loading

**Duration**: 3 days  
**Goal**: Populate both databases

**Neo4j Loading**:

1. Load in order:
    
    - Person nodes (batch size: 1000)
    - Message nodes (batch size: 5000)
    - Thread nodes (batch size: 1000)
    - SENT relationships
    - REPLIED_TO relationships
    - Thread relationships
2. Use LOAD CSV or Python driver with UNWIND for batching
    
3. Verify after each batch:
    
    - Node counts match expected
    - Relationships have valid endpoints

**Qdrant Loading**:

1. Load message vectors:

```python
payload = {
    "message_id": "file_03_12450_1679564820",
    "author": "Alex Tuz",
    "timestamp": 1679564820,
    "thread_id": "thread_file_03_12450_1679564820"
}
```

2. Load person profile vectors with metadata
3. Load thread vectors with participant list

**Synchronization check**:

- Verify every Message in Neo4j has corresponding vector in Qdrant
- Check ID consistency across databases

## Phase 7: Strategic Claude Analysis

**Duration**: 3 days  
**Goal**: Add semantic intelligence

**Claude API Usage** (selective to control costs):

1. **Topic Extraction** (Sample-based):
    
    - Select 1000 random messages
    - Send to Claude for topic taxonomy
    - Ask for 3-level hierarchy (5-8 main, 20-40 sub, unlimited micro)
2. **Thread Summarization** (Top threads only):
    
    - Select 100 longest threads
    - Send each to Claude for summary
    - Store summaries in Neo4j Thread nodes
3. **Expertise Detection** (Active users only):
    
    - For top 100 contributors by message count
    - Send their 20 most representative messages
    - Get expertise areas and confidence scores
4. **Update Neo4j** with Claude results:
    
    - Add topic labels to Thread nodes
    - Add expertise properties to Person nodes
    - Create Topic nodes if needed

**Do NOT use Claude for**:

- Every message (too expensive)
- Simple classifications (use embeddings instead)
- Sentiment analysis (use open-source models)

## Phase 8: Query API Development

**Duration**: 2 days  
**Goal**: Enable freeform search

**Search Flow**:

1. User query: "Who knows about banking regulations?"
    
2. Query interpretation:
    
    - Send to Claude/local LLM for intent extraction
    - Generate query embedding
3. Parallel search:
    
    ```python
    # Qdrant semantic search
    vector_results = qdrant.search(
        collection="person_profiles",
        query_vector=query_embedding,
        limit=50
    )
    
    # Neo4j keyword search
    cypher_results = neo4j.run(
        "MATCH (p:Person)-[:SENT]->(m:Message) 
         WHERE m.content CONTAINS 'banking' 
         RETURN p, COUNT(m) as relevance"
    )
    ```
    
4. Merge results:
    
    - Combine vector and graph results
    - Extract subgraph from Neo4j
    - Include 1-degree connections
5. Return formatted for 3D viz:
    

```json
{
  "nodes": [...],
  "edges": [...],
  "relevance_scores": {...}
}
```

## Phase 9: Validation and Optimization

**Duration**: 2 days  
**Goal**: Ensure quality and performance

**Quality Metrics**:

1. Data completeness:
    
    - Messages extracted: >98%
    - Reactions preserved: >95%
    - Threads reconstructed: >90%
2. Database integrity:
    
    - No orphaned nodes in Neo4j
    - Every vector in Qdrant has Neo4j counterpart
    - ID consistency check passes
3. Search quality:
    
    - Test 20 known queries
    - Verify relevant results returned
    - Check response time <500ms

**Performance optimization**:

1. Neo4j query optimization:
    
    - Profile slow queries
    - Add missing indexes
    - Optimize Cypher patterns
2. Qdrant optimization:
    
    - Tune HNSW parameters
    - Optimize collection settings
    - Test different distance metrics

## Phase 10: 3D Visualization Integration

**Duration**: 3 days  
**Goal**: Connect to frontend

**Graph Loading Strategy**:

1. **Initial load** (lightweight):
    
    - Top 5-8 topic clusters
    - 20 most active people
    - Major connections only
    - ~100 nodes total
2. **Search response**:
    
    - Subgraph from query
    - Relevance-filtered nodes
    - Maximum 500 nodes
3. **Lazy loading on zoom**:
    
    - Load child nodes on demand
    - Stream from Neo4j as needed
    - Cache recently viewed subgraphs

**Frontend receives**:

```json
{
  "nodes": [
    {
      "id": "Alex Tuz",
      "type": "person",
      "position": null,  // Let force-graph calculate
      "value": 45,        // Size based on activity
      "relevance": 0.89   // For focus slider
    }
  ],
  "links": [
    {
      "source": "Alex Tuz",
      "target": "thread_123",
      "type": "participated",
      "weight": 5
    }
  ]
}
```

## Error Handling and Recovery

**Checkpointing**:

- Save progress after each file processed
- Store last successful message ID
- Enable resume from failure point

**Data quality issues**:

- Log unparseable messages
- Create report of missing data
- Flag suspicious patterns (e.g., person with 10k+ messages)

**Database sync issues**:

- Implement ID verification endpoint
- Daily consistency check
- Repair script for mismatches

## Expected Resource Requirements

**Storage**:

- Raw HTML: ~1.6GB
- Extracted JSON: ~500MB
- Neo4j database: ~500MB
- Qdrant vectors: ~1GB
- Total: ~3-4GB

**Processing time**:

- Full pipeline: 2-3 weeks with one developer
- Can parallelize phases 3-6 with multiple workers

**Costs**:

- Claude API: ~$50-100 (limited usage)
- Infrastructure: Local/free
- Main cost: Developer time

## Success Criteria

1. **Graph completeness**: Can trace any conversation thread
2. **Search accuracy**: Relevant results for natural language queries
3. **Performance**: <500ms query response time
4. **Visualization**: Smooth interaction with 100-500 nodes
5. **Scalability**: Can add new HTML files incrementally