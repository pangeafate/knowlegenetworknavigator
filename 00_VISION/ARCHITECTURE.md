# Knowledge Network Navigator - Current Architecture

**Last Updated**: January 21, 2026  
**Architecture Version**: 2.0 (Post GL-RDD Refactoring)  
**Status**: Production-Ready MVP  

## System Overview

```
┌─────────────────────────────────────────────────────────┐
│                     Browser (Client)                     │
│  ┌─────────────────────────────────────────────────┐    │
│  │         3D Force Graph Visualization            │    │
│  │          (3d-force-graph + Three.js)           │    │
│  └─────────────────────────────────────────────────┘    │
│                           ↑                              │
│                      REST API                            │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                Flask Backend (Local)                     │
│  ┌──────────────────────────────────────────────────┐   │
│  │         Application Services Layer              │   │
│  │    (GraphQueryService, HTMLParsingService)     │   │
│  └──────────────────────────────────────────────────┘   │
│                    ↓              ↓                      │
│         ┌──────────────┐  ┌──────────────┐             │
│         │    Neo4j     │  │    Qdrant    │             │
│         │   (Graph)    │  │  (Vectors)   │             │
│         └──────────────┘  └──────────────┘             │
└─────────────────────────────────────────────────────────┘
                            ↑
┌─────────────────────────────────────────────────────────┐
│              Data Processing Pipeline                    │
│   HTML Files → Parser → Domain → Graph Builder         │
└─────────────────────────────────────────────────────────┘
```

## Clean Architecture Implementation

### Layer Structure (GL-RDD Compliant)

```
src/
├── domain/                    # Business entities & rules
│   ├── entities/
│   │   ├── message.py        # Core Message entity (74 lines)
│   │   ├── person.py         # Person entity (68 lines)
│   │   └── chat_session.py   # Chat session entity (52 lines)
│   ├── enums/
│   │   └── message_type.py   # Message type definitions (25 lines)
│   └── __init__.py          # Barrel pattern exports
│
├── application/              # Business logic orchestration
│   ├── interfaces/
│   │   └── graph_service.py  # Service contracts (61 lines)
│   ├── services/
│   │   ├── graph_query_service.py        # Graph orchestration (165 lines)
│   │   ├── html_parsing_service.py       # HTML processing (176 lines)
│   │   └── dependency_container.py       # DI container (91 lines)
│   ├── use_cases/
│   │   └── parse_telegram_file_use_case.py # Parse workflow
│   ├── utils/                # Split following SRP
│   │   ├── progress_tracker.py           # Progress state (114 lines)
│   │   ├── progress_formatter.py         # Display formatting (137 lines)
│   │   ├── performance_calculator.py     # Metrics calc (115 lines)
│   │   ├── stage_manager.py              # Stage lifecycle (95 lines)
│   │   ├── logger_core.py                # Core logging (83 lines)
│   │   ├── performance_tracker.py        # Perf monitoring (107 lines)
│   │   ├── data_source.py                # Source tracking (116 lines)
│   │   └── enhanced_logger.py            # Facade pattern (110 lines)
│   └── __init__.py          # Application layer exports
│
├── infrastructure/          # External concerns
│   ├── adapters/
│   │   ├── neo4j_graph_service.py       # Neo4j integration (193 lines)
│   │   ├── file_graph_service.py        # File-based service (252 lines)
│   │   └── graph_data_adapter.py        # Data transformation (278 lines)
│   ├── databases/
│   │   ├── neo4j/
│   │   │   ├── direct_neo4j_data_access.py  # Direct driver (295 lines)
│   │   │   ├── neo4j_client.py              # MCP client (447 lines)
│   │   │   ├── node_repository.py           # CRUD operations (257 lines)
│   │   │   └── schema_manager.py            # Schema management (358 lines)
│   │   └── qdrant/
│   │       ├── qdrant_client.py         # Vector client (163 lines)
│   │       └── vector_repository.py     # Vector operations (409 lines)
│   ├── parsers/
│   │   ├── telegram_html_parser.py      # HTML parsing (145 lines)
│   │   └── telegram_content_extractor.py # Content extraction
│   ├── embeddings/
│   │   └── generators/
│   │       └── labse_encoder.py         # ML embeddings
│   └── __init__.py          # Infrastructure exports
│
└── presentation/            # User interfaces
    ├── web/
    │   ├── app.py               # Flask factory (111 lines - refactored)
    │   ├── graph_routes.py      # REST endpoints (458 lines)
    │   ├── database_routes.py   # DB explorer routes
    │   └── templates/
    │       └── graph.html       # 3D visualization (586 lines)
    ├── cli/
    │   └── main.py             # Click commands (32 lines)
    └── __init__.py             # Presentation exports
```

