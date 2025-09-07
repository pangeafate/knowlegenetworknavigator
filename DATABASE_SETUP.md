# Knowledge Network Navigator - Database Setup Guide

This guide provides complete setup instructions for the Neo4j and Qdrant databases required by the Knowledge Network Navigator project.

## Overview

The project uses two databases with **native installations** (no Docker required):
- **Neo4j Community Edition 5.x**: Graph database for storing message relationships, user interactions, and conversation threads
- **Qdrant**: Vector database for semantic search using 768-dimensional embeddings (LaBSE model)

## Quick Start

### 1. Prerequisites

- macOS with Homebrew installed (or appropriate package manager for your OS)
- At least 2GB available RAM for databases
- Ports 7474, 7687, and 6333 available

### 2. Install & Start Databases

```bash
# Install Neo4j Community Edition natively
brew install neo4j

# Set initial Neo4j password
neo4j-admin dbms set-initial-password password123

# Start Neo4j (choose one method)
# Method 1: Service mode (recommended)
brew services start neo4j

# Method 2: Console mode (for development/debugging)
neo4j console

# Install Qdrant (if using native Qdrant)
# Note: Currently using embedded Qdrant Python client for simplicity

# Test connections
curl http://localhost:7474  # Neo4j HTTP interface
# curl http://localhost:6333  # Qdrant (if using native)
```

### 3. Access Interfaces

- **Neo4j Browser**: http://localhost:7474 (neo4j/password)
- **Neo4j Bolt**: bolt://localhost:7687
- **Qdrant API**: http://localhost:6333
- **Qdrant Dashboard**: http://localhost:6333/dashboard

## Configuration

### Environment Variables (.env)

The setup uses environment variables for configuration. Key settings:

```env
# Neo4j Configuration
NEO4J_USER=neo4j
NEO4J_PASSWORD=password
NEO4J_HTTP_PORT=7474
NEO4J_BOLT_PORT=7687

# Memory Settings (Development)
NEO4J_HEAP_INITIAL=512m
NEO4J_HEAP_MAX=1G
NEO4J_PAGECACHE=256m

# Qdrant Configuration  
QDRANT_HTTP_PORT=6333
QDRANT_GRPC_PORT=6334

# Vector Settings
VECTOR_DIMENSION=768
VECTOR_DISTANCE_METRIC=Cosine
```

### Neo4j Configuration

The Neo4j setup includes:
- APOC plugin for bulk operations
- Optimized memory settings for development
- Proper security configuration
- Health checks and persistent volumes

### Qdrant Configuration

The Qdrant setup includes:
- Three collections: messages, persons, threads
- 768-dimensional vectors (LaBSE compatible)
- Cosine distance metric for similarity
- Performance optimization for development

## Database Schemas

### Neo4j Graph Schema

```cypher
// Core Nodes
(:Person {id, name, first_seen, last_seen, message_count, vector_id})
(:Message {id, content, timestamp, type, language, vector_id})
(:Thread {id, started_at, last_activity, participant_count})
(:Topic {id, name, level, confidence, parent_id})

// Relationships
(:Person)-[:SENT]->(:Message)
(:Message)-[:REPLIED_TO]->(:Message)
(:Person)-[:REACTED_TO {emoji, timestamp}]->(:Message)
(:Message)-[:BELONGS_TO]->(:Thread)
(:Person)-[:PARTICIPATED_IN]->(:Thread)
(:Message)-[:DISCUSSES]->(:Topic)
```

### Qdrant Collections

#### Messages Collection
- **Vectors**: 768 dimensions, Cosine distance
- **Payload**: message_id, author, timestamp, thread_id, content_preview

#### Persons Collection
- **Vectors**: 768 dimensions, Cosine distance  
- **Payload**: person_id, name, message_count, expertise_areas

#### Threads Collection
- **Vectors**: 768 dimensions, Cosine distance
- **Payload**: thread_id, participants, message_count, topic_summary

## Management Scripts

### Start Databases
```bash
./scripts/database/start-databases.sh
```
- Starts Neo4j and Qdrant containers
- Waits for services to be ready
- Displays connection information

### Initialize Schemas
```bash
./scripts/database/init-schemas.sh
```
- Creates Neo4j constraints and indexes
- Creates Qdrant collections with proper configuration
- Validates setup

### Test Connections
```bash
./scripts/database/test-connections.sh
```
- Tests direct database connections
- Validates schemas and collections
- Tests MCP integration (when available)
- Runs basic performance tests

### Stop Databases
```bash
# Graceful shutdown
./scripts/database/stop-databases.sh

# Force stop
./scripts/database/stop-databases.sh --force

# Remove all data (DESTRUCTIVE!)
./scripts/database/stop-databases.sh --remove-data
```

## Performance Tuning

### Neo4j Performance

#### Memory Settings
```env
NEO4J_HEAP_INITIAL=512m    # Initial heap size
NEO4J_HEAP_MAX=1G          # Maximum heap size
NEO4J_PAGECACHE=256m       # Page cache size
```

#### Production Settings
For production workloads, increase memory:
```env
NEO4J_HEAP_INITIAL=2G
NEO4J_HEAP_MAX=4G
NEO4J_PAGECACHE=1G
```

### Qdrant Performance

#### Development Settings
- 4 search threads
- 2 optimization threads
- 32MB max request size

