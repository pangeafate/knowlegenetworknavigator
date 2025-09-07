"""
Application Layer Interfaces.

Defines contracts and protocols for the application layer to interact with infrastructure.
Following dependency inversion principle, these interfaces are owned by the application layer.
"""

from .graph_service import GraphService

__all__ = [
    'GraphService'
]