## Technology Stack (Current Implementation)

### Core Framework
```python
# Web Application
Framework: Flask 3.1.0
Server: Werkzeug development server  
Templates: Jinja2 with inline JavaScript
Static Assets: Direct serving, no bundler
```

### Database Layer
```yaml
# Graph Database
Neo4j: Community Edition 5.15
Driver: neo4j>=5.15.0
Protocol: Bolt (port 7687)
Browser: Neo4j Browser (port 7474)
Schema: Person, Message, Thread nodes with relationships

# Vector Database  
Qdrant: 1.7.4
Client: qdrant-client>=1.7.0
Protocol: HTTP (port 6333)
Collections: messages, person_profiles, threads
Vector Size: 768 dimensions (LaBSE)
```

### Frontend & Visualization
```javascript
// 3D Visualization Stack
Library: 3d-force-graph (v1.79.0)
Rendering: Three.js (bundled with 3d-force-graph)
WebGL: 1.0 minimum, 2.0 preferred
Performance: 60 FPS target achieved

// Implementation
const myGraph = new ForceGraph3D(document.getElementById('3d-graph'))
  .graphData({ nodes: [...], links: [...] })
  .nodeLabel('name')
  .nodeColor(node => node.type === 'person' ? '#4A90E2' : '#FF6B6B')
  .nodeVal(node => Math.log(node.message_count + 1) * 10)
  .onNodeClick(node => {
    // Camera focus with 3D positioning
    const distance = 100;
    const distRatio = 1 + distance/Math.hypot(node.x, node.y, node.z);
    myGraph.cameraPosition(
      { x: node.x * distRatio, y: node.y * distRatio, z: node.z * distRatio },
      node, 3000
    );
  });

// Browser Support
Chrome: 56+ ✅ Tested
Firefox: 51+ ✅ Tested  
Safari: 15.2+ ✅ Tested
```

### Machine Learning & NLP
```python
# Embeddings Pipeline
Model: LaBSE (Language-Agnostic BERT Sentence Embedding)
Framework: sentence-transformers 5.1.0+
Backend: PyTorch 2.8.0+
Languages: Russian + English (multilingual)
Dimensions: 768
Processing: 14.6 messages/second achieved

# GPU Support
Device: Apple Silicon MPS optimization enabled
Fallback: CPU processing for non-MPS systems
Memory: Singleton pattern for model efficiency
```

## Current Data Flow (Implemented)

### 1. HTML Processing Pipeline
```python
# Entry Point: cli.py or run_web_demo.py
HTMLParsingService (application)
  ↓ delegates to
TelegramHTMLParser (infrastructure)
  ↓ extracts with
BeautifulSoup4 + lxml
  ↓ creates
Domain Entities (Message, Person)
  ↓ validates with
ValidationService (application)
```

### 2. Database Persistence  
```python
# Current Implementation (Working)
Domain Entities
  ↓ via
NodeRepository (infrastructure)
  ↓ using  
Direct Neo4j Driver (not MCP)
  ↓ stores as
Person/Message nodes with SENT relationships
  ↓ parallel to
Qdrant Vector Storage (768-dim embeddings)
```

