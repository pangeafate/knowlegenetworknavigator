# Knowledge Network Navigator - Codebase Structure

## Overview

The Knowledge Network Navigator codebase follows a **hybrid architecture** combining Clean Architecture principles for the backend data processing pipeline with a Component-Based Architecture for the 3D visualization frontend. This separation reflects the dual nature of the system: robust data transformation on one side, and real-time interactive visualization on the other.

### Core Philosophy

1. **Visual-First Development**: The 3D visualization is the primary value driver - code organization prioritizes rapid iteration on visual features
2. **Data Pipeline Isolation**: Data processing logic is completely separated from visualization, enabling independent scaling and testing
3. **Progressive Complexity**: Simple components at the leaves, orchestration at the branches, configuration at the root
4. **Test-Driven Development**: Per GL-TDD.md, no production code without failing tests first
5. **Documentation-First**: Per GL-RDD.md, documentation drives design decisions

## Layer Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                 Presentation Layer                           │
│        (3D Visualization + Web UI Components)                │
│              JavaScript + Three.js + WebGL                   │
├─────────────────────────────────────────────────────────────┤
│                   Application Layer                          │
│         (Use Cases & Business Orchestration)                 │
│                   Flask Python Services                      │
├─────────────────────────────────────────────────────────────┤
│                     Domain Layer                             │
│            (Core Models & Business Rules)                    │
│                  Pure Python Objects                         │
├─────────────────────────────────────────────────────────────┤
│                 Infrastructure Layer                         │
│      (Neo4j, Qdrant, File System, External APIs)            │
│                  Adapters & Gateways                        │
└─────────────────────────────────────────────────────────────┘

