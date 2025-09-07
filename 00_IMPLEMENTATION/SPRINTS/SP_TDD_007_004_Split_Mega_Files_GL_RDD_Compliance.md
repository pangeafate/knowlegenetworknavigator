# Sprint SP_TDD_007_004: Split Mega-Files to GL-RDD Compliance

## Sprint Goal
Split the oversized `test/factories/data_builders.py` (1,015 lines) into 6 focused modules adhering to GL-RDD 200-line limit while maintaining backward compatibility and implementing proper Single Responsibility Principle (SRP) boundaries.

## Epic
Epic TDD-007: Critical Infrastructure Repair and Cleanup

## Features
- F-TDD-007-004: Split Mega-Files to GL-RDD Compliance

## Problem Statement
The analysis identified that `test/factories/data_builders.py` exceeds the GL-RDD 200-line limit by 815 lines (1,015 total). This mega-file violates SRP by combining multiple factory types, shared data classes, and utility functions into a single module, making it difficult to maintain and test effectively.

## Technical Approach

### Current Structure Analysis
```python
# data_builders.py (1,015 lines) - VIOLATIONS:
# 1. Multiple factory builder classes (SRP violation)
# 2. Shared data classes mixed with builders
# 3. Complex result objects co-located with builders
# 4. No clear architectural boundaries
```

### Proposed Split Strategy
Split into 6 focused modules, each under 200 lines:

1. **`conversation_builder.py`** (~150 lines)
   - ConversationBuilder class
   - ConversationResult dataclass
   - Message generation utilities

2. **`knowledge_graph_builder.py`** (~150 lines)
   - KnowledgeGraphBuilder class
   - KnowledgeGraphResult, KnowledgeEdge, PrerequisiteEdge dataclasses
   - Graph relationship utilities

3. **`user_journey_builder.py`** (~150 lines)
   - UserJourneyBuilder class
   - UserJourneyResult dataclass
   - Journey timing and path utilities

4. **`embedding_space_builder.py`** (~150 lines)
   - EmbeddingSpaceBuilder class
   - EmbeddingSpaceResult, SemanticCluster dataclasses
   - Vector manipulation utilities

5. **`test_scenario_builder.py`** (~150 lines)
   - TestScenarioBuilder class
   - TestScenarioResult dataclass
   - Scenario generation utilities

6. **`shared_dataclasses.py`** (~100 lines)
   - Common enums and shared types
   - Base configuration classes
   - Utility functions used across builders

### Implementation Strategy

#### Phase 1: Extract Shared Components
```python
# shared_dataclasses.py
# - Move shared imports
# - Extract common enums and base classes
# - Create utility functions used across modules
```

#### Phase 2: Split Builder Classes
Extract each builder into its own module with:
- Single builder class
- Associated result dataclass
- Private helper methods
- Focused imports

#### Phase 3: Create Barrel Pattern
```python
# __init__.py
from .conversation_builder import ConversationBuilder, ConversationResult
from .knowledge_graph_builder import KnowledgeGraphBuilder, KnowledgeGraphResult
from .user_journey_builder import UserJourneyBuilder, UserJourneyResult
from .embedding_space_builder import EmbeddingSpaceBuilder, EmbeddingSpaceResult
from .test_scenario_builder import TestScenarioBuilder, TestScenarioResult
from .shared_dataclasses import *

__all__ = [
    'ConversationBuilder', 'ConversationResult',
    'KnowledgeGraphBuilder', 'KnowledgeGraphResult', 
    'UserJourneyBuilder', 'UserJourneyResult',
    'EmbeddingSpaceBuilder', 'EmbeddingSpaceResult',
    'TestScenarioBuilder', 'TestScenarioResult',
    # ... other exports
]
```

## Success Criteria

