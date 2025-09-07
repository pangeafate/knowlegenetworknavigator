"""Database mocking utilities for unit tests."""

import asyncio
from typing import Any, Dict, List, Optional, Union
from unittest.mock import AsyncMock, MagicMock

from qdrant_client.models import CollectionInfo, Distance, VectorParams


class MockNeo4jSession:
    """Mock Neo4j session for unit testing."""
    
    def __init__(self):
        self.closed = False
        self._transaction_data: Dict[str, Any] = {}
        self._query_results: Dict[str, List[Dict[str, Any]]] = {}
        
    def run(self, query: str, **parameters) -> 'MockNeo4jResult':
        """Mock query execution."""
        if self.closed:
            raise RuntimeError("Cannot run query on closed session")
            
        # Store query for inspection
        if not hasattr(self, '_executed_queries'):
            self._executed_queries = []
        self._executed_queries.append({'query': query, 'parameters': parameters})
        
        # Return predefined result or empty result
        result_data = self._query_results.get(query, [])
        return MockNeo4jResult(result_data)
        
    def close(self):
        """Close the mock session."""
        self.closed = True
        
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        
    def set_query_result(self, query: str, result_data: List[Dict[str, Any]]):
        """Set mock result for a specific query."""
        self._query_results[query] = result_data
        
    def get_executed_queries(self) -> List[Dict[str, Any]]:
        """Get list of executed queries for inspection."""
        return getattr(self, '_executed_queries', [])


class MockNeo4jResult:
    """Mock Neo4j query result."""
    
    def __init__(self, data: List[Dict[str, Any]]):
        self.data = data
        self._consumed = False
        
    def single(self) -> Dict[str, Any]:
        """Get single result record."""
        if not self.data:
            raise ValueError("No records available")
        if len(self.data) > 1:
            raise ValueError("Multiple records available, use list() instead")
        return self.data[0]
        
    def value(self) -> Any:
        """Get single value from single record."""
        record = self.single()
        if len(record) != 1:
            raise ValueError("Record must have exactly one value")
        return next(iter(record.values()))
        
    def values(self) -> List[Any]:
        """Get values from all records."""
        return [list(record.values())[0] for record in self.data]
        
    def to_df(self):
        """Mock pandas DataFrame conversion."""
        import pandas as pd
        return pd.DataFrame(self.data)
        
    def __iter__(self):
        return iter(self.data)
        
    def __len__(self):
        return len(self.data)


class MockNeo4jDriver:
    """Mock Neo4j driver for unit testing."""
    
    def __init__(self):
        self.closed = False
        self._sessions: List[MockNeo4jSession] = []
        
    def session(self) -> MockNeo4jSession:
        """Create a mock session."""
        if self.closed:
            raise RuntimeError("Driver is closed")
        session = MockNeo4jSession()
        self._sessions.append(session)
        return session
        
    def close(self):
        """Close the mock driver."""
        self.closed = True
        for session in self._sessions:
            if not session.closed:
                session.close()
                
    def verify_connectivity(self):
        """Mock connectivity verification."""
        if self.closed:
            raise RuntimeError("Driver is closed")
        return True


class MockQdrantClient:
    """Mock Qdrant client for unit testing."""
    
    def __init__(self):
        self.closed = False
        self.is_connected = True  # Add is_connected property
        self._collections: Dict[str, Dict[str, Any]] = {}
        self._vectors: Dict[str, Dict[str, Any]] = {}
        self._internal_client = MagicMock()  # Mock the internal client
        
        # Setup the internal client's methods
        self._internal_client.get_collections.return_value = []
        
    def get_client(self):
        """Return the internal Qdrant client (mocked)."""
        if self.closed or not self.is_connected:
            raise RuntimeError("Client is not connected")
        return self._internal_client
        
    def get_collections(self) -> List[CollectionInfo]:
        """Mock get collections."""
        if self.closed:
            raise RuntimeError("Client is closed")
            
        collections = []
        for name, config in self._collections.items():
            # Create mock collection info without requiring all fields
            collection_info = MagicMock(spec=CollectionInfo)
            collection_info.name = name
            collection_info.status = "green"
            collection_info.optimizer_status = "ok"
            collection_info.vectors_count = len(self._vectors.get(name, {}))
            collection_info.indexed_vectors_count = len(self._vectors.get(name, {}))
            collection_info.points_count = len(self._vectors.get(name, {}))
            collection_info.segments_count = 1
            collections.append(collection_info)
        return collections
        
    def create_collection(
        self, 
        collection_name: str, 
        vectors_config: VectorParams
    ) -> bool:
        """Mock create collection."""
        if self.closed:
            raise RuntimeError("Client is closed")
            
        self._collections[collection_name] = {
            "vectors_config": vectors_config,
            "distance": vectors_config.distance
        }
        self._vectors[collection_name] = {}
        return True
        
    def delete_collection(self, collection_name: str) -> bool:
        """Mock delete collection."""
        if self.closed:
            raise RuntimeError("Client is closed")
            
        if collection_name in self._collections:
            del self._collections[collection_name]
            del self._vectors[collection_name]
        return True
        
    def upsert(
        self, 
        collection_name: str, 
        points: List[Any]
    ) -> Dict[str, Any]:
        """Mock upsert vectors."""
        if self.closed:
            raise RuntimeError("Client is closed")
            
        if collection_name not in self._collections:
            # Auto-create collection for testing purposes
            from qdrant_client.models import VectorParams, Distance
            self._collections[collection_name] = {
                "vectors_config": VectorParams(size=768, distance=Distance.COSINE)
            }
            
        if collection_name not in self._vectors:
            self._vectors[collection_name] = {}
            
        for point in points:
            # Handle both dict and PointStruct objects
            if hasattr(point, 'id'):
                # PointStruct object
                point_id = point.id
                point_data = {
                    'id': point.id,
                    'vector': point.vector,
                    'payload': getattr(point, 'payload', {})
                }
            else:
                # Dict object
                point_id = point.get('id', len(self._vectors[collection_name]))
                point_data = point
                
            self._vectors[collection_name][point_id] = point_data
            
        return {"operation_id": 1, "status": "completed"}
        
    def search(
        self, 
        collection_name: str, 
        query_vector: List[float],
        limit: int = 10,
        **kwargs
    ) -> List[Dict[str, Any]]:
        """Mock vector search."""
        if self.closed:
            raise RuntimeError("Client is closed")
            
        if collection_name not in self._collections:
            raise ValueError(f"Collection {collection_name} does not exist")
            
        # Return mock search results
        vectors = list(self._vectors.get(collection_name, {}).values())
        return vectors[:limit]
        
    def close(self):
        """Close the mock client."""
        self.closed = True
        self.is_connected = False
        
    def create_collection(self, collection_name: str, vectors_config: Any, **kwargs):
        """Mock create collection."""
        if self.closed:
            raise RuntimeError("Client is closed")
            
        self._collections[collection_name] = {
            'name': collection_name,
            'config': vectors_config,
            **kwargs
        }
        return True
        
    def get_collection_info(self, collection_name: str):
        """Mock get collection info."""
        if collection_name not in self._collections:
            raise ValueError(f"Collection {collection_name} does not exist")
            
        # Create mock collection info
        collection_info = MagicMock(spec=CollectionInfo)
        collection_info.name = collection_name
        collection_info.status = "green"
        collection_info.optimizer_status = "ok"
        collection_info.vectors_count = len(self._vectors.get(collection_name, {}))
        collection_info.indexed_vectors_count = len(self._vectors.get(collection_name, {}))
        collection_info.points_count = len(self._vectors.get(collection_name, {}))
        collection_info.segments_count = 1
        return collection_info


