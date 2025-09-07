# SP_013: Production Mirroring Test Environment (Phase 1)

## Sprint Overview

**Objective**: Create a test environment that exactly matches production configuration to ensure test environment produces identical results to production for same input data and operations.

**Duration**: 3 days  
**Priority**: High  
**TDD Approach**: Write failing tests first, then implement production-mirroring infrastructure  

## Problem Statement

Currently our test environment uses simplified configurations that differ from production:
- Neo4j test has no authentication vs production authentication
- Qdrant test uses minimal performance settings vs production optimized settings  
- Test environment variables don't match production variables
- Database schemas may have subtle differences that hide integration issues
- MCP tool configurations may not match production setup

This creates a gap where tests pass but production fails, or vice versa, due to configuration mismatches rather than code issues.

## Success Criteria

1. **Identical Database Schemas**
   - Neo4j Person, Message, Thread, Topic nodes match production exactly
   - Qdrant collections have identical vector configurations (768 dimensions, Cosine distance)
   - APOC plugin configurations match production

2. **Matching Environment Variables**
   - Flask application settings identical to production
   - Database connection strings and authentication match
   - Embedding model configurations (LaBSE, vector dimensions) identical

3. **Service Configuration Parity**
   - Docker container configurations mirror production exactly
   - Port mappings, network settings, memory limits match
   - Performance characteristics similar (within testing constraints)

4. **Data Format Consistency**
   - HTML parsing configurations match production data processing
   - Vector embedding dimensions and normalization identical
   - API response formats and data structures match exactly

## Technical Implementation Plan

### Phase 1A: Test Infrastructure (TDD)
1. **Write failing tests** that validate production configuration matching:
   - Neo4j schema validation tests
   - Qdrant collection configuration tests  
   - Environment variable matching tests
   - MCP tool configuration tests

### Phase 1B: Production Mirror Files
1. **`.env.test`**: Production-exact environment variables
2. **`docker-compose.production-mirror.yml`**: Production-mirroring containers
3. **`test/config/production-mirror-config.json`**: Centralized configuration validation
4. **`test/utils/production_environment.py`**: Environment setup and validation utilities

### Phase 1C: Configuration Matching
1. **Database Authentication**: Match production Neo4j authentication
2. **Memory & Performance**: Use production-equivalent resource limits
3. **Plugin Configuration**: Identical APOC and other plugin setups
4. **Network Configuration**: Mirror production network topology

## File Structure (GL-RDD Compliant)

```
├── .env.test (< 150 lines)
├── docker-compose.production-mirror.yml (< 150 lines)
├── test/
│   ├── config/
│   │   └── production-mirror-config.json (< 150 lines)
│   ├── utils/
│   │   └── production_environment.py (< 150 lines)
│   └── integration/
│       ├── test_production_mirror_neo4j.py (< 150 lines)
│       ├── test_production_mirror_qdrant.py (< 150 lines)
│       └── test_production_mirror_validation.py (< 150 lines)
```

## Validation Strategy

### Automated Tests
- Compare Neo4j constraints, indexes, and procedures between test and production
- Validate Qdrant collection parameters (dimensions, distance metrics, storage)
- Verify environment variable presence and values
- Test MCP tool connectivity and configuration

### Manual Validation
- Process identical HTML data through both environments
- Compare embedding outputs and vector storage
- Verify API response structures and data types
- Test error handling behavior consistency

## Risk Mitigation

1. **Performance Impact**: Use similar but scaled-down resource limits for tests
2. **Data Persistence**: Maintain ephemeral test data while matching production schema
3. **Security**: Use secure but test-appropriate credentials
4. **Resource Usage**: Optimize for CI/CD pipeline efficiency while maintaining accuracy

## Dependencies

- Existing docker-compose.yml (production configuration reference)
- Existing .env (production environment variables reference)  
- Neo4j 5.15 Community Edition
- Qdrant v1.7.4
- Current test infrastructure

## Deliverables

1. **Test Environment Files**
   - Production-mirroring Docker Compose configuration
   - Production-matching environment variables
   - Configuration validation utilities

2. **Validation Tests**
   - Schema matching tests
   - Configuration validation tests
   - Data processing consistency tests

3. **Documentation Updates**
   - Updated PROJECT_ROADMAP.md
   - Updated PROGRESS.md with Phase 1 completion
   - Testing guidelines for production mirror usage

## Integration Points

- **SP_022**: 3D Graph Initialization (current active sprint)
- **SP_010**: Playwright E2E Testing (future sprint requiring production-like environment)
- **SP_007**: Admin Observability (will benefit from production-accurate monitoring)

## Next Phase Preview

Phase 2 will focus on comprehensive E2E testing with the production-mirroring environment, ensuring all user stories work exactly as in production with real-world data scenarios.