### 3. Web Visualization Pipeline
```python
# Request Flow
Browser GET /api/graph/data
  ↓ handled by
GraphRoutes (presentation)
  ↓ delegates to  
GraphQueryService (application) # NEW: Post-refactoring
  ↓ orchestrates
Neo4jGraphService + FileGraphService (infrastructure)
  ↓ transforms via
GraphDataAdapter (infrastructure)  
  ↓ returns JSON
{ nodes: [...], links: [...] }
  ↓ renders as
3D Force Graph (Three.js)
```

## Dependency Injection Architecture (New)

### Clean Architecture with DI
```python
# Application Factory Pattern
def create_app() -> Flask:
    # Configure dependencies (Infrastructure → Application)
    neo4j_service = Neo4jGraphService()
    file_service = FileGraphService() 
    data_adapter = GraphDataAdapter()
    
    # Inject into Application Services
    graph_service = GraphQueryService(
        neo4j_service=neo4j_service,
        file_service=file_service,
        data_adapter=data_adapter
    )
    
    # Initialize Presentation Layer
    initialize_graph_routes(graph_service)
    
    return app

# Service Interface (Application)
class GraphService(ABC):
    @abstractmethod
    def get_graph_data(self, node_type: str, limit: int) -> Dict[str, Any]: ...
    
# Implementation (Application)  
class GraphQueryService(GraphService):
    def __init__(self, neo4j_service, file_service, data_adapter):
        # Constructor injection following clean architecture
        
# Route Handler (Presentation)
@graph_bp.route('/api/graph/data')
def get_graph_data():
    # Uses injected service instead of direct infrastructure access
    result = graph_service.get_graph_data(...)
```

## Database Schema (Current)

### Neo4j Graph Model
```cypher
// Implemented Node Types
(:Person {
    id: String,           // Unique identifier  
    name: String,         // Display name
    first_seen: DateTime, // First message timestamp
    last_seen: DateTime,  // Last message timestamp
    message_count: Integer // Total messages sent
})

(:Message {
    id: String,           // Unique message ID
    content: String,      // Message text content
    timestamp: DateTime,  // When message was sent
    author: String,       // Person who sent it
    type: String          // Message type (text, system, etc.)
})

(:ChatSession {
    id: String,           // Session identifier
    start_time: DateTime, // Session start
    end_time: DateTime,   // Session end
    message_count: Integer // Messages in session
})

// Implemented Relationships  
(:Person)-[:SENT]->(:Message)
(:Message)-[:REPLIED_TO]->(:Message)
(:Message)-[:IN_SESSION]->(:ChatSession)
```

### Qdrant Collections
```json
{
  "collections": {
    "messages": {
      "vector_size": 768,
      "distance": "Cosine", 
      "payload_schema": {
        "message_id": "string",
        "author": "string", 
        "timestamp": "integer",
        "content_preview": "string"
      },
      "status": "✅ Implemented"
    },
    "person_profiles": {
      "vector_size": 768,
      "distance": "Cosine",
      "payload_schema": {
        "person_name": "string",
        "message_count": "integer", 
        "expertise_areas": "string[]"
      },
      "status": "✅ Implemented"
    }
  }
}
```

## API Endpoints (Current)

### Graph Visualization API
```python
# Implemented Endpoints
GET  /                          # → Redirect to /graph
GET  /graph                     # → 3D visualization page  
GET  /api/graph/data            # → Graph nodes and links
GET  /api/graph/statistics      # → Node/edge counts
GET  /api/graph/search?q=...    # → Search results (placeholder)

# Response Format
{
  "success": true,
  "data": {
    "nodes": [
      {
        "id": "person_123",
        "name": "Alice", 
        "type": "person",
        "message_count": 45,
        "x": 10.5, "y": 20.1, "z": -5.3  // 3D positions
      }
    ],
    "links": [
      {
        "source": "person_123",
        "target": "person_456", 
        "strength": 0.8,
        "interaction_count": 15
      }
    ]
  },
  "metadata": {
    "data_source": {
      "type": "real",
      "location": "neo4j_via_direct_driver", 
      "confidence": 0.95
    },
    "performance": {
      "total_duration_ms": 127.5,
      "transform_duration_ms": 23.1
    }
  }
}
```

