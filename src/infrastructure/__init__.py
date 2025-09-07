"""
Infrastructure Layer Public API.

Exports infrastructure adapters and database services.
Following the barrel pattern for clean imports while hiding internal implementation details.
"""

# Graph data services
from .adapters.neo4j_graph_service import Neo4jGraphService
from .adapters.file_graph_service import FileGraphService
from .adapters.graph_data_adapter import GraphDataAdapter

# Database clients (selective exposure)
from .databases.neo4j.direct_neo4j_data_access import get_neo4j_client, initialize_neo4j_client

# Parser services
from .parsers.telegram_html_parser import TelegramHTMLParser

__all__ = [
    # Graph services
    'Neo4jGraphService',
    'FileGraphService', 
    'GraphDataAdapter',
    
    # Database access
    'get_neo4j_client',
    'initialize_neo4j_client',
    
    # Parsers
    'TelegramHTMLParser'
]