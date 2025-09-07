"""
Thread Context Embedder for generating conversation-level embeddings.

This module processes chat sessions and message sequences to create thread-level
embeddings that capture conversational context and participant dynamics.
"""
import logging
from typing import List, Dict, Protocol
import numpy as np

from src.domain.entities.chat_session import ChatSession
from src.domain.entities.message import Message
from .thread_embedding import ThreadEmbedding

logger = logging.getLogger(__name__)


class EncoderProtocol(Protocol):
    """Protocol for embedding encoders (LaBSE)."""
    
    def encode(self, text: str) -> np.ndarray:
        """Encode single text into embedding vector."""
        ...


class ThreadEmbedder:
    """
    Service for generating thread-level embeddings from conversation sequences.
    
    Processes ChatSession and Message objects to create ThreadEmbedding instances
    that capture conversational context, participant contributions, and thread summaries.
    """
    
    def __init__(self, encoder: EncoderProtocol) -> None:
        """
        Initialize the thread embedder with encoder dependency.
        
        Args:
            encoder: LaBSE encoder for generating embeddings
        """
        if not encoder:
            raise TypeError("Encoder dependency is required")
        self.encoder = encoder
    
    def embed_thread(self, chat_session: ChatSession, messages: List[Message]) -> ThreadEmbedding:
        """
        Generate thread embedding from ChatSession and Message sequence.
        
        Args:
            chat_session: The ChatSession containing thread metadata
            messages: List of Message objects in the thread
            
        Returns:
            ThreadEmbedding with conversational context and vector
            
        Raises:
            TypeError: If chat_session is not ChatSession instance
            ValueError: If messages list is empty
        """
        if not isinstance(chat_session, ChatSession):
            raise TypeError("Expected ChatSession instance")
            
        if not messages:
            raise ValueError("Messages list cannot be empty")
        
        # Generate thread summary from messages
        thread_summary = self.create_thread_summary(messages)
        
        # Calculate participant contribution weights
        participant_weights = self.weight_participant_contributions(messages)
        
        # Generate thread embedding from summary
        thread_vector = self.encoder.encode(thread_summary)
        vector_list = thread_vector.tolist() if isinstance(thread_vector, np.ndarray) else list(thread_vector)
        
        # Create unique thread ID from chat session and message range
        thread_id = f"{chat_session.chat_name}_{messages[0].id}_{messages[-1].id}"
        
        return ThreadEmbedding(
            thread_id=thread_id,
            thread_summary=thread_summary,
            participant_weights=participant_weights,
            message_count=len(messages),
            vector=vector_list,
            chat_session_name=chat_session.chat_name
        )
    
    def create_thread_summary(self, messages: List[Message]) -> str:
        """
        Generate conversational summary from message sequence.
        
        Creates a summary that captures the thread's conversational context,
        key topics, and participant interactions.
        
        Args:
            messages: List of Message objects in chronological order
            
        Returns:
            String summary of the thread conversation
        """
        if not messages:
            return "No messages in thread"
        
        if len(messages) == 1:
            return f"Single message discussion: {messages[0].content[:100]}"
        
        # Extract key elements for summary
        participants = list(set(msg.author for msg in messages))
        first_message = messages[0].content
        last_message = messages[-1].content
        
        # Count replies to understand conversation flow
        reply_count = sum(1 for msg in messages if msg.reply_to_id is not None)
        
        # Create contextual summary
        participant_list = ", ".join(participants[:3])  # Limit to first 3 participants
        if len(participants) > 3:
            participant_list += f" and {len(participants) - 3} others"
        
        summary_parts = [
            f"Thread discussion between {participant_list}",
            f"Started with: {first_message[:50]}{'...' if len(first_message) > 50 else ''}",
        ]
        
        if reply_count > 0:
            summary_parts.append(f"Contains {reply_count} replies indicating active engagement")
        
        if len(messages) > 2:
            summary_parts.append(f"Concluded with: {last_message[:50]}{'...' if len(last_message) > 50 else ''}")
        
        return " | ".join(summary_parts)
    
    def weight_participant_contributions(self, messages: List[Message]) -> Dict[str, float]:
        """
        Calculate participant contribution weights based on message engagement.
        
        Weights are calculated based on:
        - Number of messages sent (base weight)
        - Number of replies received (engagement weight)  
        - Message length (content weight)
        
        Args:
            messages: List of Message objects
            
        Returns:
            Dictionary mapping participant IDs to contribution weights (sum to 1.0)
        """
        if not messages:
            return {}
        
        # Count messages per participant
        message_counts = {}
        reply_counts = {}  # How many replies each participant received
        content_lengths = {}
        
        for message in messages:
            author = message.author
            
            # Count messages
            message_counts[author] = message_counts.get(author, 0) + 1
            
            # Count content length
            if author not in content_lengths:
                content_lengths[author] = 0
            content_lengths[author] += len(message.content)
            
            # Count replies received
            if message.reply_to_id:
                # Find the original message author
                for orig_msg in messages:
                    if orig_msg.id == message.reply_to_id:
                        orig_author = orig_msg.author
                        reply_counts[orig_author] = reply_counts.get(orig_author, 0) + 1
                        break
        
        # Calculate weighted scores
        participants = list(message_counts.keys())
        if len(participants) == 1:
            return {participants[0]: 1.0}
        
        scores = {}
        for participant in participants:
            # Base weight from message count (0.5 factor)
            msg_weight = message_counts.get(participant, 0) * 0.5
            
            # Engagement weight from replies received (0.3 factor)
            reply_weight = reply_counts.get(participant, 0) * 0.3
            
            # Content weight from message length (0.2 factor, normalized)
            content_weight = (content_lengths.get(participant, 0) / 100) * 0.2
            
            scores[participant] = msg_weight + reply_weight + content_weight
        
        # Normalize to sum to 1.0
        total_score = sum(scores.values())
        if total_score == 0:
            # Fallback: equal weights
            equal_weight = 1.0 / len(participants)
            return {p: equal_weight for p in participants}
        
        return {p: score / total_score for p, score in scores.items()}