#### Production Settings
Adjust based on hardware:
```env
QDRANT__STORAGE__PERFORMANCE__MAX_SEARCH_THREADS=8
QDRANT__STORAGE__PERFORMANCE__MAX_OPTIMIZATION_THREADS=4
```

## MCP Integration

The project uses Model Context Protocol (MCP) for Neo4j integration:

```python
# Example MCP usage
from mcp__neo4j_database import read_neo4j_cypher, write_neo4j_cypher

# Read data
result = read_neo4j_cypher("MATCH (n:Person) RETURN count(n) as person_count")

# Write data
write_neo4j_cypher(
    "CREATE (p:Person {id: $id, name: $name})",
    {"id": "user123", "name": "John Doe"}
)
```

## Backup and Recovery

### Neo4j Backup
```bash
# Create backup (native installation)
neo4j-admin database backup --to-path=./backups neo4j

# Restore from backup (stop Neo4j service first)
brew services stop neo4j
neo4j-admin database restore --from-path=./backups/neo4j
brew services start neo4j
```

### Qdrant Backup
```bash
# Create snapshot
curl -X POST http://localhost:6333/collections/messages/snapshots

# List snapshots
curl http://localhost:6333/collections/messages/snapshots
```

## Monitoring and Health Checks

### Neo4j Health Check
```bash
# Direct cypher query (native installation)
cypher-shell -u neo4j -p password123 "RETURN 'healthy' as status"

# HTTP endpoint
curl http://localhost:7474/db/data/

# Check service status
brew services list | grep neo4j
```

### Qdrant Health Check
```bash
# Health endpoint (if using native Qdrant)
curl http://localhost:6333/health

# Collection info (if using native Qdrant)
curl http://localhost:6333/collections

# Note: Currently using embedded Qdrant Python client
```

## Troubleshooting

### Common Issues

#### Neo4j Won't Start
1. Check available memory (needs 512MB+ heap)
2. Verify port 7474 and 7687 are available
3. Check service logs: `brew services list | grep neo4j`
4. Try console mode: `neo4j console` to see error details
5. Check Neo4j configuration: `/opt/homebrew/etc/neo4j/neo4j.conf`

#### Qdrant Connection Failed
1. Verify port 6333 is available (if using native Qdrant)
2. Currently using embedded client - check Python logs
3. Test with curl: `curl http://localhost:6333/health`

#### MCP Connection Issues
1. Ensure Neo4j is running and accessible
2. Check credentials in .env file
3. Verify MCP server configuration

### Performance Issues

#### Slow Neo4j Queries
1. Check available memory allocation
2. Review query patterns for missing indexes
3. Use EXPLAIN/PROFILE for query optimization

#### Slow Qdrant Searches
1. Verify proper indexing
2. Check vector dimensions match (768)
3. Monitor memory usage during searches

## Data Import Pipeline

### Overview
The data import pipeline consists of:

1. **Parsed Data**: From SP_001 Telegram HTML parser (1,478 messages)
2. **Graph Import**: Transform and load into Neo4j
3. **Vector Generation**: Create embeddings using LaBSE
4. **Vector Storage**: Store in Qdrant with metadata

### Import Process
```bash
# 1. Start databases
./scripts/database/start-databases.sh

# 2. Initialize schemas
./scripts/database/init-schemas.sh

# 3. Import parsed data (when implemented)
python -m src.application.services.data_migration_service

# 4. Generate embeddings (when implemented)  
python -m src.infrastructure.embeddings.embedding_pipeline

# 5. Validate import
./scripts/database/validate-data.sh
```

## Security Considerations

### Development Environment
- Default credentials (neo4j/password)
- No encryption in transit
- Local access only

### Production Environment
- Change default passwords
- Enable SSL/TLS
- Configure firewall rules
- Regular security updates

## Native Configuration

### Neo4j Configuration

Native Neo4j installation uses configuration files at:
- **Config**: `/opt/homebrew/etc/neo4j/neo4j.conf` (Homebrew on macOS)
- **Data**: `/opt/homebrew/var/neo4j/data/`
- **Logs**: `/opt/homebrew/var/log/neo4j/`

Key settings for development:
```properties
# Enable HTTP connector
server.http.enabled=true
server.http.listen_address=:7474

# Enable Bolt connector  
server.bolt.enabled=true
server.bolt.listen_address=:7687

# Set initial heap size
server.memory.heap.initial_size=512m
server.memory.heap.max_size=1G
```

### Qdrant Configuration

Currently using embedded Qdrant Python client. For native Qdrant:

```bash
# Install native Qdrant (optional)
# Follow official Qdrant installation for your OS

# Configuration would be in qdrant config file
# Default port: 6333
```

## Version Information

- **Neo4j**: 2025.08.0 Community Edition (native installation)
- **Qdrant**: Embedded Python client (or native 1.7.4+ if installed)
- **Installation Method**: Native (Homebrew on macOS)
- **APOC Plugin**: Available via Neo4j plugin system
- **Vector Dimensions**: 768 (LaBSE)

## Support

For issues related to:
- **Database setup**: Check troubleshooting section above
- **MCP integration**: Verify connection parameters
- **Performance**: Review tuning recommendations
- **Data import**: Ensure schemas are initialized

---

*This setup is part of Sprint SP_002: Database Infrastructure for the Knowledge Network Navigator project.*