Dependency Rules:
→ Presentation depends on Application
→ Application depends on Domain
← Infrastructure implements Domain interfaces
✗ Domain has NO external dependencies
```

### Layer Boundaries & Rules

| Layer | Responsibilities | Forbidden | Architectural Focus |
|-------|-----------------|-----------|-------------------|
| **Presentation** | • 3D rendering & animation<br>• User interaction handling<br>• Visual effects & shaders<br>• UI components & controls | • Business logic<br>• Direct database access<br>• Complex computations<br>• External API calls | Single visual responsibility<br>No mixed rendering concerns<br>Pure presentation logic |
| **Application** | • Use case orchestration<br>• Session management<br>• Query coordination<br>• Response formatting | • UI concerns<br>• Database queries<br>• External service calls<br>• Framework dependencies | Single business capability<br>Orchestration without I/O<br>Pure coordination logic |
| **Domain** | • Business entities<br>• Value objects<br>• Domain services<br>• Business rules | • External dependencies<br>• Framework code<br>• I/O operations<br>• Database concerns | Rich domain models<br>Pure business rules<br>No external dependencies |
| **Infrastructure** | • Database clients<br>• File system access<br>• External API adapters<br>• Caching implementations | • Business logic<br>• UI concerns<br>• Use case logic<br>• Domain rule changes | Single integration point<br>I/O operations only<br>Adapter pattern compliance |

## Module Organization

### Standard Project Structure

```
knowledge-network-navigator/
├── 00_VISION/                          # Product vision and requirements
│   ├── VISION.md                       # Product vision and goals
│   ├── USER_STORIES.md                 # User stories with acceptance criteria
│   ├── FEATURE_LIST.md                 # Complete feature list with status
│   └── ARCHITECTURE.md                 # System design and technical decisions
├── 00_IMPLEMENTATION/                  # Implementation documentation
│   ├── PROJECT_ROADMAP.md              # Phased implementation plan
│   ├── PROGRESS.md                     # Sprint tracking and velocity
│   ├── GL-RDD.md                       # README-Driven Development guidelines
│   ├── GL-TDD.md                       # Test-Driven Development guidelines
│   ├── CODEBASE_STRUCTURE.md           # This file - code organization rules
│   └── SPRINTS/                        # Sprint plans and retrospectives
│       └── SP_XXX_description.md       # Individual sprint documentation
├── src/
│   ├── presentation/                   # Frontend visualization layer
│   │   ├── web/                       # Flask web interface
│   │   │   ├── README.md
│   │   │   ├── app.py                 # Flask factory
│   │   │   ├── graph_routes.py        # REST endpoints
│   │   │   └── templates/             # Jinja2 templates
│   │   │       └── graph.html         # 3D visualization
│   │   ├── visualization/              # 3D graph components (JS)
│   │   │   ├── README.md
│   │   │   ├── core/                  # 3D engine core
│   │   │   ├── nodes/                 # Node visualizations
│   │   │   ├── edges/                 # Edge visualizations
│   │   │   └── effects/               # Visual effects
│   │   └── api-client/                 # Backend communication
│   │       ├── README.md
│   │       ├── graph-client.js
│   │       └── websocket-client.js
│   ├── application/                    # Business logic layer
│   │   ├── interfaces/
│   │   │   ├── README.md
│   │   │   └── graph_service.py        # Service contracts
│   │   ├── services/
│   │   │   ├── README.md
│   │   │   ├── graph_query_service.py  # Graph orchestration 
│   │   │   ├── html_parsing_service.py # HTML processing
│   │   │   └── dependency_container.py # DI container
│   │   ├── use_cases/
│   │   │   ├── README.md
│   │   │   └── parse_telegram_file_use_case.py # Parse workflow
│   │   ├── utils/                      # Utility modules (SRP)
│   │   │   ├── README.md
│   │   │   ├── progress_tracker.py     # Progress state
│   │   │   ├── progress_formatter.py   # Display formatting
│   │   │   ├── performance_calculator.py # Metrics calculation
│   │   │   ├── stage_manager.py        # Stage lifecycle
│   │   │   ├── logger_core.py          # Core logging
│   │   │   ├── performance_tracker.py  # Performance monitoring
│   │   │   ├── data_source.py          # Source tracking
│   │   │   └── enhanced_logger.py      # Facade pattern
│   │   ├── search/                     # Search use cases (future)
│   │   ├── graph/                      # Graph operations (future)
│   │   └── timeline/                   # Temporal features (future)
│   ├── domain/                         # Core business entities
│   │   ├── entities/                   # Domain entities
│   │   │   ├── README.md
│   │   │   ├── person.py               # Person entity
│   │   │   ├── message.py              # Message entity
│   │   │   └── chat_session.py         # Chat session entity
│   │   ├── enums/                      # Enumerations
│   │   │   ├── README.md
│   │   │   └── message_type.py         # Message type definitions
│   │   ├── value-objects/              # Value objects
│   │   │   ├── README.md
│   │   │   ├── embedding.py
│   │   │   └── expertise_score.py
│   │   └── services/                   # Domain services
│   │       ├── README.md
│   │       └── expertise_calculator.py
│   └── infrastructure/                 # External integrations
│       ├── adapters/                   # Service adapters
│       │   ├── README.md
│       │   ├── neo4j_graph_service.py  # Neo4j integration
│       │   ├── file_graph_service.py   # File-based service
│       │   └── graph_data_adapter.py   # Data transformation
│       ├── databases/                  # Database clients
│       │   ├── neo4j/                  # Neo4j database layer
│       │   │   ├── README.md
│       │   │   ├── direct_neo4j_data_access.py # Direct driver
│       │   │   ├── neo4j_client.py     # MCP client
│       │   │   ├── node_repository.py  # CRUD operations
│       │   │   └── schema_manager.py   # Schema management
│       │   └── qdrant/                 # Vector database layer
│       │       ├── README.md
│       │       ├── qdrant_client.py    # Vector client
│       │       └── vector_repository.py # Vector operations
│       ├── parsers/                    # HTML parsing
│       │   ├── README.md
│       │   ├── telegram_html_parser.py # HTML parsing
│       │   └── telegram_content_extractor.py # Content extraction
│       ├── embeddings/                 # Embedding generation
│       │   ├── README.md
│       │   └── generators/
│       │       └── labse_encoder.py    # ML embeddings
│       └── external/                   # External APIs (future)
│           ├── README.md
│           └── claude_adapter.py
├── test/                               # Test infrastructure
│   ├── unit/                          # Unit tests (mirror src structure)
│   ├── integration/                   # Integration tests
│   └── e2e/                          # End-to-end tests (pytest)
│       ├── fixtures/                  # Test fixtures
│       ├── conftest.py               # pytest configuration
│       └── test_*.py                 # Test specifications
└── scripts/                           # Build and utility scripts
```

## Naming Conventions

### File Naming Standards

| File Type | Convention | Example | Notes |
|-----------|------------|---------|-------|
| **JavaScript** | kebab-case | `force-graph-manager.js` | All lowercase with hyphens |
| **Test Files** | test_name.py | `test_force_graph_manager.py` | pytest convention |
| **Flask Templates** | kebab-case | `search-panel.html` | Jinja2 templates |
| **Python Modules** | snake_case | `semantic_search.py` | Python standard |
| **Configuration** | lowercase | `config.json`, `settings.py` | Simple names |
| **Documentation** | UPPERCASE.md | `README.md`, `ARCHITECTURE.md` | Markdown files |

### Code Naming Standards

| Element | JavaScript | Python | Example |
|---------|------------|--------|---------|
| **Classes** | PascalCase | PascalCase | `class ForceGraphManager`, `class PersonNode` |
| **Functions** | camelCase | snake_case | `calculateLayout()`, `extract_messages()` |
| **Constants** | UPPER_SNAKE_CASE | UPPER_SNAKE_CASE | `MAX_NODES = 1000`, `DEFAULT_ZOOM = 1.0` |
| **Variables** | camelCase | snake_case | `nodeCount`, `message_list` |
| **Private Members** | _camelCase | _snake_case | `_internalState`, `_cache_data` |
| **Enums** | N/A | PascalCase | N/A, `class MessageType(Enum)` |

## File Size Guidelines

### CRITICALLY IMPORTANT - Context-Aware Approach

Per GL-RDD.md, file splitting is primarily driven by **architectural concerns**, not arbitrary line limits:

**Primary Rule**: Split based on architectural violations (mixing domain/I/O/utilities) before considering size.

### Architectural Splitting Priorities

**ALWAYS SPLIT when modules violate these principles** (regardless of line count):

1. **Single Responsibility Principle (SRP) Violations**
   - ❌ Mixing: Domain Logic + I/O Operations + Utilities
   - ❌ Multiple unrelated components in one file
   - ❌ Different architectural layer concerns combined

2. **Layer Boundary Violations**  
   - ❌ Domain logic with database operations
   - ❌ UI components with business rules
   - ❌ Infrastructure code with presentation logic

**Size becomes a factor only AFTER architectural concerns are addressed.**

| Component Type | Typical Range | Review Threshold | Split Trigger | Primary Concern |
|----------------|---------------|------------------|---------------|----------------|
| **UI Components** | 50-150 lines | >150 lines | Mixing multiple components or concerns | Single visual responsibility |
| **Business Logic** | 100-200 lines | >200 lines | Mixing domain logic with I/O or utilities | Pure business rules only |
| **Data Models** | 80-150 lines | >150 lines | Mixing entity behavior with persistence | Rich domain model focus |
| **Utilities** | 50-120 lines | >120 lines | Mixing different utility types | Atomic helper functions |
| **Configuration** | 20-50 lines | >100 lines | Mixing config types or environments | Declarative settings only |
| **Test Files** | 100-300 lines | >500 lines | Testing multiple components together | Comprehensive but focused coverage |

### Project-Specific Limits

| Component Type | Max Lines | Split Strategy |
|----------------|-----------|----------------|
| **3D Visualization Components** | 150 | Split by: geometry, materials, animations, interactions |
| **Shader Code** | 80 | Split by: vertex shader, fragment shader, uniforms |
| **Flask Route Handlers** | 120 | Split by: HTTP method, validation, business logic |
| **Database Queries** | 100 | Split by: query type (read/write), complexity |
| **Parser Functions** | 150 | Split by: parsing stage, data type |
| **WebSocket Handlers** | 100 | Split by: message type, processing logic |

### File Splitting Example

When a file exceeds limits, follow this pattern:

```python
# Before: force_graph_manager.py (250 lines - TOO LARGE!)

