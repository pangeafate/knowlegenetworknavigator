# Test Coverage Analysis Report

**Generated**: 2025-09-07 18:12:11
**Project**: Knowledge Network Navigator
**GL-RDD Compliance**: File limit 150 lines

## Executive Summary

- **Total Source Files**: 118
- **Total Test Files**: 75
- **Overall Coverage**: 55.9%
- **Oversized Tests**: 59 files exceed limits
- **Missing Tests**: 52 files need tests
- **Architectural Violations**: 0

## Coverage by Architectural Layer

| Layer | Coverage | Status |
|-------|----------|--------|
| **Domain** | 40.9% | ❌ Critical |
| **Application** | 54.5% | ❌ Critical |
| **Infrastructure** | 42.5% | ❌ Critical |
| **Presentation** | 14.3% | ❌ Critical |

## 🚨 Oversized Test Files (Blocking Refactoring)

These 59 test files exceed the GL-RDD limit of 150 lines:

1. **test/unit/application/utils/test_performance_aspect.py** (728 lines) - application layer
2. **test/unit/application/services/test_graph_data_service.py** (594 lines) - application layer
3. **test/unit/application/test_telegram_parsing_service.py** (503 lines) - application layer
4. **test/unit/application/utils/test_service_fallback.py** (473 lines) - application layer
5. **test/unit/application/services/test_data_migration_service_core.py** (455 lines) - application layer
6. **test/unit/presentation/web/test_flask_app.py** (437 lines) - presentation layer
7. **test/unit/infrastructure/databases/qdrant/test_vector_repository.py** (406 lines) - infrastructure layer
8. **test/unit/infrastructure/databases/neo4j/test_neo4j_client.py** (401 lines) - infrastructure layer
9. **test/unit/embeddings/test_message_embedder.py** (396 lines) - unknown layer
10. **test/unit/infrastructure/databases/neo4j/test_schema_manager_enhanced.py** (395 lines) - infrastructure layer

... and 49 more files

**Impact**: These files must be split before source refactoring can proceed safely.
**Priority**: HIGH - Blocking critical path work

## ❌ Missing Test Coverage

These 52 source files lack corresponding test files:

### Application Layer (10 files)
- `src/application/interfaces/data_service_interface.py` → `test/unit/application/interfaces/test_data_service_interface.py`
- `src/application/interfaces/graph_service.py` → `test/unit/application/interfaces/test_graph_service.py`
- `src/application/utils/data_source.py` → `test/unit/application/utils/test_data_source.py`
- `src/application/utils/enhanced_logger.py` → `test/unit/application/utils/test_enhanced_logger.py`
- `src/application/utils/logger_core.py` → `test/unit/application/utils/test_logger_core.py`
- ... and 5 more files

### Domain Layer (13 files)
- `src/application/services/data_migration_service.py` → `test/unit/application/services/test_data_migration_service.py`
- `src/application/services/database_explorer_service.py` → `test/unit/application/services/test_database_explorer_service.py`
- `src/application/services/dependency_container.py` → `test/unit/application/services/test_dependency_container.py`
- `src/application/services/embedding_helpers.py` → `test/unit/application/services/test_embedding_helpers.py`
- `src/application/services/embedding_models.py` → `test/unit/application/services/test_embedding_models.py`
- ... and 8 more files

### Infrastructure Layer (23 files)
- `src/infrastructure/adapters/file_graph_service.py` → `test/unit/infrastructure/adapters/test_file_graph_service.py`
- `src/infrastructure/databases/mcp_neo4j_client.py` → `test/unit/infrastructure/databases/test_mcp_neo4j_client.py`
- `src/infrastructure/databases/neo4j/core_repository.py` → `test/unit/infrastructure/databases/neo4j/test_core_repository.py`
- `src/infrastructure/databases/neo4j/direct_neo4j_data_access.py` → `test/unit/infrastructure/databases/neo4j/test_direct_neo4j_data_access.py`
- `src/infrastructure/databases/neo4j/node_models.py` → `test/unit/infrastructure/databases/neo4j/test_node_models.py`
- ... and 18 more files

### Presentation Layer (6 files)
- `src/presentation/cli/commands.py` → `test/unit/presentation/cli/test_commands.py`
- `src/presentation/cli/main.py` → `test/unit/presentation/cli/test_main.py`
- `src/presentation/web/app_refactored.py` → `test/unit/presentation/web/test_app_refactored.py`
- `src/presentation/web/database_routes.py` → `test/unit/presentation/web/test_database_routes.py`
- `src/presentation/web/graph_routes_refactored.py` → `test/unit/presentation/web/test_graph_routes_refactored.py`
- ... and 1 more files

## 📋 Refactoring Recommendations

### Phase 1: Test Architecture Fix (Critical - Week 1)

**Priority 1: Split Oversized Test Files**

These files must be split before source refactoring:

- `test/unit/application/utils/test_performance_aspect.py` (728 lines) → Split into 3-4 focused files
- `test/unit/application/services/test_graph_data_service.py` (594 lines) → Split into 3-4 focused files
- `test/unit/application/test_telegram_parsing_service.py` (503 lines) → Split into 3-4 focused files
- `test/unit/application/utils/test_service_fallback.py` (473 lines) → Split into 3-4 focused files
- `test/unit/application/services/test_data_migration_service_core.py` (455 lines) → Split into 3-4 focused files

**Splitting Strategy**:
1. Group test methods by concern (core, fallback, transform, error)
2. Create separate files per concern (~150 lines each)
3. Preserve all test coverage during split
4. Maintain fixture sharing where appropriate

### Phase 2: Missing Test Coverage (Week 2)

**Create 52 missing test files**:

Follow TDD approach:
1. Write failing tests first
2. Implement minimal code to pass
3. Refactor with green tests

### Phase 3: Source Refactoring (Weeks 3-4)

With test architecture fixed:
1. Refactor oversized source files with confidence
2. Tests provide safety net for changes
3. Maintain test-source alignment
4. Add tests for new modules created during refactoring

## ✅ Success Criteria

### Test Architecture Compliance
- [ ] **Zero test files > 150 lines** (GL-RDD compliance)
- [ ] **90%+ test coverage** (currently 55.9%)
- [ ] **Zero architectural violations**
- [ ] **All layers have >80% coverage**

### Performance Targets
- [ ] **Unit test suite runs in <2 minutes**
- [ ] **Integration tests run in <5 minutes**
- [ ] **Full test suite runs in <10 minutes**
