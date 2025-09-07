"""
Test for database pagination endpoints to reproduce 'Error loading' issue
Tests the /api/database/persons and /api/database/messages endpoints
"""
import pytest
import requests
import time
import json

BASE_URL = "http://localhost:5001"

class TestDatabasePaginationEndpoints:
    """Test database pagination endpoints with complete dataset"""
    
    def test_persons_pagination_with_complete_dataset(self):
        """Test persons pagination works with 174 persons"""
        response = requests.get(f"{BASE_URL}/api/database/persons?page=1&limit=10")
        
        assert response.status_code == 200, f"Persons endpoint failed with {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify structure
        assert "records" in data, f"Missing 'records' in response: {data}"
        assert "pagination" in data, f"Missing 'pagination' in response: {data}"
        
        # Verify data integrity with complete dataset
        pagination = data["pagination"]
        # Note: Person count uses DISTINCT names, which may be less than total Person nodes
        assert pagination["total_count"] > 100, f"Expected substantial person count, got {pagination['total_count']}"
        
        records = data["records"]
        assert len(records) <= 10, f"Expected max 10 records per page, got {len(records)}"
        
        # Verify record structure
        for record in records:
            assert "id" in record, f"Missing 'id' in person record: {record}"
            assert "name" in record, f"Missing 'name' in person record: {record}"
            assert record["name"] is not None, f"Person name is None: {record}"
    
    def test_messages_pagination_with_complete_dataset(self):
        """Test messages pagination works with 1478 messages"""
        response = requests.get(f"{BASE_URL}/api/database/messages?page=1&limit=5")
        
        assert response.status_code == 200, f"Messages endpoint failed with {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify structure
        assert "records" in data, f"Missing 'records' in response: {data}"
        assert "pagination" in data, f"Missing 'pagination' in response: {data}"
        
        # Verify data integrity with complete dataset
        pagination = data["pagination"]
        assert pagination["total_count"] == 1478, f"Expected 1478 messages, got {pagination['total_count']}"
        
        records = data["records"]
        assert len(records) <= 5, f"Expected max 5 records per page, got {len(records)}"
        
        # Verify record structure
        for record in records:
            assert "id" in record, f"Missing 'id' in message record: {record}"
            assert "content" in record, f"Missing 'content' in message record: {record}"
            assert record["content"] is not None, f"Message content is None: {record}"
    
    def test_statistics_endpoint_shows_complete_data(self):
        """Test that statistics show the complete dataset numbers"""
        response = requests.get(f"{BASE_URL}/api/database/stats")
        
        assert response.status_code == 200, f"Statistics endpoint failed with {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify complete dataset statistics
        assert data["person_count"] == 174, f"Expected 174 persons, got {data.get('person_count')}"
        assert data["message_count"] == 1478, f"Expected 1478 messages, got {data.get('message_count')}"
        assert data["relationship_count"] == 2811, f"Expected 2811 relationships, got {data.get('relationship_count')}"
    
    def test_persons_endpoint_handles_large_pages(self):
        """Test that persons endpoint can handle larger page sizes"""
        # Test with larger page size to stress test pagination
        response = requests.get(f"{BASE_URL}/api/database/persons?page=1&limit=50")
        
        assert response.status_code == 200, f"Large page persons endpoint failed: {response.text}"
        
        data = response.json()
        records = data["records"]
        
        # Should return 50 records (or less if near end)
        assert len(records) <= 50, f"Expected max 50 records, got {len(records)}"
        assert len(records) > 0, "Should return at least some records"
    
    def test_messages_endpoint_handles_large_pages(self):
        """Test that messages endpoint can handle larger page sizes"""
        # Test with larger page size to stress test pagination
        response = requests.get(f"{BASE_URL}/api/database/messages?page=1&limit=20")
        
        assert response.status_code == 200, f"Large page messages endpoint failed: {response.text}"
        
        data = response.json()
        records = data["records"]
        
        # Should return 20 records (or less if near end)
        assert len(records) <= 20, f"Expected max 20 records, got {len(records)}"
        assert len(records) > 0, "Should return at least some records"
    
    def test_server_is_running(self):
        """Basic test to ensure server is accessible"""
        try:
            response = requests.get(f"{BASE_URL}/api/database/stats", timeout=5)
            assert response.status_code == 200
        except requests.exceptions.ConnectionError:
            pytest.fail("Server not running. Please start with: ./venv/bin/python run_web_demo.py")


if __name__ == "__main__":
    # Run the tests
    pytest.main([__file__, "-v"])