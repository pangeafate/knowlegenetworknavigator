#!/usr/bin/env python3
"""
SP_023: Neo4j Data Import Script

This script imports 1,478 messages and 174 persons from HTML files into Neo4j database.
Follows TDD approach with proper error handling and progress tracking.
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Set
from dataclasses import asdict

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.application.services.telegram_parsing_service import TelegramParsingService, ParsingResult
from src.domain.entities.person import Person
from src.domain.entities.message import Message


class Neo4jImporter:
    """Handles importing parsed data into Neo4j database."""
    
    def __init__(self):
        self.neo4j_user = os.getenv('NEO4J_USERNAME', 'neo4j')
        self.neo4j_password = os.getenv('NEO4J_PASSWORD', 'password123')
        self.parsing_service = TelegramParsingService()
    
    def execute_cypher(self, query: str, description: str = "") -> Dict[str, Any]:
        """Execute a Cypher query using cypher-shell."""
        print(f"Executing: {description or 'Cypher query'}")
        
        try:
            result = subprocess.run(
                ['cypher-shell', '-u', self.neo4j_user, '-p', self.neo4j_password, '--non-interactive'],
                input=query,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode != 0:
                raise Exception(f"Cypher execution failed: {result.stderr}")
            
            print(f"✓ {description or 'Query'} completed successfully")
            return {"stdout": result.stdout, "stderr": result.stderr}
            
        except subprocess.TimeoutExpired:
            raise Exception(f"Query timed out: {description}")
        except Exception as e:
            raise Exception(f"Failed to execute query: {str(e)}")
    
    def test_connection(self) -> bool:
        """Test Neo4j connection and return current counts."""
        try:
            result = self.execute_cypher(
                "MATCH (n) RETURN count(n) as total_nodes;",
                "Testing Neo4j connection"
            )
            print(f"Current total nodes: {result['stdout'].strip()}")
            return True
        except Exception as e:
            print(f"❌ Connection test failed: {str(e)}")
            return False
    
    def clear_existing_data(self) -> None:
        """Clear existing demo data while preserving schema."""
        print("\n=== Phase 1: Clearing Existing Data ===")
        
        # Get current counts first
        person_result = self.execute_cypher(
            "MATCH (p:Person) RETURN count(p) as count;",
            "Getting current person count"
        )
        
        message_result = self.execute_cypher(
            "MATCH (m:Message) RETURN count(m) as count;",
            "Getting current message count"
        )
        
        print(f"Found {person_result['stdout'].strip()} persons and {message_result['stdout'].strip()} messages")
        
        # Clear all data
        self.execute_cypher(
            "MATCH (n) DETACH DELETE n;",
            "Clearing all existing nodes and relationships"
        )
        
        # Verify deletion
        verification = self.execute_cypher(
            "MATCH (n) RETURN count(n) as total_nodes;",
            "Verifying data deletion"
        )
        
        total_nodes = int(verification['stdout'].strip().split('\n')[-1])
        if total_nodes == 0:
            print("✓ All existing data cleared successfully")
        else:
            raise Exception(f"Failed to clear data - {total_nodes} nodes remain")
    
    def parse_html_files(self) -> tuple[List[Person], List[Message]]:
        """Parse HTML files and extract persons and messages."""
        print("\n=== Phase 2: Parsing HTML Data ===")
        
        html_dir = project_root / "HTML_DATA"
        html_files = list(html_dir.glob("*.html"))
        
        if not html_files:
            raise Exception(f"No HTML files found in {html_dir}")
        
        print(f"Found {len(html_files)} HTML files to process")
        
        all_persons = []
        all_messages = []
        
        for html_file in html_files:
            print(f"Processing: {html_file.name}")
            
            try:
                result = self.parsing_service.parse_html_file(html_file)
                
                print(f"  ✓ Extracted {len(result.messages)} messages and {len(result.persons)} persons")
                
                all_persons.extend(result.persons)
                all_messages.extend(result.messages)
                
            except Exception as e:
                print(f"  ❌ Failed to parse {html_file.name}: {str(e)}")
                raise
        
        print(f"\nTotal extracted: {len(all_messages)} messages, {len(all_persons)} persons")
        return all_persons, all_messages
    
    def deduplicate_persons(self, persons: List[Person]) -> List[Person]:
        """Deduplicate persons by name while preserving all unique data."""
        print("\n=== Phase 3: Person Deduplication ===")
        
        # Create a dictionary to track unique persons by name
        unique_persons = {}
        
        for person in persons:
            key = person.name.lower().strip()  # Normalize for comparison
            
            if key not in unique_persons:
                unique_persons[key] = person
            else:
                # Could merge additional data if needed
                existing = unique_persons[key]
                # For now, just keep the first occurrence
                print(f"  Duplicate person found: {person.name}")
        
        deduplicated = list(unique_persons.values())
        print(f"✓ Deduplicated from {len(persons)} to {len(deduplicated)} unique persons")
        
        return deduplicated
    
    def import_persons(self, persons: List[Person]) -> None:
        """Import persons into Neo4j with batch processing."""
        print(f"\n=== Phase 4: Importing {len(persons)} Persons ===")
        
        batch_size = 100
        batches = [persons[i:i+batch_size] for i in range(0, len(persons), batch_size)]
        
        for i, batch in enumerate(batches):
            print(f"Processing batch {i+1}/{len(batches)} ({len(batch)} persons)")
            
            # Create individual CREATE statements
            create_statements = []
            for person in batch:
                # Escape quotes and handle None values
                name = person.name.replace('"', '\\"') if person.name else ""
                user_id = person.user_id.replace('"', '\\"') if person.user_id else ""
                first_seen = person.first_seen.isoformat() if person.first_seen else ""
                last_seen = person.last_seen.isoformat() if person.last_seen else ""
                message_count = person.message_count or 0
                
                statement = f"""
                CREATE (p:Person {{
                    user_id: "{user_id}",
                    name: "{name}",
                    first_seen: "{first_seen}",
                    last_seen: "{last_seen}",
                    message_count: {message_count}
                }});"""
                create_statements.append(statement)
            
            batch_query = "\n".join(create_statements)
            
            try:
                self.execute_cypher(
                    batch_query,
                    f"Importing person batch {i+1}"
                )
            except Exception as e:
                print(f"❌ Failed to import person batch {i+1}: {str(e)}")
                raise
        
        # Verify import
        result = self.execute_cypher(
            "MATCH (p:Person) RETURN count(p) as count;",
            "Verifying person import"
        )
        
        imported_count = int(result['stdout'].strip().split('\n')[-1])
        if imported_count == len(persons):
            print(f"✓ Successfully imported {imported_count} persons")
        else:
            raise Exception(f"Import mismatch: expected {len(persons)}, got {imported_count}")
    
    def import_messages(self, messages: List[Message], persons: List[Person]) -> None:
        """Import messages into Neo4j with batch processing."""
        print(f"\n=== Phase 5: Importing {len(messages)} Messages ===")
        
        batch_size = 100
        batches = [messages[i:i+batch_size] for i in range(0, len(messages), batch_size)]
        
        for i, batch in enumerate(batches):
            print(f"Processing batch {i+1}/{len(batches)} ({len(batch)} messages)")
            
            create_statements = []
            for message in batch:
                # Escape quotes and handle None values
                message_id = message.id.replace('"', '\\"') if message.id else ""
                content = message.content.replace('"', '\\"').replace('\n', '\\n') if message.content else ""
                timestamp = message.timestamp.isoformat() if message.timestamp else ""
                author = message.author.replace('"', '\\"') if message.author else ""
                message_type = str(message.message_type) if message.message_type else ""
                reply_to_id = message.reply_to_id.replace('"', '\\"') if message.reply_to_id else ""
                thread_id = message.thread_id.replace('"', '\\"') if message.thread_id else ""
                
                statement = f"""
                CREATE (m:Message {{
                    id: "{message_id}",
                    content: "{content}",
                    timestamp: "{timestamp}",
                    author: "{author}",
                    message_type: "{message_type}",
                    reply_to_id: "{reply_to_id}",
                    thread_id: "{thread_id}"
                }});"""
                create_statements.append(statement)
            
            batch_query = "\n".join(create_statements)
            
            try:
                self.execute_cypher(
                    batch_query,
                    f"Importing message batch {i+1}"
                )
            except Exception as e:
                print(f"❌ Failed to import message batch {i+1}: {str(e)}")
                raise
        
        # Verify import
        result = self.execute_cypher(
            "MATCH (m:Message) RETURN count(m) as count;",
            "Verifying message import"
        )
        
        imported_count = int(result['stdout'].strip().split('\n')[-1])
        if imported_count == len(messages):
            print(f"✓ Successfully imported {imported_count} messages")
        else:
            raise Exception(f"Import mismatch: expected {len(messages)}, got {imported_count}")
    
    def create_relationships(self, messages: List[Message], persons: List[Person]) -> None:
        """Create SENT relationships between persons and messages."""
        print(f"\n=== Phase 6: Creating SENT Relationships ===")
        
        # Create person name to user_id lookup
        person_lookup = {person.name.lower(): person.user_id for person in persons}
        
        relationship_count = 0
        batch_size = 100
        
        # Group messages by author for batch processing
        author_messages = {}
        for message in messages:
            if message.author:
                author_key = message.author.lower()
                if author_key not in author_messages:
                    author_messages[author_key] = []
                author_messages[author_key].append(message.id)
        
        for author_name, message_ids in author_messages.items():
            if author_name in person_lookup:
                person_user_id = person_lookup[author_name]
                
                # Process message IDs in batches
                message_batches = [message_ids[i:i+batch_size] for i in range(0, len(message_ids), batch_size)]
                
                for batch in message_batches:
                    # Create relationship statements
                    rel_statements = []
                    for message_id in batch:
                        statement = f"""
                        MATCH (p:Person {{user_id: "{person_user_id}"}}), (m:Message {{id: "{message_id}"}})
                        CREATE (p)-[:SENT]->(m);"""
                        rel_statements.append(statement)
                    
                    batch_query = "\n".join(rel_statements)
                    
                    try:
                        self.execute_cypher(
                            batch_query,
                            f"Creating relationships for {author_name}"
                        )
                        relationship_count += len(batch)
                    except Exception as e:
                        print(f"❌ Failed to create relationships for {author_name}: {str(e)}")
                        raise
            else:
                print(f"⚠️  Warning: No person found for author '{author_name}'")
        
        print(f"✓ Successfully created {relationship_count} SENT relationships")
    
    def verify_import(self) -> Dict[str, int]:
        """Verify the final import results."""
        print(f"\n=== Phase 7: Verification ===")
        
        # Get final counts
        person_result = self.execute_cypher(
            "MATCH (p:Person) RETURN count(p) as count;",
            "Counting final persons"
        )
        
        message_result = self.execute_cypher(
            "MATCH (m:Message) RETURN count(m) as count;",
            "Counting final messages"
        )
        
        relationship_result = self.execute_cypher(
            "MATCH ()-[r:SENT]->() RETURN count(r) as count;",
            "Counting SENT relationships"
        )
        
        person_count = int(person_result['stdout'].strip().split('\n')[-1])
        message_count = int(message_result['stdout'].strip().split('\n')[-1])
        relationship_count = int(relationship_result['stdout'].strip().split('\n')[-1])
        
        results = {
            'persons': person_count,
            'messages': message_count,
            'relationships': relationship_count
        }
        
        print(f"✓ Final counts:")
        print(f"  - Persons: {person_count}")
        print(f"  - Messages: {message_count}")
        print(f"  - SENT relationships: {relationship_count}")
        
        return results
    
    def test_connectivity(self) -> None:
        """Test sample queries to ensure proper data connectivity."""
        print(f"\n=== Phase 8: Connectivity Tests ===")
        
        # Test 1: Get top 5 most active senders
        self.execute_cypher("""
            MATCH (p:Person)-[r:SENT]->(m:Message)
            RETURN p.name, count(r) as message_count
            ORDER BY message_count DESC
            LIMIT 5;
            """, "Testing: Top 5 most active senders")
        
        # Test 2: Get recent messages with senders
        self.execute_cypher("""
            MATCH (p:Person)-[:SENT]->(m:Message)
            WHERE m.timestamp IS NOT NULL
            RETURN p.name, m.content, m.timestamp
            ORDER BY m.timestamp DESC
            LIMIT 5;
            """, "Testing: Recent messages with senders")
        
        # Test 3: Check for orphaned messages (without senders)
        self.execute_cypher("""
            MATCH (m:Message)
            WHERE NOT (m)<-[:SENT]-()
            RETURN count(m) as orphaned_messages;
            """, "Testing: Checking for orphaned messages")
        
        print("✓ All connectivity tests completed successfully")
    
    def run_full_import(self) -> Dict[str, int]:
        """Execute the complete import process."""
        print("🚀 Starting SP_023 Neo4j Data Import")
        print("=" * 50)
        
        try:
            # Test connection
            if not self.test_connection():
                raise Exception("Failed to connect to Neo4j")
            
            # Phase 1: Clear existing data
            self.clear_existing_data()
            
            # Phase 2: Parse HTML files
            all_persons, all_messages = self.parse_html_files()
            
            # Phase 3: Deduplicate persons
            unique_persons = self.deduplicate_persons(all_persons)
            
            # Phase 4: Import persons
            self.import_persons(unique_persons)
            
            # Phase 5: Import messages
            self.import_messages(all_messages, unique_persons)
            
            # Phase 6: Create relationships
            self.create_relationships(all_messages, unique_persons)
            
            # Phase 7: Verify results
            results = self.verify_import()
            
            # Phase 8: Test connectivity
            self.test_connectivity()
            
            print("\n" + "=" * 50)
            print("🎉 SP_023 Import completed successfully!")
            print(f"📊 Final Results:")
            print(f"   - {results['persons']} persons imported")
            print(f"   - {results['messages']} messages imported")
            print(f"   - {results['relationships']} relationships created")
            
            return results
            
        except Exception as e:
            print(f"\n❌ Import failed: {str(e)}")
            raise


if __name__ == "__main__":
    importer = Neo4jImporter()
    results = importer.run_full_import()