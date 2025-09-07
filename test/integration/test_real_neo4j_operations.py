"""
Integration tests for real Neo4j operations using Testcontainers.

This module tests critical Neo4j paths with real database containers,
replacing mocked databases with actual Neo4j instances to catch real
integration issues that mocks miss.

Critical paths tested:
- Schema management and APOC operations  
- Node and relationship CRUD operations
- Graph queries with complex patterns
- Transaction handling and rollbacks
- Concurrent access patterns
- Performance characteristics

Uses Testcontainers to provide isolated, real Neo4j instances.
"""
import asyncio
import time
from typing import Any, Dict, List
from unittest.mock import patch

import pytest
from neo4j import GraphDatabase

# # from test.utils.containers import ContainerManager  # Docker removed  # Docker removed
from src.infrastructure.databases.neo4j.neo4j_client import Neo4jClient
from src.infrastructure.databases.neo4j.node_repository import NodeRepository
from src.infrastructure.databases.neo4j.schema_manager import SchemaManager


@pytest.mark.integration
class TestRealNeo4jOperations:
    """Test real Neo4j operations with actual database containers."""
    
    def test_real_neo4j_connection_health(self, container_manager: ContainerManager):
        """Test that real Neo4j container connection works."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        
        # Act & Assert
        with driver.session() as session:
            result = session.run("RETURN 1 as test")
            record = result.single()
            
        assert record["test"] == 1
        
    def test_real_schema_operations(self, container_manager: ContainerManager):
        """Test schema operations with real Neo4j using APOC."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        
        with driver.session() as session:
            # Act - Create constraints and indexes
            session.run("CREATE CONSTRAINT person_id_unique IF NOT EXISTS FOR (p:Person) REQUIRE p.id IS UNIQUE")
            session.run("CREATE CONSTRAINT message_id_unique IF NOT EXISTS FOR (m:Message) REQUIRE m.id IS UNIQUE")
            session.run("CREATE INDEX message_content_fulltext IF NOT EXISTS FOR (m:Message) ON (m.content)")
            
            # Test APOC schema introspection
            schema_result = session.run("CALL apoc.schema.assert({}, {})")
            constraints_result = session.run("CALL db.constraints()")
            indexes_result = session.run("CALL db.indexes()")
            
        # Assert
        constraints = list(constraints_result)
        indexes = list(indexes_result)
        
        assert len(constraints) >= 2  # At least our two constraints
        assert len(indexes) >= 3  # At least our index plus constraint-backed indexes
        
        # Verify specific constraints exist
        constraint_names = [c["name"] for c in constraints]
        assert any("person_id_unique" in name for name in constraint_names)
        assert any("message_id_unique" in name for name in constraint_names)
        
    def test_real_node_crud_operations(self, container_manager: ContainerManager):
        """Test real CRUD operations on nodes with performance tracking."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        test_persons = [
            {"id": f"person_{i}", "name": f"Test Person {i}", "username": f"user{i}"}
            for i in range(10)
        ]
        
        start_time = time.time()
        
        with driver.session() as session:
            # Act - Create nodes
            for person in test_persons:
                session.run(
                    "CREATE (p:Person $props)",
                    props=person
                )
            
            create_time = time.time() - start_time
            
            # Read nodes back
            read_start = time.time()
            result = session.run("MATCH (p:Person) WHERE p.id STARTS WITH 'person_' RETURN p ORDER BY p.name")
            retrieved_persons = [record["p"] for record in result]
            read_time = time.time() - read_start
            
            # Update nodes
            update_start = time.time()
            session.run(
                "MATCH (p:Person) WHERE p.id STARTS WITH 'person_' SET p.updated = timestamp()"
            )
            update_time = time.time() - update_start
            
            # Verify updates
            updated_result = session.run("MATCH (p:Person) WHERE p.updated IS NOT NULL RETURN count(p) as updated_count")
            updated_count = updated_result.single()["updated_count"]
            
        # Assert
        assert len(retrieved_persons) == 10
        assert updated_count == 10
        
        # Performance assertions (reasonable times for 10 nodes)
        assert create_time < 1.0  # Should create 10 nodes in under 1 second
        assert read_time < 0.5   # Should read 10 nodes in under 0.5 seconds
        assert update_time < 0.5  # Should update 10 nodes in under 0.5 seconds
        
        # Verify data integrity
        names = [p["name"] for p in retrieved_persons]
        expected_names = [f"Test Person {i}" for i in range(10)]
        assert sorted(names) == sorted(expected_names)
        
    def test_real_relationship_operations(self, container_manager: ContainerManager):
        """Test real relationship creation and querying."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        
        with driver.session() as session:
            # Create test data: Person nodes with SENT relationships to Message nodes
            session.run("""
                CREATE (p1:Person {id: 'person_1', name: 'Alice'})
                CREATE (p2:Person {id: 'person_2', name: 'Bob'})
                CREATE (m1:Message {id: 'msg_1', content: 'Hello world'})
                CREATE (m2:Message {id: 'msg_2', content: 'How are you?'})
                CREATE (m3:Message {id: 'msg_3', content: 'Goodbye'})
            """)
            
            # Act - Create relationships
            session.run("""
                MATCH (p1:Person {id: 'person_1'}), (m1:Message {id: 'msg_1'})
                CREATE (p1)-[:SENT {timestamp: timestamp()}]->(m1)
            """)
            
            session.run("""
                MATCH (p1:Person {id: 'person_1'}), (m2:Message {id: 'msg_2'})
                CREATE (p1)-[:SENT {timestamp: timestamp()}]->(m2)
            """)
            
            session.run("""
                MATCH (p2:Person {id: 'person_2'}), (m3:Message {id: 'msg_3'})
                CREATE (p2)-[:SENT {timestamp: timestamp()}]->(m3)
            """)
            
            # Query relationships
            result = session.run("""
                MATCH (p:Person)-[r:SENT]->(m:Message)
                RETURN p.name as sender, m.content as message, r.timestamp as sent_at
                ORDER BY p.name, m.content
            """)
            relationships = list(result)
            
        # Assert
        assert len(relationships) == 3
        
        alice_messages = [r for r in relationships if r["sender"] == "Alice"]
        bob_messages = [r for r in relationships if r["sender"] == "Bob"]
        
        assert len(alice_messages) == 2
        assert len(bob_messages) == 1
        
        alice_contents = [r["message"] for r in alice_messages]
        assert "Hello world" in alice_contents
        assert "How are you?" in alice_contents
        
        assert bob_messages[0]["message"] == "Goodbye"
        
    def test_real_complex_graph_patterns(self, container_manager: ContainerManager):
        """Test complex graph pattern matching with real data."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        
        with driver.session() as session:
            # Create a more complex graph structure
            session.run("""
                // Create persons
                CREATE (alice:Person {id: 'alice', name: 'Alice', expertise: ['Python', 'ML']})
                CREATE (bob:Person {id: 'bob', name: 'Bob', expertise: ['Java', 'Web']})
                CREATE (charlie:Person {id: 'charlie', name: 'Charlie', expertise: ['Python', 'Data Science']})
                
                // Create messages in a thread
                CREATE (msg1:Message {id: 'msg1', content: 'Need help with Python ML', thread_id: 'thread1'})
                CREATE (msg2:Message {id: 'msg2', content: 'I can help with scikit-learn', thread_id: 'thread1'})
                CREATE (msg3:Message {id: 'msg3', content: 'Thanks! What about neural networks?', thread_id: 'thread1'})
                
                // Create thread
                CREATE (thread:Thread {id: 'thread1', title: 'Python ML Discussion'})
                
                // Relationships
                CREATE (alice)-[:SENT]->(msg1)
                CREATE (bob)-[:SENT]->(msg2)
                CREATE (alice)-[:SENT]->(msg3)
                CREATE (msg1)-[:IN_THREAD]->(thread)
                CREATE (msg2)-[:IN_THREAD]->(thread)
                CREATE (msg3)-[:IN_THREAD]->(thread)
                CREATE (bob)-[:REPLIED_TO]->(msg1)
                CREATE (alice)-[:REPLIED_TO]->(msg2)
            """)
            
            # Act - Complex pattern: Find experts who helped in threads
            expert_query = """
                MATCH (helper:Person)-[:SENT]->(response:Message)-[:REPLIED_TO]->(question:Message)<-[:SENT]-(asker:Person)
                MATCH (response)-[:IN_THREAD]->(thread:Thread)
                WHERE ANY(skill IN helper.expertise WHERE ANY(topic IN ['Python', 'ML', 'Data Science'] WHERE skill CONTAINS topic))
                RETURN 
                    helper.name as expert_name,
                    helper.expertise as expertise,
                    response.content as help_message,
                    question.content as original_question,
                    thread.title as thread_title
                ORDER BY expert_name
            """
            
            expert_results = list(session.run(expert_query))
            
            # Act - Find conversation patterns
            conversation_query = """
                MATCH path = (p1:Person)-[:SENT]->(m1:Message)-[:REPLIED_TO]->(m2:Message)<-[:SENT]-(p2:Person)
                MATCH (m1)-[:IN_THREAD]->(thread:Thread)
                RETURN 
                    p1.name as responder,
                    p2.name as original_author,
                    m1.content as response,
                    m2.content as original,
                    length(path) as path_length
                ORDER BY responder
            """
            
            conversation_results = list(session.run(conversation_query))
            
        # Assert complex query results
        assert len(expert_results) >= 1
        expert_names = [r["expert_name"] for r in expert_results]
        assert "Bob" in expert_names  # Bob helped with ML question
        
        # Verify conversation patterns
        assert len(conversation_results) >= 1
        conversations = {(r["responder"], r["original_author"]) for r in conversation_results}
        assert ("Bob", "Alice") in conversations  # Bob replied to Alice
        assert ("Alice", "Bob") in conversations   # Alice replied to Bob
        
    def test_real_transaction_handling(self, container_manager: ContainerManager):
        """Test real transaction behavior and rollback scenarios."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        
        # Test successful transaction
        with driver.session() as session:
            tx = session.begin_transaction()
            try:
                # Act - Multiple operations in transaction
                tx.run("CREATE (p:Person {id: 'tx_person_1', name: 'Transaction Person 1'})")
                tx.run("CREATE (p:Person {id: 'tx_person_2', name: 'Transaction Person 2'})")
                tx.run("""
                    MATCH (p1:Person {id: 'tx_person_1'}), (p2:Person {id: 'tx_person_2'})
                    CREATE (p1)-[:KNOWS]->(p2)
                """)
                
                tx.commit()
                committed = True
            except Exception:
                tx.rollback()
                committed = False
                
        # Verify transaction succeeded
        with driver.session() as session:
            result = session.run("MATCH (p:Person) WHERE p.id STARTS WITH 'tx_person_' RETURN count(p) as count")
            person_count = result.single()["count"]
            
            result = session.run("MATCH ()-[r:KNOWS]->() WHERE r IS NOT NULL RETURN count(r) as count")
            relationship_count = result.single()["count"]
            
        assert committed is True
        assert person_count == 2
        assert relationship_count >= 1
        
        # Test transaction rollback
        with driver.session() as session:
            tx = session.begin_transaction()
            try:
                # Create some data
                tx.run("CREATE (p:Person {id: 'rollback_person', name: 'Should Not Exist'})")
                
                # Intentionally cause an error (constraint violation)
                tx.run("CREATE (p:Person {id: 'tx_person_1', name: 'Duplicate ID'})")  # Should fail
                
                tx.commit()
                rolled_back = False
            except Exception:
                tx.rollback()
                rolled_back = True
                
        # Verify rollback worked
        with driver.session() as session:
            result = session.run("MATCH (p:Person {id: 'rollback_person'}) RETURN count(p) as count")
            rollback_count = result.single()["count"]
            
        assert rolled_back is True
        assert rollback_count == 0  # Should not exist due to rollback
        
    def test_real_concurrent_access_patterns(self, container_manager: ContainerManager):
        """Test concurrent access to real Neo4j database."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        
        async def concurrent_writer(writer_id: int, write_count: int):
            """Concurrent writer that creates nodes."""
            results = []
            
            for i in range(write_count):
                with driver.session() as session:
                    session.run(
                        "CREATE (p:ConcurrentPerson {id: $id, writer: $writer, sequence: $seq})",
                        id=f"concurrent_{writer_id}_{i}",
                        writer=writer_id,
                        sequence=i
                    )
                    results.append(f"concurrent_{writer_id}_{i}")
                    
            return results
        
        async def concurrent_reader():
            """Concurrent reader that counts nodes."""
            counts = []
            
            for _ in range(5):  # Read 5 times during writes
                with driver.session() as session:
                    result = session.run("MATCH (p:ConcurrentPerson) RETURN count(p) as count")
                    count = result.single()["count"]
                    counts.append(count)
                    
                await asyncio.sleep(0.1)  # Small delay between reads
                
            return counts
        
        # Act - Run concurrent operations
        async def run_concurrent_test():
            tasks = []
            
            # Start concurrent writers
            for writer_id in range(3):
                tasks.append(asyncio.create_task(concurrent_writer(writer_id, 5)))
                
            # Start concurrent reader
            tasks.append(asyncio.create_task(concurrent_reader()))
            
            results = await asyncio.gather(*tasks)
            return results
        
        # Execute concurrent test
        concurrent_results = asyncio.run(run_concurrent_test())
        
        # Final verification
        with driver.session() as session:
            result = session.run("MATCH (p:ConcurrentPerson) RETURN count(p) as final_count")
            final_count = result.single()["final_count"]
            
            # Check data integrity
            result = session.run("""
                MATCH (p:ConcurrentPerson) 
                RETURN p.writer as writer, count(p) as count 
                ORDER BY writer
            """)
            writer_counts = list(result)
            
        # Assert
        assert final_count == 15  # 3 writers * 5 nodes each
        
        # Verify each writer created exactly 5 nodes
        assert len(writer_counts) == 3
        for writer_data in writer_counts:
            assert writer_data["count"] == 5
            
        # Verify reader observed increasing counts (eventually consistent)
        reader_counts = concurrent_results[-1]  # Last task was reader
        assert len(reader_counts) > 0
        assert max(reader_counts) <= 15  # Should not exceed final count
        
    def test_real_performance_characteristics(self, container_manager: ContainerManager):
        """Test real performance characteristics and benchmark operations."""
        # Arrange
        driver = container_manager.get_neo4j_client()
        batch_sizes = [10, 50, 100]
        performance_data = {}
        
        for batch_size in batch_sizes:
            # Prepare batch data
            nodes = [
                {"id": f"perf_person_{i}", "name": f"Performance Person {i}", "score": i * 10}
                for i in range(batch_size)
            ]
            
            # Measure batch insert performance
            start_time = time.time()
            
            with driver.session() as session:
                # Single transaction for batch
                tx = session.begin_transaction()
                
                for node in nodes:
                    tx.run("CREATE (p:PerformancePerson $props)", props=node)
                    
                tx.commit()
                
            insert_time = time.time() - start_time
            
            # Measure query performance
            query_start = time.time()
            
            with driver.session() as session:
                # Complex query with filtering and aggregation
                result = session.run("""
                    MATCH (p:PerformancePerson) 
                    WHERE p.score > $min_score
                    RETURN avg(p.score) as avg_score, count(p) as total_count, max(p.score) as max_score
                """, min_score=batch_size * 5)  # Filter for upper half
                
                query_result = result.single()
                
            query_time = time.time() - query_start
            
            # Store performance data
            performance_data[batch_size] = {
                "insert_time": insert_time,
                "query_time": query_time,
                "nodes_per_second": batch_size / insert_time,
                "avg_score": query_result["avg_score"],
                "total_count": query_result["total_count"]
            }
            
            # Clean up for next batch
            with driver.session() as session:
                session.run("MATCH (p:PerformancePerson) DELETE p")
        
        # Assert performance expectations
        for batch_size, metrics in performance_data.items():
            # Should handle at least 50 nodes per second
            assert metrics["nodes_per_second"] >= 50
            
            # Query time should be reasonable (under 100ms)
            assert metrics["query_time"] < 0.1
            
            # Verify correctness of aggregation
            expected_count = batch_size // 2  # Upper half based on filter
            assert abs(metrics["total_count"] - expected_count) <= 1  # Allow for rounding
            
        # Performance should not degrade linearly (caching effects)
        small_batch_rate = performance_data[10]["nodes_per_second"]
        large_batch_rate = performance_data[100]["nodes_per_second"]
        
        # Large batches should be at least 50% as efficient as small ones
        assert large_batch_rate >= (small_batch_rate * 0.5)


@pytest.mark.integration
class TestRealNeo4jClientIntegration:
    """Test Neo4jClient wrapper with real database operations."""
    
    def test_real_neo4j_client_operations(self, container_manager: ContainerManager):
        """Test Neo4jClient wrapper with real Neo4j backend."""
        # Arrange - Get container connection details
        driver = container_manager.get_neo4j_client()
        
        # Mock MCP tools to use real container
        def mock_read_neo4j_cypher(query: str, params: Dict[str, Any] = None):
            with driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
                
        def mock_write_neo4j_cypher(query: str, params: Dict[str, Any] = None):
            with driver.session() as session:
                result = session.run(query, params or {})
                return [dict(record) for record in result]
                
        def mock_get_neo4j_schema():
            with driver.session() as session:
                # Get actual schema information
                constraints = list(session.run("CALL db.constraints()"))
                indexes = list(session.run("CALL db.indexes()"))
                
                return {
                    "constraints": [dict(c) for c in constraints],
                    "indexes": [dict(i) for i in indexes]
                }
        
        # Act - Test Neo4jClient with real backend
        with patch('mcp__neo4j_database.read_neo4j_cypher', side_effect=mock_read_neo4j_cypher), \
             patch('mcp__neo4j_database.write_neo4j_cypher', side_effect=mock_write_neo4j_cypher), \
             patch('mcp__neo4j_database.get_neo4j_schema', side_effect=mock_get_neo4j_schema):
            
            # Initialize client
            client = Neo4jClient("bolt://localhost:7687", "neo4j", "password")
            
            # Test schema retrieval
            schema = client.get_schema()
            
            # Test write operations
            write_result = client.write_query(
                "CREATE (p:RealTestPerson {id: $id, name: $name}) RETURN p",
                {"id": "real_test_1", "name": "Real Test Person"}
            )
            
            # Test read operations
            read_result = client.read_query(
                "MATCH (p:RealTestPerson {id: $id}) RETURN p.name as name",
                {"id": "real_test_1"}
            )
            
            # Test health check
            is_healthy = client.health_check()
            
        # Assert
        assert isinstance(schema, dict)
        assert "constraints" in schema or "indexes" in schema
        
        assert len(write_result) == 1
        assert "p" in write_result[0]
        
        assert len(read_result) == 1
        assert read_result[0]["name"] == "Real Test Person"
        
        assert is_healthy is True