### Primary Success Criteria
- [ ] All 6 new modules are under 200 lines (GL-RDD compliance)
- [ ] Each module has a single, clear responsibility (SRP compliance)
- [ ] Backward compatibility maintained through barrel pattern
- [ ] All existing imports continue to work without modification
- [ ] No functionality is lost or changed

### Quality Criteria
- [ ] Each module has comprehensive unit tests (TDD approach)
- [ ] Test coverage remains at or above current levels
- [ ] All modules have clear docstrings and documentation
- [ ] Import graph has no circular dependencies
- [ ] Each module can be tested in isolation

### Performance Criteria
- [ ] Import time is not significantly increased
- [ ] Memory usage remains comparable
- [ ] No performance regression in test execution

## Risks and Mitigations

### Risk 1: Breaking Existing Imports
**Probability**: Medium  
**Impact**: High  
**Mitigation**: Use comprehensive barrel pattern in `__init__.py` to maintain all existing import paths

### Risk 2: Circular Dependencies
**Probability**: Medium  
**Impact**: Medium  
**Mitigation**: Careful dependency analysis and use of shared_dataclasses.py for common types

### Risk 3: Lost Functionality During Split
**Probability**: Low  
**Impact**: High  
**Mitigation**: Comprehensive test suite validation before and after split

## Testing Strategy

### Unit Testing Approach
1. **Pre-Split Validation**
   - Run all existing tests to establish baseline
   - Document all current functionality and behaviors
   - Create integration tests for complex interactions

2. **During Split**
   - Write failing tests for each new module (TDD)
   - Test each module in isolation
   - Validate private method behavior

3. **Post-Split Validation**
   - Run complete test suite to ensure no regressions
   - Test all import paths work correctly
   - Verify backward compatibility

### Test Coverage Requirements
- Each new module: 90% test coverage minimum
- Integration tests: Cover inter-module interactions
- Import tests: Verify all public APIs accessible

## File Organization

### New Structure
```
test/factories/
├── data_builders/           # New package directory
│   ├── __init__.py         # Barrel pattern exports
│   ├── shared_dataclasses.py      (~100 lines)
│   ├── conversation_builder.py    (~150 lines)
│   ├── knowledge_graph_builder.py (~150 lines) 
│   ├── user_journey_builder.py    (~150 lines)
│   ├── embedding_space_builder.py (~150 lines)
│   └── test_scenario_builder.py   (~150 lines)
└── data_builders.py        # REMOVED after migration
```

### Migration Steps
1. Create new `data_builders/` package directory
2. Extract and create each focused module
3. Create comprehensive `__init__.py` with all exports
4. Update any direct file imports to use package imports
5. Remove original `data_builders.py` file
6. Run full test suite validation

## Dependencies
- No new external dependencies required
- All existing factory dependencies maintained
- Test framework compatibility preserved

## Definition of Done
- [ ] All 6 modules created and under 200 lines each
- [ ] Backward compatibility maintained (zero breaking changes)
- [ ] All tests pass (existing + new module tests)
- [ ] Documentation updated for new structure
- [ ] Code review completed and approved
- [ ] GL-RDD compliance verified across all new files

## Timeline
**Duration**: 1-2 days  
**Effort Estimate**: 12-16 story points  

### Day 1: Analysis and Core Split
- Extract shared components
- Create first 3 modules (conversation, knowledge_graph, user_journey)
- Implement barrel pattern

### Day 2: Complete Split and Validation  
- Create remaining 3 modules (embedding_space, test_scenario, shared)
- Comprehensive testing and validation
- Documentation and cleanup

## Success Metrics
- **GL-RDD Compliance**: 100% of files under 200 lines
- **SRP Compliance**: Each module has single, clear responsibility  
- **Backward Compatibility**: 100% of existing imports work unchanged
- **Test Coverage**: Maintained or improved coverage across all modules
- **Performance**: No measurable degradation in import/execution time

This sprint directly addresses the GL-RDD architectural compliance by splitting the largest violating file into properly bounded, focused modules while maintaining system stability and test coverage.