# After: Split into focused modules
force_graph/
├── README.md                        # Explains module structure
├── __init__.py                     # Public API exports
├── force_graph_manager.py          # Main orchestrator (100 lines)
├── data/
│   ├── graph_data_adapter.py      # Data transformation (80 lines)
│   └── cache_manager.py           # Caching logic (60 lines)
├── physics/
│   ├── force_simulation.py        # Physics engine (90 lines)
│   └── collision_detector.py      # Collision logic (70 lines)
└── rendering/
    ├── node_renderer.py            # Node rendering (85 lines)
    └── edge_renderer.py            # Edge rendering (75 lines)
```

## Dependencies Between Modules

### Dependency Direction Rules

```
External Request
       ↓
[Presentation Layer]
   ↓ (uses)
[Application Layer]
   ↓ (orchestrates)
[Domain Layer]
   ↑ (implements)
[Infrastructure Layer]
```

### Allowed Dependencies

✅ **Allowed**:
- Presentation → Application (through interfaces)
- Application → Domain (direct usage)
- Infrastructure → Domain (implements domain interfaces)
- Any layer → Shared utilities (pure functions only)
- Tests → Any layer (for testing)

### Forbidden Dependencies

❌ **Forbidden**:
- Domain → Any other layer (domain must be pure)
- Infrastructure → Application (only through domain)
- Application → Infrastructure (only through domain interfaces)
- Presentation → Domain (must go through application)
- Circular dependencies of any kind
- Cross-module dependencies at same layer (except through interfaces)

### Import Examples

```python
# ✅ GOOD - Importing from public API
from src.presentation.visualization import ForceGraphManager
from src.domain.interfaces import GraphData
from src.application.search import SearchUseCase

