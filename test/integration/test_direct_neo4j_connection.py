"""
Integration tests for direct Neo4j connection without MCP.
These tests expect real data to be present in Neo4j and should FAIL initially.

TDD Phase: RED - These tests will fail until we implement direct Neo4j connection.
"""
import pytest
from typing import List, Dict, Any


class TestDirectNeo4jConnection:
    """Test direct Neo4j connection functionality without MCP dependency"""
    
    def test_direct_neo4j_connection_established(self):
        """Test that we can establish a direct connection to Neo4j database"""
        # This test will FAIL initially - we need to implement DirectNeo4jClient
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient(
            uri="bolt://localhost:7687",
            username="neo4j", 
            password="password"
        )
        
        # Basic connection health check
        result = client.health_check()
        assert result is True, "Direct Neo4j connection should be healthy"
    
    def test_direct_query_execution_without_mcp(self):
        """Test that we can execute Cypher queries directly without MCP tools"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        # Simple test query
        result = client.read_query("RETURN 1 as test_value")
        
        assert len(result) == 1
        assert result[0]['test_value'] == 1
    
    def test_real_person_data_access(self):
        """Test that we can access real person data from Neo4j"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        # Query for actual person data - this should return real names
        result = client.read_query("""
            MATCH (p:Person)
            RETURN p.name as name, p.id as id, p.first_seen as first_seen
            ORDER BY p.name
            LIMIT 10
        """)
        
        # Expect real data to be present
        assert len(result) > 0, "Should have person data in Neo4j"
        
        # Check for specific real names that should exist in the database
        person_names = [person['name'] for person in result]
        
        # Check that we have realistic names (not mock patterns like "Person 1")
        # Real names should contain letters and potentially spaces/special characters
        real_names_found = any(
            len(name) > 3 and not name.startswith("Person ") and name != "Unknown" 
            for name in person_names
        )
        assert real_names_found, f"Expected real person names, got: {person_names}"
        
        # Optionally check for specific names if they exist in the database
        has_expected_names = any("Ilyas" in name or "Sergey" in name for name in person_names)
        if has_expected_names:
            print(f"✅ Found expected names in: {person_names}")
        else:
            print(f"ℹ️  Current database has other real names: {person_names[:5]}")  # Show first 5
        
        # Should NOT contain mock data patterns
        assert "Person 1" not in person_names, "Should not contain mock data"
        assert "Person 2" not in person_names, "Should not contain mock data"
    
    def test_real_message_data_access(self):
        """Test that we can access real message data from Neo4j"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        # Query for actual message data
        result = client.read_query("""
            MATCH (m:Message)
            OPTIONAL MATCH (p:Person)-[:SENT]->(m)
            RETURN m.id as id, m.content as content, p.name as author, m.timestamp as timestamp
            ORDER BY m.timestamp DESC
            LIMIT 5
        """)
        
        assert len(result) > 0, "Should have message data in Neo4j"
        
        # Check for real message content (not mock data)
        for message in result:
            content = message.get('content', '')
            
            # Should have real message content, not mock patterns
            assert not content.startswith("Mock message content"), \
                f"Should not contain mock content: {content}"
            
            # Should have real author names
            author = message.get('author')
            if author:
                assert not author.startswith("Author "), \
                    f"Should not contain mock author pattern: {author}"
    
    def test_database_statistics_real_counts(self):
        """Test that database statistics reflect real imported data counts"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        # Get actual counts from database
        person_result = client.read_query("MATCH (p:Person) RETURN count(p) as count")
        message_result = client.read_query("MATCH (m:Message) RETURN count(m) as count")
        relationship_result = client.read_query("MATCH ()-[r]->() RETURN count(r) as count")
        
        person_count = person_result[0]['count']
        message_count = message_result[0]['count'] 
        relationship_count = relationship_result[0]['count']
        
        # These should reflect real imported data, not mock values
        # The exact counts will depend on what data has been imported
        assert person_count > 0, "Should have real person data"
        assert message_count > 0, "Should have real message data"
        assert relationship_count > 0, "Should have real relationships"
        
        # Should NOT be the mock values from the current implementation
        assert person_count != 115, "Should not be mock person count of 115"
        assert message_count != 10, "Should not be mock message count of 10"
    
    def test_relationship_traversal_real_data(self):
        """Test that we can traverse relationships in real data"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        # Find actual person-message relationships
        result = client.read_query("""
            MATCH (p:Person)-[r:SENT]->(m:Message)
            RETURN p.name as person_name, type(r) as relationship_type, 
                   m.content as message_content
            LIMIT 5
        """)
        
        assert len(result) > 0, "Should have person-message relationships"
        
        for record in result:
            person_name = record['person_name']
            message_content = record['message_content']
            
            # Should have real names, not mock patterns
            assert not person_name.startswith("Person "), \
                f"Should not have mock person name: {person_name}"
            
            # Should have real message content
            assert message_content and len(message_content.strip()) > 0, \
                "Should have real message content"


class TestDirectNeo4jClientInterface:
    """Test the interface of DirectNeo4jClient class"""
    
    def test_client_initialization(self):
        """Test that DirectNeo4jClient can be instantiated with connection parameters"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        # This will FAIL initially until we create the DirectNeo4jClient class
        client = DirectNeo4jClient(
            uri="bolt://localhost:7687",
            username="neo4j",
            password="password"
        )
        
        assert client.connection_uri == "bolt://localhost:7687"
        assert client.username == "neo4j"
        assert client.password == "password"
    
    def test_client_required_methods_exist(self):
        """Test that DirectNeo4jClient has all required methods"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        # Should have these methods for compatibility with existing code
        assert hasattr(client, 'read_query'), "Should have read_query method"
        assert hasattr(client, 'write_query'), "Should have write_query method"
        assert hasattr(client, 'health_check'), "Should have health_check method"
        assert hasattr(client, 'close'), "Should have close method"
        assert hasattr(client, 'get_schema'), "Should have get_schema method"
    
    def test_no_mcp_dependencies(self):
        """Test that DirectNeo4jClient does not depend on MCP functions"""
        from src.infrastructure.databases.neo4j.direct_neo4j_client import DirectNeo4jClient
        
        client = DirectNeo4jClient("bolt://localhost:7687", "neo4j", "password")
        
        # Should be able to execute queries without any MCP imports
        # This tests that we don't have hidden MCP dependencies
        result = client.read_query("RETURN 1 as test")
        assert result[0]['test'] == 1


class TestDatabaseExplorerServiceWithDirectConnection:
    """Test database explorer service using direct connection instead of MCP"""
    
    def test_database_explorer_no_mcp_imports(self):
        """Test that database explorer service doesn't import MCP modules"""
        from src.application.services.database_explorer_service import DatabaseExplorerService
        
        service = DatabaseExplorerService()
        
        # Should be able to get statistics without ImportError
        stats = service.get_database_statistics()
        
        # Should have real data, not mock fallback data
        assert stats['person_count'] != 115, "Should not fall back to mock data"
        assert stats['message_count'] != 10, "Should not fall back to mock data"
    
    def test_persons_paginated_returns_real_names(self):
        """Test that paginated persons query returns real names, not mock data"""
        from src.application.services.database_explorer_service import DatabaseExplorerService
        
        service = DatabaseExplorerService()
        result = service.get_persons_paginated(page=1, limit=5)
        
        records = result.get('records', [])
        assert len(records) > 0, "Should return person records"
        
        person_names = [person['name'] for person in records]
        
        # Should contain real names
        real_names_found = any(
            "Ilyas" in name or "Sergey" in name or "Taytsenov" in name or "Podolskiy" in name 
            for name in person_names
        )
        assert real_names_found, f"Should contain real person names, got: {person_names}"
        
        # Should NOT contain mock patterns
        mock_patterns = [name for name in person_names if name.startswith("Person ")]
        assert len(mock_patterns) == 0, f"Should not contain mock names: {mock_patterns}"
    
    def test_search_returns_real_results(self):
        """Test that database search returns real results, not mock data"""
        from src.application.services.database_explorer_service import DatabaseExplorerService
        
        service = DatabaseExplorerService()
        
        # Search for a term that should exist in real data
        result = service.search_database_content("message", search_type="all")
        
        results = result.get('results', [])
        
        # Should have real search results
        if len(results) > 0:
            for item in results:
                title = item.get('title', '')
                content = item.get('content', '')
                
                # Should not contain mock patterns
                assert not title.startswith("Message from Unknown"), \
                    f"Should not contain mock title: {title}"
                assert not content.startswith("This message contains:"), \
                    f"Should not contain mock content: {content}"


# These tests will initially FAIL because:
# 1. DirectNeo4jClient doesn't exist yet
# 2. Current services use MCP with ImportError fallbacks
# 3. All data currently shows as mock data ("Person 1", "Person 2", etc.)
#
# After implementation, these tests should PASS and show:
# 1. Real person names like "Ilyas Taytsenov", "Sergey Podolskiy"
# 2. Real message content from the imported Telegram data
# 3. Accurate database counts and relationships