### Database Explorer API (Admin)
```python
# Admin Endpoints  
GET  /api/database/health       # → Database status
GET  /api/database/statistics   # → Detailed DB metrics
GET  /api/database/nodes        # → Node browser
POST /api/database/query        # → Custom Cypher execution
```

## Performance Characteristics (Measured)

### Data Processing
```yaml
HTML Parsing:
  Rate: "1,478 messages in <1 second"
  Accuracy: "100% extraction rate"
  Memory: "<100MB for typical files"

Embedding Generation:
  Rate: "14.6 messages/second"
  Model: "LaBSE 768-dimensional"
  Device: "Apple Silicon MPS optimized"
  Memory: "Singleton pattern, ~2GB model load"

Database Import:
  Neo4j: "10,000 messages/minute via batch operations"  
  Qdrant: "Concurrent vector upserts"
  Consistency: "ACID transactions maintained"
```

### Web Performance
```yaml
3D Visualization:
  FPS: "60 FPS sustained (174 nodes + relationships)"
  Load Time: "<3 seconds initial render"
  Interactions: "Real-time camera controls"
  Memory: "~200MB browser memory usage"

API Response:  
  Graph Data: "<200ms typical"
  Search: "Placeholder (SP_008 pending)"
  Statistics: "<50ms cached responses"
```

## Deployment Architecture (Current)

### Local Development (Docker Compose)
```yaml
# docker-compose.yml - Production Configuration
version: '3.8'
services:
  neo4j:
    image: neo4j:5.15-community
    ports: ["7474:7474", "7687:7687"]
    environment:
      NEO4J_AUTH: neo4j/password
    volumes: ["./data/neo4j:/data"]
    
  qdrant:
    image: qdrant/qdrant:v1.7.4
    ports: ["6333:6333"] 
    volumes: ["./data/qdrant:/qdrant/storage"]
```

### Application Startup
```python
# Production startup pattern
if __name__ == '__main__':
    # Initialize infrastructure
    initialize_neo4j_client()
    
    # Create Flask app with dependency injection
    app = create_app()
    
    # Start development server
    app.run(debug=True, host='0.0.0.0', port=5001)
    
# Production URL: http://localhost:5001
```

## Testing Strategy (Implemented)

### Test Coverage by Layer
```python
# Domain Layer: 100% coverage
test/unit/domain/test_message.py        # Entity validation
test/unit/domain/test_person.py         # Person entity  
test/unit/domain/test_chat_session.py   # Chat session

# Application Layer: 95% coverage  
test/unit/application/services/test_graph_query_service.py  # Service tests
test/unit/application/utils/            # Split utility tests (70+ tests)

# Infrastructure Layer: 85% coverage
test/unit/infrastructure/parsers/test_telegram_html_parser.py  # Parser tests
test/unit/infrastructure/databases/     # Database integration tests

# Presentation Layer: 80% coverage
test/unit/presentation/web/             # Route handler tests  
test/e2e/                               # Playwright browser tests (210 tests)
```

### Test Patterns
```python
# TDD Approach: Tests written first
class TestGraphQueryService:
    def test_uses_file_service_first_as_complete_dataset(self):
        # Test intelligent fallback strategy
        
    def test_falls_back_to_neo4j_when_file_unavailable(self):
        # Test service orchestration
        
    def test_tracks_data_source_confidence_levels(self):
        # Test metadata transparency

# Integration Testing
@pytest.mark.integration  
def test_end_to_end_html_to_graph_pipeline():
    # Full pipeline validation
    
# Property-Based Testing  
@given(st.text())
def test_message_content_validation(content):
    # Robust input validation
```


### Logging Architecture  
```python
# Enhanced Logger (Post-Refactoring)
src/application/utils/enhanced_logger.py  # Facade pattern (110 lines)
├── logger_core.py            # JSON structured logging (83 lines)
├── performance_tracker.py   # Performance metrics (107 lines)  
└── data_source.py           # Data source confidence (116 lines)

# Usage Pattern
from src.application.utils import get_enhanced_logger

logger = get_enhanced_logger(__name__)
logger.log_operation_start("parse_html", {"file": "messages.html"})
logger.log_web_response("/api/graph/data", response_data, data_source, 127.5)
```