# ❌ BAD - Deep imports
from src.presentation.visualization.core.force_graph_manager import ForceGraphManager

# ✅ GOOD - Interface dependency (using ABC)
from abc import ABC, abstractmethod
from src.domain.interfaces import SearchService

class SearchUseCase:
    def __init__(self, search_service: SearchService):
        self._search_service = search_service

# ❌ BAD - Concrete implementation dependency in domain
from src.infrastructure.neo4j.client import Neo4jClient
```

## Project-Specific Guidelines for 3D Visualization

### Three.js Component Structure

```javascript
// Each 3D component follows this structure
class Topic3DNode {
  // Properties (max 10)
  constructor(config) {
    this.geometry = null;
    this.material = null;
    this.mesh = null;
    this.glowEffect = null;
    
    // Constructor (max 20 lines)
    this.setupGeometry(config.size);
    this.setupMaterial(config.color);
    this.createMesh();
  }
  
  // Setup methods (max 20 lines each)
  setupGeometry(size) { }
  setupMaterial(color) { }
  
  // Update method (max 30 lines)
  update(deltaTime) { }
  
  // Cleanup (max 10 lines)
  dispose() { }
}
```

### 3d-force-graph Integration Pattern

```javascript
// Wrapper pattern for 3d-force-graph library
class ForceGraphWrapper {
  constructor(container) {
    // Max 20 lines for initialization
    this.graph = ForceGraph3D()(container);
    this.dataAdapter = new GraphDataAdapter();
    this.interactionHandler = new InteractionHandler();
    
    this.setupDefaultConfiguration();
    this.attachEventHandlers();
  }
  
  // Configuration methods (max 30 lines each)
  setupDefaultConfiguration() {
    this.graph
      .nodeLabel('name')
      .nodeVal(node => this.calculateNodeSize(node))
      .linkDirectionalParticles(2)
      .linkDirectionalParticleSpeed(0.006);
  }
  
