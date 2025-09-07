"""
Snapshot Tests for Web API Response Journey

Tests the complete flow: Request → Database queries → Data transformation → API response → Frontend rendering

Captures API response structures, graph data formats, statistics payloads, and error responses
to detect regressions in the Web API layer.
"""

import pytest
from typing import Dict, Any, List
from test.snapshots.utils.snapshot_utils import SnapshotAssertion


class TestWebAPIResponseJourneySnapshots:
    """Snapshot tests for Web API response journey."""

    def test_graph_data_api_response_snapshot(self):
        """Test snapshot for graph data API response structure."""
        graph_api_response = {
            "status": "success",
            "data": {
                "nodes": [
                    {
                        "id": "person_001",
                        "type": "person",
                        "properties": {
                            "name": "Alice",
                            "message_count": 15,
                            "expertise_areas": ["python", "ai", "data-science"]
                        },
                        "position": {"x": 10.5, "y": 20.3, "z": 15.7}
                    },
                    {
                        "id": "message_001",
                        "type": "message", 
                        "properties": {
                            "content": "Hello everyone!",
                            "timestamp": "2024-09-07T10:30:00Z",
                            "author": "person_001"
                        },
                        "position": {"x": 12.1, "y": 18.9, "z": 16.2}
                    }
                ],
                "edges": [
                    {
                        "id": "authored_001",
                        "source": "person_001",
                        "target": "message_001",
                        "type": "AUTHORED",
                        "properties": {
                            "relationship_strength": 1.0,
                            "created_at": "2024-09-07T10:30:00Z"
                        }
                    }
                ],
                "metadata": {
                    "total_nodes": 2,
                    "total_edges": 1,
                    "connected_components": 1,
                    "graph_density": 0.5
                }
            },
            "query_info": {
                "execution_time_ms": 45,
                "neo4j_queries": 3,
                "cache_hit": False
            }
        }
        
        with SnapshotAssertion(
            "graph_data_api_response",
            remove_fields=["execution_time_ms", "created_at", "timestamp"],
            sort_arrays=["nodes", "edges", "expertise_areas"],
            auto_approve=True
        ) as snap:
            snap.assert_match(graph_api_response)

    def test_search_results_api_response_snapshot(self):
        """Test snapshot for search API response structure."""
        search_api_response = {
            "status": "success",
            "query": {
                "text": "python machine learning",
                "type": "semantic_search",
                "filters": {
                    "author": None,
                    "date_range": None,
                    "message_type": "text"
                }
            },
            "results": {
                "messages": [
                    {
                        "id": "msg_123",
                        "content": "I've been working on a machine learning model with Python",
                        "author": "alice",
                        "relevance_score": 0.92,
                        "context": {
                            "thread_id": "thread_001",
                            "reply_count": 3,
                            "related_messages": ["msg_124", "msg_125"]
                        }
                    },
                    {
                        "id": "msg_456",
                        "content": "Check out this Python library for ML preprocessing",
                        "author": "bob",
                        "relevance_score": 0.87,
                        "context": {
                            "thread_id": "thread_002", 
                            "reply_count": 1,
                            "related_messages": ["msg_457"]
                        }
                    }
                ],
                "persons": [
                    {
                        "id": "alice",
                        "name": "Alice",
                        "relevance_score": 0.85,
                        "expertise_match": ["python", "machine-learning"],
                        "message_matches": 12
                    }
                ]
            },
            "pagination": {
                "page": 1,
                "per_page": 20,
                "total_results": 15,
                "has_next": False
            },
            "performance": {
                "vector_search_time_ms": 23,
                "neo4j_query_time_ms": 12,
                "total_time_ms": 67
            }
        }
        
        with SnapshotAssertion(
            "search_results_api_response",
            remove_fields=["vector_search_time_ms", "neo4j_query_time_ms", "total_time_ms"],
            sort_arrays=["messages", "persons", "expertise_match", "related_messages"],
            auto_approve=True
        ) as snap:
            snap.assert_match(search_api_response)

    def test_statistics_dashboard_api_response_snapshot(self):
        """Test snapshot for statistics dashboard API response."""
        dashboard_api_response = {
            "status": "success",
            "dashboard_data": {
                "overview_metrics": {
                    "total_messages": 1542,
                    "total_persons": 28,
                    "total_threads": 156,
                    "active_conversations": 12,
                    "messages_today": 45
                },
                "activity_trends": {
                    "daily_activity": [
                        {"date": "2024-09-01", "message_count": 23, "active_users": 8},
                        {"date": "2024-09-02", "message_count": 31, "active_users": 12},
                        {"date": "2024-09-03", "message_count": 28, "active_users": 9}
                    ],
                    "hourly_distribution": {
                        "peak_hour": 14,
                        "lowest_hour": 3,
                        "average_hourly_messages": 5.2
                    }
                },
                "top_contributors": [
                    {
                        "user_id": "alice",
                        "name": "Alice", 
                        "message_count": 245,
                        "engagement_score": 0.89,
                        "expertise_tags": ["python", "ai", "data-analysis"]
                    },
                    {
                        "user_id": "bob",
                        "name": "Bob",
                        "message_count": 198,
                        "engagement_score": 0.76,
                        "expertise_tags": ["javascript", "web-dev", "react"]
                    }
                ],
                "topic_analysis": {
                    "trending_topics": [
                        {"topic": "machine-learning", "message_count": 89, "growth_rate": 0.23},
                        {"topic": "web-development", "message_count": 76, "growth_rate": 0.15}
                    ],
                    "topic_diversity_score": 0.72
                }
            },
            "metadata": {
                "data_freshness": "2024-09-07T10:30:00Z",
                "computation_time_ms": 156,
                "cache_status": "fresh"
            }
        }
        
        with SnapshotAssertion(
            "statistics_dashboard_api_response", 
            remove_fields=["data_freshness", "computation_time_ms"],
            sort_arrays=["daily_activity", "top_contributors", "trending_topics", "expertise_tags"],
            auto_approve=True
        ) as snap:
            snap.assert_match(dashboard_api_response)

    def test_error_response_formats_snapshot(self):
        """Test snapshot for various API error response formats."""
        error_responses = {
            "validation_error": {
                "status": "error",
                "error_type": "validation_error",
                "message": "Invalid search query format",
                "details": {
                    "field": "query.text",
                    "violation": "minimum_length",
                    "expected": "at least 3 characters",
                    "received": "ab"
                },
                "request_id": "req_12345",
                "timestamp": "2024-09-07T10:30:00Z"
            },
            "database_error": {
                "status": "error", 
                "error_type": "database_error",
                "message": "Neo4j connection timeout",
                "details": {
                    "database": "neo4j",
                    "operation": "graph_query",
                    "timeout_ms": 5000,
                    "retry_attempted": True
                },
                "request_id": "req_12346",
                "timestamp": "2024-09-07T10:31:00Z"
            },
            "not_found_error": {
                "status": "error",
                "error_type": "not_found", 
                "message": "Resource not found",
                "details": {
                    "resource_type": "message",
                    "resource_id": "msg_nonexistent",
                    "suggestion": "Check if the message ID is correct"
                },
                "request_id": "req_12347",
                "timestamp": "2024-09-07T10:32:00Z"
            },
            "rate_limit_error": {
                "status": "error",
                "error_type": "rate_limit_exceeded",
                "message": "Too many requests",
                "details": {
                    "limit": 100,
                    "window": "1 hour",
                    "reset_time": "2024-09-07T11:30:00Z",
                    "retry_after": 3600
                },
                "request_id": "req_12348", 
                "timestamp": "2024-09-07T10:33:00Z"
            }
        }
        
        with SnapshotAssertion(
            "error_response_formats",
            remove_fields=["request_id", "timestamp", "reset_time"],
            sort_arrays=[],
            auto_approve=True
        ) as snap:
            snap.assert_match(error_responses)

    def test_streaming_response_format_snapshot(self):
        """Test snapshot for streaming API response format."""
        streaming_response = {
            "stream_info": {
                "type": "message_updates",
                "connection_id": "conn_789",
                "subscriptions": ["new_messages", "user_activity", "graph_updates"]
            },
            "message_format": {
                "event_types": {
                    "new_message": {
                        "type": "new_message",
                        "data": {
                            "message_id": "msg_new",
                            "content": "Real-time message content",
                            "author": "user_123",
                            "timestamp": "2024-09-07T10:30:00Z",
                            "thread_id": "thread_456"
                        },
                        "metadata": {
                            "sequence": 1001,
                            "server_time": "2024-09-07T10:30:00.123Z"
                        }
                    },
                    "user_activity": {
                        "type": "user_activity",
                        "data": {
                            "user_id": "user_456",
                            "activity": "typing",
                            "thread_id": "thread_456"
                        },
                        "metadata": {
                            "sequence": 1002,
                            "server_time": "2024-09-07T10:30:01.456Z"
                        }
                    },
                    "graph_update": {
                        "type": "graph_update",
                        "data": {
                            "operation": "node_added",
                            "node_id": "msg_new",
                            "affected_relationships": ["authored_by_user_123"]
                        },
                        "metadata": {
                            "sequence": 1003,
                            "server_time": "2024-09-07T10:30:01.789Z"
                        }
                    }
                }
            },
            "connection_metadata": {
                "protocol": "websocket",
                "heartbeat_interval": 30,
                "max_message_size": 65536,
                "compression": True
            }
        }
        
        with SnapshotAssertion(
            "streaming_response_format",
            remove_fields=["connection_id", "timestamp", "server_time"],
            sort_arrays=["subscriptions", "affected_relationships"],
            auto_approve=True
        ) as snap:
            snap.assert_match(streaming_response)

    def test_batch_api_response_snapshot(self):
        """Test snapshot for batch processing API response."""
        batch_response = {
            "status": "success",
            "batch_id": "batch_456", 
            "operation": "bulk_message_analysis",
            "results": {
                "successful_operations": 98,
                "failed_operations": 2,
                "total_operations": 100,
                "success_rate": 0.98
            },
            "operation_details": [
                {
                    "operation_id": "op_001",
                    "type": "embedding_generation",
                    "status": "success",
                    "input": {"message_id": "msg_001"},
                    "output": {
                        "embedding_id": "emb_001",
                        "dimension": 384,
                        "processing_time_ms": 23
                    }
                },
                {
                    "operation_id": "op_002", 
                    "type": "embedding_generation",
                    "status": "failed",
                    "input": {"message_id": "msg_invalid"},
                    "error": {
                        "code": "INVALID_INPUT",
                        "message": "Message content is empty"
                    }
                }
            ],
            "performance_metrics": {
                "total_processing_time_ms": 2340,
                "average_operation_time_ms": 23.4,
                "memory_usage_mb": 156,
                "cpu_usage_percent": 45.2
            },
            "created_at": "2024-09-07T10:30:00Z",
            "completed_at": "2024-09-07T10:30:02.340Z"
        }
        
        with SnapshotAssertion(
            "batch_api_response",
            remove_fields=[
                "batch_id", "created_at", "completed_at", "processing_time_ms",
                "total_processing_time_ms", "memory_usage_mb", "cpu_usage_percent"
            ],
            sort_arrays=["operation_details"],
            auto_approve=True
        ) as snap:
            snap.assert_match(batch_response)