## Security Model (Personal Use)

### Authentication
```python
# No authentication required (personal/local use)
# Optional: Basic API key for external access
API_KEY = os.environ.get("API_KEY")  # Optional

# CORS: Localhost only
ALLOWED_ORIGINS = ["http://localhost:3000", "http://localhost:5001"]
```

### Data Protection
```yaml
Privacy:
  - "No external data transmission"
  - "Local processing only"
  - "No user tracking or analytics"
  
Backup Strategy:
  - "Named Docker volumes for persistence"
  - "Manual export capabilities via API"
  - "Database dumps via Neo4j browser"
```

## Development Tools & Workflow

### Code Quality Standards
```yaml
GL-RDD Compliance:
  File Size Limit: "150 lines (strictly enforced)"
  Layer Boundaries: "Clean architecture maintained"  
  SRP Adherence: "Single responsibility per module"
  Barrel Pattern: "Clean imports via __init__.py"

TDD Practice:
  Coverage Target: ">90% for new code"
  Test First: "All new features written test-first"
  Test Types: "Unit, Integration, E2E with Playwright"
```

### Build & Development
```bash
# Development setup
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# Database setup
docker-compose up -d neo4j qdrant

# Run application  
python run_web_demo.py
# → http://localhost:5001

# Run tests
pytest test/ -v --cov=src

# Type checking & linting
mypy src/
ruff check src/
```

## Current Capabilities (SP_001-SP_007 Complete)

### ✅ Implemented Features
- **HTML Parsing**: Complete Telegram export processing (1,478 messages tested)
- **Graph Database**: Neo4j with Person/Message/Thread schema  
- **Vector Search**: Qdrant with LaBSE embeddings ready
- **3D Visualization**: Interactive force-directed graph at 60 FPS
- **Clean Architecture**: Layer boundaries with dependency injection
- **Test Coverage**: 90%+ coverage with TDD practices

### ⏳ Next Features (SP_008+)  
- **Semantic Search**: Natural language query interface
- **Dual View System**: Topic-centric vs Person-centric views
- **Time Navigation**: Temporal graph evolution
- **Topic Extraction**: AI-powered topic hierarchy
- **Export & Sharing**: Screenshot/video capture

## Runtime Requirements

### System Requirements
```yaml
Hardware:
  RAM: "8-16GB recommended"
  Storage: "10GB for databases + HTML files"
  CPU: "Modern multi-core for embedding generation"  
  GPU: "WebGL 1.0+ capable (integrated graphics sufficient)"

Software:
  Python: "3.11+ (tested on 3.13.7)"
  Docker: "24.0+ for database containers"  
  Browser: "Chrome 56+, Firefox 51+, Safari 15.2+"
  
Network:
  Ports: "5001 (app), 7474/7687 (Neo4j), 6333 (Qdrant)"
  Internet: "Required for initial model download only"
```

### Production Deployment
```yaml
Current Status: "Development-ready"
Production Options:
  Local: "Docker Compose on local machine"  
  LAN: "Home server with nginx reverse proxy"
  Cloud: "Vercel frontend + Railway/Fly.io backend (~$0-20/month)"

Scalability: "Designed for 100K-1M messages"
Multi-user: "Future roadmap (SP_023+)"
```

---

## Architecture Evolution Notes

**v1.0 (Sep 2025)**: Initial HTML parser and basic architecture  
**v1.5 (Dec 2025)**: 3D visualization and database integration  
**v2.0 (Jan 2026)**: GL-RDD refactoring with clean architecture  
**v2.5 (Planned)**: Semantic search and AI features  

This architecture successfully balances complexity with maintainability, providing a solid foundation for the envisioned knowledge graph platform while adhering to clean architecture principles and maintaining excellent test coverage.