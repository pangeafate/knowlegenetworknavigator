"""
Quick test script to verify direct Neo4j integration works.
This tests the full stack without MCP dependencies.
"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

# Test the direct Neo4j connection
try:
    from src.infrastructure.databases.neo4j import direct_neo4j_data_access as data_access
    
    # Initialize Neo4j client
    print("Initializing Neo4j client...")
    data_access.initialize_neo4j_client(
        uri="bolt://localhost:7687",
        username="neo4j",
        password="password"
    )
    print("✅ Neo4j client initialized successfully")
    
    # Test database statistics
    print("\nTesting database statistics...")
    stats = data_access.get_database_statistics()
    print(f"✅ Database statistics: {stats}")
    
    # Test person data access
    print("\nTesting person data access...")
    persons = data_access.get_persons_paginated(page=1, limit=3)
    print(f"✅ Retrieved {len(persons.get('records', []))} person records")
    
    # Check for real names (not mock data)
    person_names = [p['name'] for p in persons.get('records', [])]
    print(f"Person names found: {person_names}")
    
    # Test if we have real names instead of mock patterns
    has_real_names = any(
        not name.startswith("Person ") and name != "Unknown" 
        for name in person_names
    )
    
    if has_real_names:
        print("✅ Found real person names (not mock data)")
        
        # Look for specific expected names
        if any("Ilyas" in name or "Sergey" in name for name in person_names):
            print("✅ Found expected person names (Ilyas or Sergey)")
        else:
            print("⚠️  Didn't find expected names (Ilyas/Sergey) but found real data")
    else:
        print("❌ Only found mock-pattern names or 'Unknown'")
    
    # Test message data access
    print("\nTesting message data access...")
    messages = data_access.get_messages_paginated(page=1, limit=3)
    print(f"✅ Retrieved {len(messages.get('records', []))} message records")
    
    # Check for real message content
    message_contents = [m['content'] for m in messages.get('records', []) if m['content']]
    has_real_messages = any(
        not content.startswith("Mock message content") and content != "No content"
        for content in message_contents
    )
    
    if has_real_messages:
        print("✅ Found real message content (not mock data)")
    else:
        print("❌ Only found mock message patterns or 'No content'")
    
    # Clean up
    data_access.close_neo4j_client()
    print("\n✅ Neo4j client closed successfully")
    
    print("\n🎉 Direct Neo4j integration test completed successfully!")
    
except Exception as e:
    print(f"❌ Integration test failed: {e}")
    import traceback
    traceback.print_exc()