  // Data update (max 40 lines)
  updateGraphData(data) {
    const adapted = this.dataAdapter.adapt(data);
    this.graph.graphData(adapted);
  }
}
```

### Shader Organization

```glsl
// Shaders split into separate files
shaders/
├── glow/
│   ├── glow.vert.glsl       # Vertex shader (max 50 lines)
│   ├── glow.frag.glsl       # Fragment shader (max 50 lines)
│   └── glow-material.ts     # Material wrapper (max 80 lines)
```

### Performance Optimization Rules

1. **Level of Detail (LOD)**:
   - Components must implement LOD switching
   - Max 3 LOD levels per component
   - Switch based on camera distance

2. **Object Pooling**:
   - Reuse Three.js geometries and materials
   - Pool particle systems
   - Max pool size: 1000 objects

3. **Update Batching**:
   - Batch similar updates together
   - Max updates per frame: 100 nodes
   - Use requestAnimationFrame properly

## Testing Strategy (TDD Compliance)

Per GL-TDD.md, follow these testing requirements:

### Test File Organization

```
test/
├── unit/                    # Mirrors src/ structure exactly
│   ├── presentation/
│   │   └── visualization/
│   │       └── force-graph-manager.test.ts
│   ├── application/
│   │   └── search/
│   │       └── semantic-search.test.ts
│   └── domain/
│       └── entities/
│           └── person.test.ts
├── integration/            # Feature-based organization
│   ├── search-flow.test.ts
│   └── graph-update.test.ts
└── e2e/                   # User journey tests
    ├── pages/             # Page Object Model
    │   ├── graph-page.ts
    │   └── search-page.ts
    └── specs/
        └── search-expert.spec.ts
```

### Test Requirements by Layer

| Layer | Unit Test Coverage | Integration Tests | E2E Tests |
|-------|-------------------|-------------------|-----------|
| **Presentation** | 75%+ | Visual regression tests | User interaction flows |
| **Application** | 90%+ | Service integration | API endpoint tests |
| **Domain** | 100% | N/A | N/A |
| **Infrastructure** | 85%+ | Database/API tests | N/A |

### TDD Workflow for New Features

```python
# 1. Write failing test first
def test_person_expertise_score():
    person = Person('Alice')
    person.add_message(mock_message)
    assert person.expertise_score == 0.8

# 2. Implement minimal code to pass
class Person:
    def calculate_expertise_score(self) -> float:
        return 0.8  # Minimal implementation

# 3. Refactor with all tests green
class Person:
    def calculate_expertise_score(self) -> float:
        # Proper implementation
        return len(self.messages) * 0.1
```

## Module Development Workflow

### Creating a New Module

```mermaid
graph TD
    A[Identify Need] --> B[Create Sprint Plan]
    B --> C[Write Module README]
    C --> D[Define Interfaces]
    D --> E[Write Failing Tests]
    E --> F[Implement Module]
    F --> G[Check File Sizes]
    G --> H{Over Limit?}
    H -->|Yes| I[Split Module]
    H -->|No| J[Run All Tests]
    I --> J
    J --> K[Update Documentation]
    K --> L[Code Review]
    L --> M[Merge]
```

### Module README Template

```markdown
# Module Name

## Purpose
Clear, single-sentence description of what this module does.

## Interface
\```typescript
export interface IModuleName {
  method1(param: Type): ReturnType;
  method2(param: Type): Promise<ReturnType>;
}
\```

## Dependencies
### Internal
- `@/domain/entities`: Person and Message entities
- `@/shared/utils`: Common utilities

### External
- `three`: 3D graphics library (v0.160.0)
- `3d-force-graph`: Force-directed graph (v1.79.0)

## Usage Example
\```typescript
import { ModuleName } from '@/module';

const instance = new ModuleName(config);
const result = await instance.process(data);
\```

## Testing
- Unit tests: `npm test module/`
- Coverage: 85% (target: 80%)
- Performance: Processes 1000 items in <100ms

## Performance Considerations
- Caches results for 5 minutes
- Batch processes up to 100 items
- Memory usage: ~10MB baseline

## Known Limitations
- Maximum 10,000 nodes supported
- Requires WebGL 2.0
```

## Configuration Management

### Environment Variables

```python
# config/app_config.py (max 50 lines)
from dataclasses import dataclass
from typing import Optional

@dataclass
class Neo4jConfig:
    uri: str
    user: str
    password: str

@dataclass
class QdrantConfig:
    host: str
    port: int
    api_key: Optional[str] = None

@dataclass
class VisualizationConfig:
    max_nodes: int
    default_zoom: float
    particle_count: int

@dataclass
class AppConfig:
    neo4j: Neo4jConfig
    qdrant: QdrantConfig
    visualization: VisualizationConfig

# config/config_loader.py (max 50 lines)
class ConfigLoader:
    @staticmethod
    def load() -> AppConfig:
        # Load from environment
        pass
```

