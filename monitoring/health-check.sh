#!/bin/bash

# Simple Health Check Script for Knowledge Network Navigator
# Checks essential services without complex monitoring overhead

echo "🔍 Knowledge Network Navigator - Health Check"
echo "=============================================="

# Check main application
if curl -s http://localhost:5001 > /dev/null; then
    echo "✅ Main Application: Running (localhost:5001)"
else
    echo "❌ Main Application: Not accessible (localhost:5001)"
fi

# Check Neo4j database
if curl -s -u neo4j:password http://localhost:7474 > /dev/null; then
    echo "✅ Neo4j Database: Running (localhost:7474)"
else
    echo "❌ Neo4j Database: Not accessible (localhost:7474)"
fi

# Check Qdrant vector database
if curl -s http://localhost:6333/health > /dev/null; then
    echo "✅ Qdrant Vector DB: Running (localhost:6333)"
else
    echo "❌ Qdrant Vector DB: Not accessible (localhost:6333)"
fi

echo ""
echo "Quick status check complete. For detailed investigation, check individual services."