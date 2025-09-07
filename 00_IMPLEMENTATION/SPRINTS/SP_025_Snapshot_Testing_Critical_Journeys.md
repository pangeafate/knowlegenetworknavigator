# SP_014: Snapshot Testing for Critical User Journeys

## Sprint Overview

**Sprint ID**: SP_014  
**Name**: Snapshot Testing Critical Journeys  
**Duration**: Phase 3, Step 10  
**Status**: In Progress  

## Objective

Create comprehensive snapshot tests for critical user journeys that capture full response payloads and UI states using semantic comparison rather than byte-for-byte matching. This will provide regression detection for complex user flows that unit tests cannot adequately cover.

## Business Context

The Knowledge Network Navigator has complex data processing and visualization flows that involve multiple systems (Neo4j, Qdrant, Flask APIs, 3D visualizations). Traditional unit tests cannot capture the full integration behavior of these complex user journeys. Snapshot tests will provide regression protection for critical business flows.

## Critical User Journeys to Test

### 1. Complete Data Processing Journey
**Flow**: HTML file → Parse → Extract messages → Store in Neo4j → Generate embeddings → Store in Qdrant

**Capture Points**:
- Parsed message structure with metadata
- Neo4j database state after storage
- Generated embedding vectors and metadata
- Final processing statistics and summaries
- Error handling and validation responses

### 2. Web API Response Journey  
**Flow**: Request → Database queries → Data transformation → API response → Frontend rendering

**Capture Points**:
- Complete API response structure
- Graph data format for visualization
- Statistics payload structure
- Error response formats and codes
- Data transformation logic outputs

### 3. 3D Visualization Journey
**Flow**: Load page → Fetch graph data → Render 3D visualization → User interactions

**Capture Points**:
- Graph data structure fed to visualization
- 3D render state and configuration
- User interaction response payloads
- Performance metrics and timing data
- WebGL context and scene objects

### 4. Search and Navigation Journey
**Flow**: Search query → Vector search → Result filtering → Graph highlighting → Response

**Capture Points**:
- Search parameters and query structure
- Vector search results from Qdrant
- Filtered and ranked result sets
- UI state changes and highlighting data
- Navigation context and breadcrumbs

## Technical Implementation Approach

### Semantic Snapshots Strategy
- **Focus on Business Logic**: Capture data structure and business logic, ignoring timestamps, auto-generated IDs
- **Normalized Comparison**: Sort arrays, normalize identifiers, remove non-deterministic fields
- **Human-Readable Format**: Use JSON/YAML for easy review of snapshot changes
- **Structured Diffs**: Semantic comparison showing meaningful changes only

### Snapshot Test Architecture

```
test/snapshots/
├── data/                           # Snapshot data files
│   ├── data_processing_complete_flow.json
│   ├── web_api_graph_response.json
│   ├── visualization_render_state.json
│   └── search_navigation_results.json
├── utils/                          # Snapshot utilities
│   ├── snapshot_utils.py          # Core snapshot management
│   └── normalization.py           # Data normalization logic
└── journeys/                       # Journey test files
    ├── test_data_processing_journey.py
    ├── test_web_api_response_journey.py
    ├── test_visualization_journey.py
    └── test_search_navigation_journey.py
```

### Key Features

1. **Deterministic Snapshots**
   - Remove timestamps, UUIDs, random values
   - Normalize array ordering where appropriate
   - Replace dynamic values with placeholders

2. **Semantic Comparison**
   - Compare data structures, not byte streams
   - Ignore formatting differences
   - Focus on business-relevant changes

3. **Approval Workflow**
   - Clear process for reviewing snapshot changes
   - Easy approval of intended changes
   - Protection against accidental modifications

4. **Regression Detection**
   - Catch unintended changes in complex outputs
   - Validate end-to-end integration behavior
   - Supplement unit and integration tests

## Success Criteria

1. **Complete Coverage**: All 4 critical user journeys have comprehensive snapshot tests
2. **Deterministic Results**: Tests produce consistent snapshots across runs
3. **Meaningful Diffs**: Snapshot changes clearly show business-relevant modifications
4. **Easy Maintenance**: Simple workflow for approving legitimate changes
5. **Regression Protection**: Tests catch unintended changes in complex flows
6. **Performance**: Snapshot tests run efficiently as part of CI/CD pipeline

## File Organization (GL-RDD Compliance)

Each test file will be under 150 lines following GL-RDD principles:
- Single responsibility per test file
- Clear separation of concerns
- Reusable normalization utilities
- Focused snapshot data structures

## Implementation Plan

1. **Infrastructure Setup**: Create snapshot utilities and normalization functions
2. **Data Processing Journey**: Implement HTML→Neo4j→Qdrant flow snapshots
3. **Web API Journey**: Implement request→response→rendering flow snapshots  
4. **Visualization Journey**: Implement 3D visualization state and interaction snapshots
5. **Search Journey**: Implement vector search→filtering→highlighting snapshots
6. **Approval Workflow**: Create tools for reviewing and approving snapshot changes

## Testing Strategy

- **TDD Approach**: Write failing snapshot tests first
- **Semantic Focus**: Test business logic, not implementation details
- **Integration Coverage**: Capture multi-system interactions
- **User-Centric**: Test from user perspective, not system perspective

This sprint will provide comprehensive regression protection for the most critical user experiences in the Knowledge Network Navigator system.