class AsyncMockMixin:
    """Mixin to add async support to mock objects."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._async_methods = set()
        
    def make_async(self, method_name: str):
        """Make a method async."""
        if hasattr(self, method_name):
            original_method = getattr(self, method_name)
            
            async def async_method(*args, **kwargs):
                result = original_method(*args, **kwargs)
                return result
                
            setattr(self, method_name, async_method)
            self._async_methods.add(method_name)


class MockAsyncNeo4jSession(AsyncMockMixin, MockNeo4jSession):
    """Async version of MockNeo4jSession."""
    
    def __init__(self):
        super().__init__()
        self.make_async('run')
        
    async def run(self, query: str, **parameters):
        """Async mock query execution."""
        # Simulate async operation
        await asyncio.sleep(0.001)
        return super().run(query, **parameters)
        
    async def close(self):
        """Async close."""
        await asyncio.sleep(0.001)
        super().close()
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


class MockAsyncQdrantClient(AsyncMockMixin, MockQdrantClient):
    """Async version of MockQdrantClient."""
    
    def __init__(self):
        super().__init__()
        # Make key methods async
        for method in ['get_collections', 'create_collection', 'search', 'upsert']:
            self.make_async(method)
            
    async def close(self):
        """Async close."""
        await asyncio.sleep(0.001)
        super().close()


def create_mock_neo4j_driver() -> MockNeo4jDriver:
    """Factory function to create mock Neo4j driver."""
    return MockNeo4jDriver()


def create_mock_qdrant_client() -> MockQdrantClient:
    """Factory function to create mock Qdrant client."""
    return MockQdrantClient()


def create_async_mock_neo4j_driver() -> MagicMock:
    """Factory function to create async mock Neo4j driver."""
    driver = MagicMock()
    driver.session.return_value.__aenter__.return_value = MockAsyncNeo4jSession()
    return driver


def create_async_mock_qdrant_client() -> MockAsyncQdrantClient:
    """Factory function to create async mock Qdrant client."""
    return MockAsyncQdrantClient()


class DatabaseMockFactory:
    """Factory for creating various database mocks."""
    
    @staticmethod
    def create_neo4j_mocks(with_data: bool = False) -> Dict[str, Any]:
        """Create Neo4j mock objects.
        
        Args:
            with_data: Whether to populate with sample data
            
        Returns:
            Dictionary containing mock driver and session
        """
        driver = create_mock_neo4j_driver()
        session = driver.session()
        
        if with_data:
            # Add some sample data
            session.set_query_result(
                "MATCH (n) RETURN n",
                [{"n": {"id": "1", "name": "Test Node"}}]
            )
            
        return {
            "driver": driver,
            "session": session
        }
        
    @staticmethod
    def create_qdrant_mocks(with_collections: bool = False) -> Dict[str, Any]:
        """Create Qdrant mock objects.
        
        Args:
            with_collections: Whether to create sample collections
            
        Returns:
            Dictionary containing mock client
        """
        client = create_mock_qdrant_client()
        
        if with_collections:
            # Create sample collection
            client.create_collection(
                "test_collection",
                VectorParams(size=384, distance=Distance.COSINE)
            )
            
        return {"client": client}