### Feature Flags

```python
# config/features.py (max 30 lines)
FEATURES = {
    'SEMANTIC_SEARCH': True,
    'TIME_TRAVEL': False,
    'EXPERTISE_DETECTION': True,
    'REAL_TIME_UPDATES': False,
}
```

## Build and Deployment

### Build Configuration

```python
# Flask application configuration
from flask import Flask

def create_app():
    app = Flask(__name__)
    app.config.update({
        'DEBUG': True,
        'JSON_SORT_KEYS': False,
        'JSONIFY_PRETTYPRINT_REGULAR': True
    })
    return app
```

### Docker Structure

```dockerfile
# Flask Application Dockerfile (max 30 lines)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5001
CMD ["python", "run_web_demo.py"]
```

## Quality Gates

### Pre-Commit Checks

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: check-file-size
        name: Check file size limits
        entry: scripts/check-file-sizes.sh
        language: bash
        files: \.(js|jsx|py)$
      
      - id: run-tests
        name: Run unit tests
        entry: pytest
        language: system
        pass_filenames: false
      
      - id: check-imports
        name: Check dependency rules
        entry: scripts/check-dependencies.sh
        language: bash
```

### CI/CD Requirements

All builds must pass:
- ✅ File size limits (all files under limits)
- ✅ Test coverage (>80% overall)
- ✅ Type checking (mypy clean)
- ✅ Linting (ruff/black clean)
- ✅ Dependency rules (no violations)
- ✅ Flask application starts successfully
- ✅ E2E tests (pytest tests pass)

## Performance Requirements

### Frontend Performance

| Metric | Target | Maximum |
|--------|--------|---------|
| Initial Load | <3s | 5s |
| FPS (idle) | 60 | 30 |
| FPS (interacting) | 30 | 20 |
| Memory Usage | <200MB | 500MB |
| Bundle Size | <2MB | 3MB |

### Backend Performance

| Operation | Target | Maximum |
|-----------|--------|---------|
| Graph Query | <100ms | 500ms |
| Semantic Search | <200ms | 1s |
| Subgraph Extraction | <150ms | 500ms |
| WebSocket Latency | <50ms | 200ms |

## Monitoring and Observability

### Metrics to Track

```python
# monitoring/metrics.py (max 100 lines)
METRICS = {
    # Frontend
    'viz.fps': 'Current FPS',
    'viz.nodes.count': 'Visible nodes',
    'viz.memory.used': 'Memory usage MB',
    
    # Backend
    'api.latency.p99': '99th percentile latency',
    'db.connections.active': 'Active DB connections',
    'search.queries.per.second': 'Search QPS',
}
```

## Migration Strategy for Existing Code

When implementing this structure in existing codebases:

1. **Phase 1: Assessment** (Week 1)
   - Audit current file sizes
   - Map dependencies
   - Identify violations

2. **Phase 2: Restructure** (Week 2-3)
   - Create new folder structure
   - Split oversized files
   - Update imports

3. **Phase 3: Testing** (Week 4)
   - Achieve 80% coverage
   - Add missing tests
   - Fix failing tests

4. **Phase 4: Documentation** (Week 5)
   - Add README files
   - Update architecture docs
   - Create developer guide

## Success Criteria

A module is considered complete when:

- [ ] All files under size limits
- [ ] Test coverage >80%
- [ ] README.md exists and complete
- [ ] No circular dependencies
- [ ] All public APIs documented
- [ ] Performance targets met
- [ ] Code review approved
- [ ] Integration tests passing
- [ ] E2E tests implemented (if user-facing)
- [ ] Monitoring in place

---

*This codebase structure ensures the Knowledge Network Navigator remains maintainable, testable, and performant while strictly adhering to GL-RDD.md and GL-TDD.md principles. Every developer must follow these guidelines to maintain consistency and quality.*