"""
Output normalizer for approval tests.

Provides utilities to normalize complex output structures for deterministic
approval testing by removing non-deterministic fields and standardizing formats.
"""
import json
import hashlib
import re
from datetime import datetime
from typing import Any, Dict, List, Union, Set
from decimal import Decimal


class OutputNormalizer:
    """
    Normalizes output data for consistent approval testing.
    
    Handles removal of non-deterministic fields, sorting of arrays,
    normalization of floating point numbers, and masking of sensitive data.
    """
    
    def __init__(
        self,
        timestamp_fields: Set[str] = None,
        id_fields: Set[str] = None,
        sensitive_fields: Set[str] = None,
        float_precision: int = 6
    ):
        """
        Initialize output normalizer.
        
        Args:
            timestamp_fields: Field names to remove/normalize as timestamps
            id_fields: Field names to normalize as deterministic IDs
            sensitive_fields: Field names to mask for security
            float_precision: Decimal places for float normalization
        """
        self.timestamp_fields = timestamp_fields or {
            'timestamp', 'created_at', 'updated_at', 'date', 'time'
        }
        self.id_fields = id_fields or {
            'id', 'uuid', 'guid', 'session_id', 'request_id'
        }
        self.sensitive_fields = sensitive_fields or {
            'password', 'token', 'secret', 'key', 'api_key'
        }
        self.float_precision = float_precision
    
    def normalize_json(self, data: Any) -> str:
        """
        Normalize data structure and return as formatted JSON.
        
        Args:
            data: Input data structure to normalize
            
        Returns:
            Normalized JSON string with consistent formatting
        """
        normalized = self._normalize_recursive(data)
        return json.dumps(normalized, indent=2, sort_keys=True, ensure_ascii=False)
    
    def _normalize_recursive(self, obj: Any) -> Any:
        """Recursively normalize data structure."""
        if isinstance(obj, dict):
            return self._normalize_dict(obj)
        elif isinstance(obj, list):
            return self._normalize_list(obj)
        elif isinstance(obj, (float, Decimal)):
            return self._normalize_float(obj)
        elif isinstance(obj, str):
            return self._normalize_string(obj)
        else:
            return obj
    
    def _normalize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize dictionary by handling special fields and recursive calls."""
        normalized = {}
        
        for key, value in data.items():
            if key in self.timestamp_fields:
                normalized[key] = "<TIMESTAMP>"
            elif key in self.id_fields:
                normalized[key] = self._normalize_id(value)
            elif key in self.sensitive_fields:
                normalized[key] = "<REDACTED>"
            else:
                normalized[key] = self._normalize_recursive(value)
        
        return normalized
    
    def _normalize_list(self, data: List[Any]) -> List[Any]:
        """Normalize list by sorting if possible and recursively normalizing items."""
        normalized_items = [self._normalize_recursive(item) for item in data]
        
        # Try to sort if all items are comparable
        try:
            if all(isinstance(item, (str, int, float)) for item in normalized_items):
                return sorted(normalized_items)
        except TypeError:
            pass
        
        return normalized_items
    
    def _normalize_float(self, value: Union[float, Decimal]) -> float:
        """Normalize floating point numbers to consistent precision."""
        return round(float(value), self.float_precision)
    
    def _normalize_string(self, value: str) -> str:
        """Normalize strings by removing memory addresses and temporary paths."""
        # Remove memory addresses
        value = re.sub(r'0x[0-9a-fA-F]+', '<MEMORY_ADDRESS>', value)
        
        # Remove temporary file paths
        value = re.sub(r'/tmp/[^/\s]+', '<TEMP_PATH>', value)
        value = re.sub(r'C:\\Users\\[^\\]+\\AppData\\Local\\Temp\\[^\\]+', '<TEMP_PATH>', value)
        
        # Normalize UUIDs to consistent format
        value = re.sub(
            r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',
            '<UUID>',
            value
        )
        
        return value
    
    def _normalize_id(self, value: Any) -> str:
        """Convert various ID formats to normalized representation."""
        if isinstance(value, str):
            # If it looks like a UUID, normalize it
            if re.match(r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$', value):
                return "<UUID_ID>"
            # If it's a short hash, normalize it
            elif re.match(r'^[0-9a-fA-F]{6,}$', value):
                return "<HASH_ID>"
        
        # Use a deterministic hash function instead of built-in hash()
        deterministic_hash = int(hashlib.md5(str(value).encode()).hexdigest()[:8], 16)
        return f"<ID:{deterministic_hash % 10000:04d}>"


class TelegramExportNormalizer(OutputNormalizer):
    """Specialized normalizer for Telegram export processing outputs."""
    
    def __init__(self):
        super().__init__(
            timestamp_fields={'timestamp', 'date', 'message_date'},
            id_fields={'id', 'message_id', 'chat_id', 'user_id'},
            sensitive_fields={'phone_number', 'email'}
        )
    
    def normalize_telegram_export(self, export_data: Dict[str, Any]) -> str:
        """Normalize complete Telegram export output."""
        # Ensure consistent ordering of messages
        if 'messages' in export_data:
            export_data['messages'] = sorted(
                export_data['messages'],
                key=lambda msg: msg.get('id', 0)
            )
        
        return self.normalize_json(export_data)


class GraphVisualizationNormalizer(OutputNormalizer):
    """Specialized normalizer for 3D graph visualization data."""
    
    def __init__(self):
        super().__init__(
            timestamp_fields={'created_at', 'updated_at'},
            id_fields={'node_id', 'link_id', 'graph_id'},
            float_precision=4  # Lower precision for coordinates
        )
    
    def normalize_graph_data(self, graph_data: Dict[str, Any]) -> str:
        """Normalize graph visualization data structure."""
        # Sort nodes and links by ID for consistent ordering
        if 'nodes' in graph_data:
            graph_data['nodes'] = sorted(
                graph_data['nodes'],
                key=lambda node: str(node.get('id', ''))
            )
        
        if 'links' in graph_data:
            graph_data['links'] = sorted(
                graph_data['links'],
                key=lambda link: (str(link.get('source', '')), str(link.get('target', '')))
            )
        
        return self.normalize_json(graph_data)


class VectorSearchNormalizer(OutputNormalizer):
    """Specialized normalizer for vector search results."""
    
    def __init__(self):
        super().__init__(
            timestamp_fields={'indexed_at', 'search_time'},
            id_fields={'document_id', 'vector_id', 'search_id'},
            float_precision=4  # Similarity scores precision
        )
    
    def normalize_search_results(self, search_results: Dict[str, Any]) -> str:
        """Normalize vector search results."""
        # Sort results by normalized similarity score
        if 'results' in search_results:
            search_results['results'] = sorted(
                search_results['results'],
                key=lambda result: result.get('similarity_score', 0),
                reverse=True
            )
        
        return self.normalize_json(search_results)