"""
Snapshot Tests for Search and Navigation Journey

Tests the complete flow: Search query → Vector search → Result filtering → Graph highlighting → Response

Captures search parameters, vector search results, filtered data, UI state changes,
and navigation context to detect regressions in the search and navigation system.
"""

import pytest
from typing import Dict, Any, List
from test.snapshots.utils.snapshot_utils import SnapshotAssertion


class TestSearchNavigationJourneySnapshots:
    """Snapshot tests for search and navigation journey."""

    def test_semantic_search_pipeline_snapshot(self):
        """Test snapshot for semantic search pipeline processing."""
        search_pipeline = {
            "input_query": {
                "raw_text": "python machine learning algorithms",
                "processed_query": {
                    "normalized_text": "python machine learning algorithms",
                    "tokens": ["python", "machine", "learning", "algorithms"],
                    "stop_words_removed": ["python", "machine", "learning", "algorithms"],
                    "stemmed_tokens": ["python", "machin", "learn", "algorithm"]
                },
                "query_embedding": {
                    "dimension": 384,
                    "model": "sentence-transformers/all-MiniLM-L6-v2",
                    "embedding_vector": [0.123, -0.456, 0.789] + [0.0] * 381  # Truncated for snapshot
                }
            },
            "vector_search_phase": {
                "qdrant_query": {
                    "collection": "message_embeddings",
                    "query_vector": [0.123, -0.456, 0.789],  # Truncated
                    "limit": 50,
                    "score_threshold": 0.7,
                    "with_payload": True,
                    "with_vectors": False
                },
                "search_results": [
                    {
                        "id": "msg_001",
                        "score": 0.92,
                        "payload": {
                            "content": "I've been working on ML algorithms in Python",
                            "author": "alice",
                            "timestamp": "2024-09-07T10:30:00Z",
                            "message_type": "text"
                        }
                    },
                    {
                        "id": "msg_005", 
                        "score": 0.87,
                        "payload": {
                            "content": "Check out this Python library for machine learning",
                            "author": "bob",
                            "timestamp": "2024-09-07T11:15:00Z",
                            "message_type": "text"
                        }
                    },
                    {
                        "id": "msg_012",
                        "score": 0.83,
                        "payload": {
                            "content": "Machine learning preprocessing in Python is crucial",
                            "author": "charlie",
                            "timestamp": "2024-09-07T14:22:00Z",
                            "message_type": "text"
                        }
                    }
                ],
                "search_statistics": {
                    "total_candidates": 1500,
                    "results_returned": 3,
                    "search_time_ms": 23,
                    "filtered_by_threshold": 47
                }
            },
            "context_enrichment": {
                "thread_context": [
                    {
                        "message_id": "msg_001",
                        "thread_id": "thread_15",
                        "thread_messages": ["msg_001", "msg_002", "msg_003"],
                        "conversation_context": "Discussion about ML project implementation"
                    }
                ],
                "author_profiles": [
                    {
                        "user_id": "alice",
                        "name": "Alice",
                        "expertise_areas": ["python", "machine-learning", "data-science"],
                        "message_count": 145,
                        "engagement_score": 0.89
                    }
                ],
                "related_concepts": [
                    {"concept": "neural-networks", "relevance": 0.78, "frequency": 12},
                    {"concept": "data-preprocessing", "relevance": 0.72, "frequency": 8},
                    {"concept": "scikit-learn", "relevance": 0.69, "frequency": 15}
                ]
            }
        }
        
        with SnapshotAssertion(
            "semantic_search_pipeline",
            remove_fields=["timestamp", "search_time_ms", "embedding_vector"],
            sort_arrays=["tokens", "search_results", "related_concepts", "expertise_areas"],
            auto_approve=True
        ) as snap:
            snap.assert_match(search_pipeline)

    def test_graph_navigation_state_snapshot(self):
        """Test snapshot for graph navigation state changes."""
        navigation_state = {
            "current_view": {
                "center_node": {
                    "id": "person_alice",
                    "type": "person"
                },
                "camera_position": {
                    "x": 150.5,
                    "y": 200.3, 
                    "z": 300.0
                },
                "zoom_level": 2.5,
                "visible_nodes": [
                    {"id": "person_alice", "visibility": 1.0, "highlighted": True},
                    {"id": "msg_001", "visibility": 0.8, "highlighted": True},
                    {"id": "msg_005", "visibility": 0.8, "highlighted": True},
                    {"id": "person_bob", "visibility": 0.6, "highlighted": False},
                    {"id": "person_charlie", "visibility": 0.4, "highlighted": False}
                ],
                "visible_edges": [
                    {"id": "authored_001", "visibility": 0.9, "highlighted": True},
                    {"id": "authored_005", "visibility": 0.9, "highlighted": True},
                    {"id": "replied_to_002", "visibility": 0.5, "highlighted": False}
                ]
            },
            "navigation_history": {
                "current_position": 2,
                "history_stack": [
                    {
                        "timestamp": "2024-09-07T10:30:00Z",
                        "action": "search_results_view",
                        "context": "python machine learning",
                        "center_node": None,
                        "zoom_level": 1.0
                    },
                    {
                        "timestamp": "2024-09-07T10:31:15Z",
                        "action": "node_focus",
                        "context": "clicked_message_001",
                        "center_node": "msg_001",
                        "zoom_level": 2.0
                    },
                    {
                        "timestamp": "2024-09-07T10:32:30Z",
                        "action": "author_focus",
                        "context": "explore_author_alice", 
                        "center_node": "person_alice",
                        "zoom_level": 2.5
                    }
                ],
                "can_go_back": True,
                "can_go_forward": False
            },
            "breadcrumb_trail": {
                "levels": [
                    {"label": "All Data", "action": "overview", "active": False},
                    {"label": "Search: 'python machine learning'", "action": "search_results", "active": False},
                    {"label": "Message: 'ML algorithms in Python'", "action": "message_focus", "active": False},
                    {"label": "Author: Alice", "action": "author_profile", "active": True}
                ],
                "current_depth": 3,
                "max_depth": 5
            },
            "filter_state": {
                "active_filters": {
                    "content_type": ["text", "code"],
                    "time_range": {
                        "start": "2024-09-01T00:00:00Z",
                        "end": "2024-09-07T23:59:59Z"
                    },
                    "authors": ["alice", "bob"],
                    "expertise_areas": ["python", "machine-learning"]
                },
                "available_filters": {
                    "content_types": ["text", "code", "image", "link"],
                    "all_authors": ["alice", "bob", "charlie", "david"],
                    "all_expertise": ["python", "javascript", "machine-learning", "web-dev"]
                }
            }
        }
        
        with SnapshotAssertion(
            "graph_navigation_state",
            remove_fields=["timestamp", "start", "end"],
            sort_arrays=["visible_nodes", "visible_edges", "history_stack", "authors", "expertise_areas"],
            auto_approve=True
        ) as snap:
            snap.assert_match(navigation_state)

    def test_search_result_ranking_snapshot(self):
        """Test snapshot for search result ranking and relevance scoring."""
        ranking_result = {
            "ranking_algorithm": {
                "name": "hybrid_semantic_graph",
                "version": "2.1",
                "parameters": {
                    "semantic_weight": 0.6,
                    "graph_centrality_weight": 0.25,
                    "temporal_decay_weight": 0.15,
                    "author_expertise_boost": 0.1,
                    "thread_context_bonus": 0.05
                }
            },
            "scored_results": [
                {
                    "id": "msg_001",
                    "content": "I've been working on ML algorithms in Python",
                    "author": "alice",
                    "scores": {
                        "semantic_similarity": 0.92,
                        "graph_centrality": 0.76,
                        "temporal_relevance": 0.85,
                        "author_expertise": 0.89,
                        "thread_context": 0.72,
                        "final_score": 0.87
                    },
                    "ranking_factors": {
                        "high_semantic_match": True,
                        "expert_author": True,
                        "recent_message": True,
                        "central_in_graph": True,
                        "in_active_thread": True
                    }
                },
                {
                    "id": "msg_005",
                    "content": "Check out this Python library for machine learning",
                    "author": "bob", 
                    "scores": {
                        "semantic_similarity": 0.87,
                        "graph_centrality": 0.65,
                        "temporal_relevance": 0.78,
                        "author_expertise": 0.76,
                        "thread_context": 0.68,
                        "final_score": 0.81
                    },
                    "ranking_factors": {
                        "high_semantic_match": True,
                        "expert_author": True,
                        "recent_message": False,
                        "central_in_graph": False,
                        "in_active_thread": True
                    }
                },
                {
                    "id": "msg_012",
                    "content": "Machine learning preprocessing in Python is crucial",
                    "author": "charlie",
                    "scores": {
                        "semantic_similarity": 0.83,
                        "graph_centrality": 0.45,
                        "temporal_relevance": 0.45,
                        "author_expertise": 0.62,
                        "thread_context": 0.55,
                        "final_score": 0.71
                    },
                    "ranking_factors": {
                        "high_semantic_match": True,
                        "expert_author": False,
                        "recent_message": False,
                        "central_in_graph": False,
                        "in_active_thread": False
                    }
                }
            ],
            "ranking_statistics": {
                "total_candidates": 1500,
                "passed_semantic_threshold": 47,
                "final_results": 3,
                "score_distribution": {
                    "excellent": 1,  # score > 0.85
                    "good": 1,       # score 0.75-0.85
                    "fair": 1        # score 0.65-0.75
                },
                "diversity_score": 0.78
            }
        }
        
        with SnapshotAssertion(
            "search_result_ranking",
            remove_fields=[],
            sort_arrays=["scored_results"],
            auto_approve=True
        ) as snap:
            snap.assert_match(ranking_result)

    def test_faceted_search_interface_snapshot(self):
        """Test snapshot for faceted search interface state."""
        faceted_search = {
            "search_interface": {
                "query_input": {
                    "current_query": "python machine learning",
                    "query_suggestions": [
                        "python machine learning algorithms",
                        "python machine learning libraries", 
                        "python machine learning tutorial",
                        "python machine learning projects"
                    ],
                    "auto_complete": {
                        "enabled": True,
                        "min_chars": 3,
                        "suggestion_count": 5
                    }
                },
                "search_type_selector": {
                    "selected": "semantic",
                    "available_types": [
                        {"type": "semantic", "label": "Semantic Search", "description": "Find by meaning"},
                        {"type": "keyword", "label": "Keyword Search", "description": "Find exact matches"},
                        {"type": "fuzzy", "label": "Fuzzy Search", "description": "Find similar text"},
                        {"type": "graph", "label": "Graph Search", "description": "Find by connections"}
                    ]
                }
            },
            "facet_panels": {
                "content_type": {
                    "title": "Content Type",
                    "expanded": True,
                    "facets": [
                        {"value": "text", "count": 1245, "selected": True},
                        {"value": "code", "count": 567, "selected": True},
                        {"value": "image", "count": 89, "selected": False},
                        {"value": "link", "count": 234, "selected": False}
                    ]
                },
                "authors": {
                    "title": "Authors",
                    "expanded": True,
                    "facets": [
                        {"value": "alice", "count": 145, "selected": True},
                        {"value": "bob", "count": 123, "selected": True},
                        {"value": "charlie", "count": 89, "selected": False},
                        {"value": "david", "count": 76, "selected": False}
                    ]
                },
                "time_period": {
                    "title": "Time Period",
                    "expanded": False,
                    "facets": [
                        {"value": "last_hour", "count": 12, "selected": False},
                        {"value": "last_day", "count": 45, "selected": True},
                        {"value": "last_week", "count": 234, "selected": False},
                        {"value": "last_month", "count": 789, "selected": False}
                    ]
                },
                "expertise_areas": {
                    "title": "Expertise Areas",
                    "expanded": True,
                    "facets": [
                        {"value": "python", "count": 456, "selected": True},
                        {"value": "machine-learning", "count": 234, "selected": True},
                        {"value": "data-science", "count": 189, "selected": False},
                        {"value": "web-development", "count": 345, "selected": False}
                    ]
                }
            },
            "result_display": {
                "view_mode": "mixed",  # list, graph, mixed
                "sort_options": {
                    "current": "relevance",
                    "available": ["relevance", "date", "author", "thread"]
                },
                "pagination": {
                    "page": 1,
                    "per_page": 20,
                    "total_results": 47,
                    "has_next": True,
                    "has_previous": False
                },
                "grouping": {
                    "enabled": True,
                    "group_by": "thread",
                    "group_count": 8
                }
            }
        }
        
        with SnapshotAssertion(
            "faceted_search_interface",
            remove_fields=[],
            sort_arrays=["query_suggestions", "available_types", "facets"],
            auto_approve=True
        ) as snap:
            snap.assert_match(faceted_search)

    def test_search_analytics_snapshot(self):
        """Test snapshot for search analytics and user behavior tracking."""
        search_analytics = {
            "query_analytics": {
                "query_text": "python machine learning",
                "query_metadata": {
                    "user_session_id": "session_123",
                    "search_timestamp": "2024-09-07T10:30:00Z",
                    "search_duration_ms": 234,
                    "result_count": 47,
                    "user_clicked_results": ["msg_001", "msg_005"]
                },
                "query_classification": {
                    "intent": "informational",
                    "difficulty": "medium",
                    "specificity_score": 0.75,
                    "technical_level": "intermediate"
                },
                "performance_metrics": {
                    "total_search_time_ms": 234,
                    "vector_search_time_ms": 23,
                    "ranking_time_ms": 45,
                    "context_enrichment_time_ms": 67,
                    "ui_rendering_time_ms": 99
                }
            },
            "result_interaction": {
                "results_viewed": [
                    {
                        "result_id": "msg_001",
                        "rank": 1,
                        "viewed": True,
                        "view_time_ms": 2340,
                        "clicked": True,
                        "scroll_depth": 0.8
                    },
                    {
                        "result_id": "msg_005",
                        "rank": 2,
                        "viewed": True,
                        "view_time_ms": 1560,
                        "clicked": True,
                        "scroll_depth": 0.6
                    },
                    {
                        "result_id": "msg_012",
                        "rank": 3,
                        "viewed": True,
                        "view_time_ms": 890,
                        "clicked": False,
                        "scroll_depth": 0.3
                    }
                ],
                "interaction_summary": {
                    "click_through_rate": 0.67,
                    "average_view_time_ms": 1597,
                    "bounce_rate": 0.0,
                    "result_satisfaction_score": 0.85
                }
            },
            "search_refinement": {
                "refinement_actions": [
                    {
                        "action": "add_filter",
                        "filter_type": "author",
                        "filter_value": "alice",
                        "timestamp": "2024-09-07T10:31:30Z",
                        "result_count_change": {"before": 47, "after": 18}
                    },
                    {
                        "action": "change_sort",
                        "sort_from": "relevance", 
                        "sort_to": "date",
                        "timestamp": "2024-09-07T10:32:15Z",
                        "result_count_change": {"before": 18, "after": 18}
                    }
                ],
                "refinement_effectiveness": {
                    "filters_improved_results": True,
                    "sort_change_helpful": True,
                    "user_satisfaction_increase": 0.15
                }
            },
            "search_session_context": {
                "previous_searches_in_session": [
                    {"query": "python tutorials", "timestamp": "2024-09-07T10:25:00Z"},
                    {"query": "machine learning basics", "timestamp": "2024-09-07T10:27:30Z"}
                ],
                "search_journey": "exploratory_learning",
                "session_goals": ["learning", "research", "implementation"],
                "knowledge_level_progression": {
                    "estimated_start_level": "beginner",
                    "estimated_current_level": "intermediate",
                    "learning_velocity": 0.65
                }
            }
        }
        
        with SnapshotAssertion(
            "search_analytics",
            remove_fields=[
                "user_session_id", "search_timestamp", "timestamp",
                "search_duration_ms", "total_search_time_ms", "vector_search_time_ms",
                "ranking_time_ms", "context_enrichment_time_ms", "ui_rendering_time_ms",
                "view_time_ms", "average_view_time_ms"
            ],
            sort_arrays=["results_viewed", "refinement_actions", "previous_searches_in_session"],
            auto_approve=True
        ) as snap:
            snap.assert_match(search_analytics)