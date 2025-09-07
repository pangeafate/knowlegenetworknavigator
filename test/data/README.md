# Test Data Directory

This directory contains versioned test datasets for the Knowledge Network Navigator project.

## Directory Structure

```
test/data/
├── v1/              # Version 1.x test data
├── v2/              # Version 2.x test data
├── managed/         # Managed datasets (auto-generated)
└── fixtures/        # Static fixtures for specific tests
```

## Data Versioning Strategy

### Version 1.x (Legacy)
- Basic message and person data structures
- Simple embedding representations
- Limited relationship modeling

### Version 2.x (Current)
- Enhanced data models with full domain entity support
- Realistic embedding vectors with proper dimensions
- Complex relationship modeling (conversations, expertise, knowledge graphs)
- Performance-oriented large datasets

## Usage

### Loading Versioned Data
```python
from test.utils.data_management import create_default_data_manager, DataVersion

# Create data manager
data_manager = create_default_data_manager()

# Load specific version
dataset = data_manager.load_dataset("conversation_basic", DataVersion.V2_0)
```

### Creating New Datasets
```python
from test.utils.data_management import TestDataSeeder

# Create seeder
seeder = TestDataSeeder(data_manager)

# Seed conversation scenario
conversation_data = seeder.seed_conversation_scenario(
    conversation_count=5,
    save_as="my_conversation_test"
)
```

## Data Types

### Messages
- Realistic conversation content
- Proper timestamp sequences
- Diverse message types and authors
- Thread relationship modeling

### Persons
- Realistic names and identifiers
- Activity timeline consistency
- Expertise area modeling
- Participation patterns

### Embeddings
- 768-dimensional vectors (LaBSE compatible)
- Normalized representations
- Semantic similarity clustering
- Domain-specific vector spaces

### Conversations
- Multi-participant dialogues
- Topic coherence
- Realistic timing patterns
- Conflict/resolution flows

## Migration Notes

When migrating test data between versions:

1. Use `TestDataValidator` to check compatibility
2. Update data structures using factory patterns
3. Regenerate embeddings with current dimensions
4. Validate relationship integrity

## Best Practices

1. Always use the factory patterns for new data generation
2. Validate data integrity before using in tests  
3. Use appropriate data volume for test scenarios
4. Clean up generated data after tests
5. Version datasets when schema changes