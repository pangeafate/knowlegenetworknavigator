"""
Domain Layer Public API.

Exports core domain entities, value objects, and enums.
Following the barrel pattern for clean imports.
"""

# Core domain entities
from .entities.message import Message
from .entities.person import Person
from .entities.chat_session import ChatSession

# Domain enums
from .enums.message_type import MessageType

# Value objects (when implemented)
# from .value_objects import Timestamp, Reaction

__all__ = [
    # Entities
    'Message',
    'Person', 
    'ChatSession',
    
    # Enums
    'MessageType',
    
    # Value Objects (planned)
    # 'Timestamp',
    # 'Reaction'
]