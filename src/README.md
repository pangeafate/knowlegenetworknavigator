# Source Code Structure

This directory contains the main implementation following GL-RDD (README-Driven Development) layered architecture principles.

## Architecture Overview

The codebase follows a clean layered architecture with clear separation of concerns:

```
src/
├── domain/          # Business logic and core entities
├── application/     # Use cases and application services
├── infrastructure/ # External concerns (parsers, adapters)
└── presentation/   # User interfaces (CLI)
```

## Layer Responsibilities

### Domain Layer (`domain/`)
- **Purpose**: Contains core business logic and domain entities
- **Dependencies**: None (pure business logic)
- **Contents**: 
  - `entities/`: Core business objects (Message, Person, Thread)
  - `value_objects/`: Immutable domain values (Timestamp, Reaction)

### Application Layer (`application/`)
- **Purpose**: Orchestrates domain objects to fulfill use cases
- **Dependencies**: Domain layer only
- **Contents**:
  - `use_cases/`: High-level application workflows
  - `services/`: Application-specific services

### Infrastructure Layer (`infrastructure/`)
- **Purpose**: Handles external concerns and technical implementation details
- **Dependencies**: Domain and Application layers
- **Contents**:
  - `parsers/`: HTML parsing and data extraction
  - `adapters/`: External data source adapters

### Presentation Layer (`presentation/`)
- **Purpose**: User interface and external API concerns
- **Dependencies**: Application layer
- **Contents**:
  - `cli/`: Command-line interface

## Design Principles

- **Maximum 150 lines per file** (GL-RDD requirement)
- **Single Responsibility Principle**: Each module has one clear purpose
- **Dependency Inversion**: High-level modules don't depend on low-level modules
- **Domain-Driven Design**: Business logic drives the architecture
- **Test-First Development**: Every module has comprehensive tests

## Development Guidelines

1. **Start with Domain**: Always define entities and business rules first
2. **Write Tests First**: Follow TDD principles strictly
3. **Keep Files Small**: Break down large files into focused modules
4. **Clear Interfaces**: Define explicit contracts between layers
5. **Document Everything**: Each module includes purpose and usage examples

## Getting Started

1. Review each layer's README for specific module documentation
2. Start with domain entities to understand the business model
3. Examine test files to understand expected behavior
4. Follow the dependency flow: Domain → Application → Infrastructure → Presentation