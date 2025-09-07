#!/bin/bash

# Knowledge Network Navigator - Database Schema Initialization
# Creates Neo4j constraints/indexes and Qdrant collections

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

echo -e "${BLUE}Knowledge Network Navigator - Schema Initialization${NC}"
echo "================================================="

# Change to project root
cd "${PROJECT_ROOT}"

# Check if databases are running
echo -e "${YELLOW}Checking database connections...${NC}"

# Check Neo4j
if ! docker compose exec -T neo4j cypher-shell -u neo4j -p password "RETURN 1" >/dev/null 2>&1; then
    echo -e "${RED}Error: Neo4j is not running or not accessible${NC}"
    echo "Please run: ./scripts/database/start-databases.sh"
    exit 1
fi
echo -e "${GREEN}✓ Neo4j connection verified${NC}"

# Check Qdrant
if ! curl -s http://localhost:6333/health >/dev/null 2>&1; then
    echo -e "${RED}Error: Qdrant is not running or not accessible${NC}"
    echo "Please run: ./scripts/database/start-databases.sh"
    exit 1
fi
echo -e "${GREEN}✓ Qdrant connection verified${NC}"

# Initialize Neo4j Schema
echo -e "${YELLOW}Initializing Neo4j schema...${NC}"

# Create constraints
echo -e "${BLUE}Creating Neo4j constraints...${NC}"
docker compose exec -T neo4j cypher-shell -u neo4j -p password << 'EOF'
// Create unique constraints
CREATE CONSTRAINT person_id IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE;
CREATE CONSTRAINT message_id IF NOT EXISTS FOR (m:Message) REQUIRE m.id IS UNIQUE;
CREATE CONSTRAINT thread_id IF NOT EXISTS FOR (t:Thread) REQUIRE t.id IS UNIQUE;
CREATE CONSTRAINT topic_id IF NOT EXISTS FOR (tp:Topic) REQUIRE tp.id IS UNIQUE;

// Show created constraints
SHOW CONSTRAINTS;
EOF

echo -e "${GREEN}✓ Neo4j constraints created${NC}"

# Create indexes
echo -e "${BLUE}Creating Neo4j indexes...${NC}"
docker compose exec -T neo4j cypher-shell -u neo4j -p password << 'EOF'
// Performance indexes
CREATE INDEX person_name IF NOT EXISTS FOR (p:Person) ON (p.name);
CREATE INDEX message_timestamp IF NOT EXISTS FOR (m:Message) ON (m.timestamp);
CREATE INDEX message_type IF NOT EXISTS FOR (m:Message) ON (m.type);
CREATE INDEX message_language IF NOT EXISTS FOR (m:Message) ON (m.language);
CREATE INDEX thread_started_at IF NOT EXISTS FOR (t:Thread) ON (t.started_at);

// Full-text search indexes
CREATE FULLTEXT INDEX message_content IF NOT EXISTS FOR (m:Message) ON EACH [m.content];
CREATE FULLTEXT INDEX person_search IF NOT EXISTS FOR (p:Person) ON EACH [p.name];

// Show created indexes
SHOW INDEXES;
EOF

echo -e "${GREEN}✓ Neo4j indexes created${NC}"

# Initialize Qdrant Collections
echo -e "${YELLOW}Initializing Qdrant collections...${NC}"

# Messages collection
echo -e "${BLUE}Creating messages collection...${NC}"
curl -X PUT "http://localhost:6333/collections/messages" \
  -H "Content-Type: application/json" \
  -d '{
    "vectors": {
      "size": 768,
      "distance": "Cosine"
    },
    "optimizers_config": {
      "deleted_threshold": 0.2,
      "vacuum_min_vector_number": 1000,
      "default_segment_number": 0
    },
    "replication_factor": 1,
    "write_consistency_factor": 1
  }' >/dev/null 2>&1

echo -e "${GREEN}✓ Messages collection created${NC}"

# Persons collection  
echo -e "${BLUE}Creating persons collection...${NC}"
curl -X PUT "http://localhost:6333/collections/persons" \
  -H "Content-Type: application/json" \
  -d '{
    "vectors": {
      "size": 768,
      "distance": "Cosine"
    },
    "optimizers_config": {
      "deleted_threshold": 0.2,
      "vacuum_min_vector_number": 1000,
      "default_segment_number": 0
    },
    "replication_factor": 1,
    "write_consistency_factor": 1
  }' >/dev/null 2>&1

echo -e "${GREEN}✓ Persons collection created${NC}"

# Threads collection
echo -e "${BLUE}Creating threads collection...${NC}"
curl -X PUT "http://localhost:6333/collections/threads" \
  -H "Content-Type: application/json" \
  -d '{
    "vectors": {
      "size": 768,
      "distance": "Cosine"
    },
    "optimizers_config": {
      "deleted_threshold": 0.2,
      "vacuum_min_vector_number": 1000,
      "default_segment_number": 0
    },
    "replication_factor": 1,
    "write_consistency_factor": 1
  }' >/dev/null 2>&1

echo -e "${GREEN}✓ Threads collection created${NC}"

# Verify collections
echo -e "${BLUE}Verifying collections...${NC}"
collections=$(curl -s "http://localhost:6333/collections" | jq -r '.result.collections[] | .name' | sort)
echo "Created collections:"
echo "$collections" | while read -r collection; do
    echo "  • $collection"
done

echo
echo -e "${GREEN}=================================================="
echo -e "Database Schemas Initialized Successfully!"
echo -e "==================================================${NC}"
echo
echo -e "${BLUE}Next Steps:${NC}"
echo "1. Test schema: ./scripts/database/test-connections.sh"
echo "2. Import data: python -m src.application.services.data_migration_service"
echo "3. Verify data: ./scripts/database/validate-data.sh"
echo