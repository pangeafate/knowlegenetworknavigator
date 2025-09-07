#!/bin/bash

# Knowledge Network Navigator - Database Startup Script
# Starts Neo4j and Qdrant databases using Docker Compose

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

echo -e "${BLUE}Knowledge Network Navigator - Database Startup${NC}"
echo "=================================================="

# Change to project root
cd "${PROJECT_ROOT}"

# Check if Docker is running
echo -e "${YELLOW}Checking Docker status...${NC}"
if ! docker info >/dev/null 2>&1; then
    echo -e "${RED}Error: Docker is not running. Please start Docker and try again.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Docker is running${NC}"

# Check for required files
echo -e "${YELLOW}Checking required files...${NC}"
if [[ ! -f "docker-compose.yml" ]]; then
    echo -e "${RED}Error: docker-compose.yml not found in project root${NC}"
    exit 1
fi
echo -e "${GREEN}✓ docker-compose.yml found${NC}"

if [[ ! -f ".env" ]]; then
    echo -e "${YELLOW}Warning: .env file not found. Using default values${NC}"
else
    echo -e "${GREEN}✓ .env file found${NC}"
fi

# Start databases
echo -e "${YELLOW}Starting databases...${NC}"
docker compose up -d neo4j qdrant

# Wait for services to be ready
echo -e "${YELLOW}Waiting for databases to be ready...${NC}"

# Check Neo4j health
echo -e "${BLUE}Checking Neo4j status...${NC}"
max_attempts=60
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if docker compose exec -T neo4j cypher-shell -u neo4j -p password "RETURN 1" >/dev/null 2>&1; then
        echo -e "${GREEN}✓ Neo4j is ready${NC}"
        break
    fi
    attempt=$((attempt + 1))
    echo -n "."
    sleep 1
done

if [ $attempt -eq $max_attempts ]; then
    echo -e "${RED}Error: Neo4j failed to start within ${max_attempts} seconds${NC}"
    exit 1
fi

# Check Qdrant health
echo -e "${BLUE}Checking Qdrant status...${NC}"
max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if curl -s http://localhost:6333/health >/dev/null 2>&1; then
        echo -e "${GREEN}✓ Qdrant is ready${NC}"
        break
    fi
    attempt=$((attempt + 1))
    echo -n "."
    sleep 1
done

if [ $attempt -eq $max_attempts ]; then
    echo -e "${RED}Error: Qdrant failed to start within ${max_attempts} seconds${NC}"
    exit 1
fi

echo
echo -e "${GREEN}=================================================="
echo -e "Database Services Started Successfully!"
echo -e "==================================================${NC}"
echo
echo -e "${BLUE}Service URLs:${NC}"
echo "• Neo4j Browser: http://localhost:7474"
echo "• Neo4j Bolt: bolt://localhost:7687"
echo "• Qdrant REST API: http://localhost:6333"
echo "• Qdrant Dashboard: http://localhost:6333/dashboard"
echo
echo -e "${BLUE}Credentials:${NC}"
echo "• Neo4j Username: neo4j"
echo "• Neo4j Password: password"
echo "• Qdrant: No authentication required (development mode)"
echo
echo -e "${YELLOW}Next Steps:${NC}"
echo "1. Initialize database schemas: ./scripts/database/init-schemas.sh"
echo "2. Test MCP connections: python -m src.infrastructure.databases.test_connections"
echo "3. Import data: python -m src.application.services.data_migration_service"
echo