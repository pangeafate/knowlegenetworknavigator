#!/bin/bash

# Knowledge Network Navigator - Database Shutdown Script
# Safely stops Neo4j and Qdrant databases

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

echo -e "${BLUE}Knowledge Network Navigator - Database Shutdown${NC}"
echo "==============================================="

# Change to project root
cd "${PROJECT_ROOT}"

# Parse command line arguments
FORCE=false
REMOVE_DATA=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -f|--force)
            FORCE=true
            shift
            ;;
        --remove-data)
            REMOVE_DATA=true
            shift
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo
            echo "Options:"
            echo "  -f, --force       Force stop containers"
            echo "  --remove-data     Remove all database volumes (DESTRUCTIVE!)"
            echo "  -h, --help        Show this help message"
            echo
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo -e "${YELLOW}Docker is not running. Nothing to stop.${NC}"
    exit 0
fi

# Stop services
if [ "$FORCE" = true ]; then
    echo -e "${YELLOW}Force stopping database services...${NC}"
    docker compose kill neo4j qdrant 2>/dev/null || true
else
    echo -e "${YELLOW}Gracefully stopping database services...${NC}"
    docker compose stop neo4j qdrant
fi

# Remove containers
echo -e "${YELLOW}Removing containers...${NC}"
docker compose rm -f neo4j qdrant 2>/dev/null || true

# Remove data if requested
if [ "$REMOVE_DATA" = true ]; then
    echo -e "${RED}WARNING: This will permanently delete all database data!${NC}"
    read -p "Are you sure you want to continue? (yes/no): " confirm
    
    if [ "$confirm" = "yes" ]; then
        echo -e "${YELLOW}Removing database volumes...${NC}"
        docker volume rm -f knn-neo4j-data 2>/dev/null || true
        docker volume rm -f knn-neo4j-logs 2>/dev/null || true
        docker volume rm -f knn-neo4j-import 2>/dev/null || true
        docker volume rm -f knn-neo4j-plugins 2>/dev/null || true
        docker volume rm -f knn-qdrant-storage 2>/dev/null || true
        docker volume rm -f knn-qdrant-snapshots 2>/dev/null || true
        echo -e "${GREEN}✓ All database volumes removed${NC}"
    else
        echo -e "${YELLOW}Data volumes preserved${NC}"
    fi
fi

# Clean up dangling images (optional)
echo -e "${YELLOW}Cleaning up unused Docker resources...${NC}"
docker system prune -f >/dev/null 2>&1 || true

echo
echo -e "${GREEN}=================================================="
echo -e "Database Services Stopped Successfully!"
echo -e "==================================================${NC}"
echo

# Show status
if [ "$REMOVE_DATA" = true ]; then
    echo -e "${BLUE}Status: All databases stopped and data removed${NC}"
    echo -e "${YELLOW}To restart with fresh databases:${NC}"
    echo "1. ./scripts/database/start-databases.sh"
    echo "2. ./scripts/database/init-schemas.sh"
else
    echo -e "${BLUE}Status: Databases stopped, data preserved${NC}"
    echo -e "${YELLOW}To restart:${NC}"
    echo "./scripts/database/start-databases.sh"
fi
echo