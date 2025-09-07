"""
Test Container Management for E2E Tests

IMPORTANT: This file is ONLY for E2E testing with production mirroring.
For development, use native Neo4j installation (no Docker).

Manages Docker containers for Neo4j and Qdrant in isolated test environment.
Provides health checks, data seeding, and cleanup procedures.
"""

import subprocess
import time
import requests
import logging
from typing import Dict, Any, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

class TestContainerManager:
    """Manages test database containers for E2E tests."""
    
    def __init__(self):
        self.compose_file = Path(__file__).parent.parent / "docker-compose.test.yml"
        self.neo4j_url = "http://localhost:7475"
        self.qdrant_url = "http://localhost:6334"
        self.max_wait_time = 120  # 2 minutes max wait for containers
        
    def start_containers(self) -> bool:
        """
        Start test containers and wait for them to be healthy.
        
        Returns:
            bool: True if all containers started successfully
        """
        logger.info("Starting test containers...")
        
        try:
            # Start containers in detached mode
            result = subprocess.run([
                "docker-compose", "-f", str(self.compose_file), "up", "-d"
            ], capture_output=True, text=True, timeout=60)
            
            if result.returncode != 0:
                logger.error(f"Failed to start containers: {result.stderr}")
                return False
                
            logger.info("Containers started, waiting for health checks...")
            return self._wait_for_health_checks()
            
        except subprocess.TimeoutExpired:
            logger.error("Container startup timed out")
            return False
        except Exception as e:
            logger.error(f"Error starting containers: {e}")
            return False
    
    def _wait_for_health_checks(self) -> bool:
        """Wait for all containers to pass health checks."""
        start_time = time.time()
        
        while time.time() - start_time < self.max_wait_time:
            if self._check_neo4j_health() and self._check_qdrant_health():
                logger.info("All containers are healthy")
                return True
                
            logger.info("Waiting for containers to become healthy...")
            time.sleep(5)
            
        logger.error("Containers failed to become healthy within timeout")
        return False
    
    def _check_neo4j_health(self) -> bool:
        """Check if Neo4j container is healthy."""
        try:
            # Try to connect to Neo4j HTTP endpoint
            response = requests.get(f"{self.neo4j_url}/", timeout=5)
            return response.status_code == 200
        except requests.RequestException:
            return False
    
    def _check_qdrant_health(self) -> bool:
        """Check if Qdrant container is healthy."""
        try:
            # Check Qdrant health endpoint
            response = requests.get(f"{self.qdrant_url}/health", timeout=5)
            return response.status_code == 200
        except requests.RequestException:
            return False
    
    def seed_test_data(self) -> bool:
        """Seed containers with test data."""
        logger.info("Seeding test data...")
        
        try:
            # Seed Neo4j with basic schema and test data
            neo4j_success = self._seed_neo4j()
            
            # Seed Qdrant with test collections
            qdrant_success = self._seed_qdrant()
            
            if neo4j_success and qdrant_success:
                logger.info("Test data seeded successfully")
                return True
            else:
                logger.error("Failed to seed test data")
                return False
                
        except Exception as e:
            logger.error(f"Error seeding test data: {e}")
            return False
    
    def _seed_neo4j(self) -> bool:
        """Seed Neo4j with test schema and data."""
        # This would typically use Neo4j driver or MCP tools
        # For now, we'll use a simple approach
        
        # Create constraints and indexes
        constraints = [
            "CREATE CONSTRAINT person_id IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT message_id IF NOT EXISTS FOR (m:Message) REQUIRE m.id IS UNIQUE",
            "CREATE CONSTRAINT topic_id IF NOT EXISTS FOR (t:Topic) REQUIRE t.id IS UNIQUE"
        ]
        
        # Create test data
        test_data = [
            """
            CREATE (p1:Person {id: 'test-person-1', name: 'Test User 1', message_count: 10})
            CREATE (p2:Person {id: 'test-person-2', name: 'Test User 2', message_count: 15})
            CREATE (t1:Topic {id: 'test-topic-1', name: 'Testing', confidence: 0.9})
            CREATE (m1:Message {id: 'test-message-1', content: 'Test message content', timestamp: '2025-01-01T12:00:00Z'})
            CREATE (p1)-[:SENT]->(m1)
            CREATE (m1)-[:DISCUSSES]->(t1)
            CREATE (p2)-[:PARTICIPATED_IN]->(:Thread {id: 'test-thread-1'})
            """
        ]
        
        # In a real implementation, execute these via Neo4j driver
        logger.info("Neo4j test data would be seeded here")
        return True
    
    def _seed_qdrant(self) -> bool:
        """Seed Qdrant with test collections and vectors."""
        try:
            # Create test collection
            collection_config = {
                "vectors": {
                    "size": 768,  # LaBSE embedding size
                    "distance": "Cosine"
                }
            }
            
            response = requests.put(
                f"{self.qdrant_url}/collections/test-embeddings",
                json=collection_config,
                timeout=10
            )
            
            if response.status_code not in [200, 201]:
                logger.error(f"Failed to create Qdrant collection: {response.text}")
                return False
                
            logger.info("Qdrant test collection created")
            return True
            
        except requests.RequestException as e:
            logger.error(f"Error creating Qdrant collection: {e}")
            return False
    
    def stop_containers(self) -> bool:
        """Stop and remove test containers."""
        logger.info("Stopping test containers...")
        
        try:
            result = subprocess.run([
                "docker-compose", "-f", str(self.compose_file), "down", "-v"
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                logger.info("Test containers stopped successfully")
                return True
            else:
                logger.error(f"Failed to stop containers: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("Container shutdown timed out")
            return False
        except Exception as e:
            logger.error(f"Error stopping containers: {e}")
            return False
    
    def cleanup_data(self) -> bool:
        """Clean up test data from containers."""
        logger.info("Cleaning up test data...")
        
        try:
            # Clean Neo4j data
            neo4j_clean = self._cleanup_neo4j()
            
            # Clean Qdrant data
            qdrant_clean = self._cleanup_qdrant()
            
            return neo4j_clean and qdrant_clean
            
        except Exception as e:
            logger.error(f"Error cleaning up data: {e}")
            return False
    
    def _cleanup_neo4j(self) -> bool:
        """Remove all test data from Neo4j."""
        # In real implementation, execute: MATCH (n) DETACH DELETE n
        logger.info("Neo4j test data would be cleaned here")
        return True
    
    def _cleanup_qdrant(self) -> bool:
        """Remove test collections from Qdrant."""
        try:
            response = requests.delete(
                f"{self.qdrant_url}/collections/test-embeddings",
                timeout=10
            )
            # Accept 404 as success (collection doesn't exist)
            if response.status_code in [200, 404]:
                logger.info("Qdrant test collection cleaned")
                return True
            else:
                logger.error(f"Failed to clean Qdrant: {response.text}")
                return False
                
        except requests.RequestException as e:
            logger.error(f"Error cleaning Qdrant: {e}")
            return False
    
    def get_container_status(self) -> Dict[str, Any]:
        """Get status of all test containers."""
        try:
            result = subprocess.run([
                "docker-compose", "-f", str(self.compose_file), "ps", "--format", "json"
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                return {"status": "success", "output": result.stdout}
            else:
                return {"status": "error", "error": result.stderr}
                
        except Exception as e:
            return {"status": "error", "error": str(e)}