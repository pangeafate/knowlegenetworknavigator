"""
EmbeddingFactory for generating realistic test embedding and vector data.

Creates vector embeddings, search results, and vector models with proper
dimensions, realistic distributions, and semantic relationships for testing.
"""
import random
import math
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple, Dict, Any, Union

import numpy as np

from test.factories.base_factory import BaseFactory, RealisticDataGenerator
from test.factories.message_factory import MessageFactory
from test.factories.person_factory import PersonFactory
from src.infrastructure.databases.qdrant.vector_models import (
    MessageVector, PersonVector, ThreadVector, VectorRecord, VectorPayload
)
from src.infrastructure.embeddings.storage.search_models import SearchResult


class EmbeddingFactory(BaseFactory[List[float]]):
    """
    Factory for generating realistic embedding and vector test data.
    
    Creates embeddings with proper dimensions, realistic distributions,
    semantic relationships, and consistent mathematical properties.
    """
    
    DEFAULT_DIMENSIONS = 768  # LaBSE embedding dimensions
    
    # Domain-specific vocabulary for semantic coherence
    DOMAIN_VOCABULARIES = {
        "technology": [
            "programming", "software", "development", "coding", "algorithm",
            "database", "API", "framework", "library", "debugging", "testing",
            "deployment", "infrastructure", "cloud", "machine learning", "AI"
        ],
        "biology": [
            "cell", "DNA", "protein", "enzyme", "genetic", "organism",
            "evolution", "species", "ecosystem", "photosynthesis", "metabolism",
            "chromosome", "mutation", "adaptation", "biodiversity"
        ],
        "business": [
            "strategy", "market", "revenue", "profit", "customer", "sales",
            "marketing", "finance", "investment", "growth", "competition",
            "analysis", "management", "leadership", "innovation"
        ]
    }
    
    @classmethod
    def create(cls, dimensions: int = DEFAULT_DIMENSIONS) -> List[float]:
        """
        Create a single embedding vector with realistic distribution.
        
        Args:
            dimensions: Vector dimensions (default: 768 for LaBSE)
            
        Returns:
            Normalized embedding vector
        """
        return cls.create_normalized_vector(dimensions)
    
    @classmethod
    def create_normalized_vector(cls, dimensions: int = DEFAULT_DIMENSIONS) -> List[float]:
        """
        Create a normalized vector with realistic distribution.
        
        Args:
            dimensions: Vector dimensions
            
        Returns:
            L2-normalized vector
        """
        # Generate vector with normal distribution (realistic for embeddings)
        vector = np.random.normal(0, 0.3, dimensions).astype(float)
        
        # Normalize to unit length
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
        
        return vector.tolist()
    
    @classmethod
    def create_similar_vectors(cls,
                             base_vector: List[float],
                             count: int,
                             similarity_range: Tuple[float, float] = (0.7, 0.9)) -> List[List[float]]:
        """
        Create vectors similar to a base vector within a specified range.
        
        Args:
            base_vector: Reference vector for similarity
            count: Number of similar vectors to generate
            similarity_range: Tuple of (min_similarity, max_similarity)
            
        Returns:
            List of vectors similar to the base vector
        """
        base_array = np.array(base_vector)
        similar_vectors = []
        
        for _ in range(count):
            # Generate target similarity
            target_similarity = random.uniform(*similarity_range)
            
            # Create a random vector
            random_vector = np.random.normal(0, 0.3, len(base_vector))
            random_vector = random_vector / np.linalg.norm(random_vector)
            
            # Interpolate to achieve target similarity
            # Using the formula: v_similar = α * v_base + β * v_random
            # where cosine similarity = α
            alpha = target_similarity
            beta = math.sqrt(1 - alpha**2)
            
            similar_vector = alpha * base_array + beta * random_vector
            similar_vector = similar_vector / np.linalg.norm(similar_vector)
            
            similar_vectors.append(similar_vector.tolist())
        
        return similar_vectors
    
    @classmethod
    def create_embeddings_with_noise(cls,
                                   base_vector: List[float],
                                   count: int,
                                   noise_level: float = 0.1) -> List[List[float]]:
        """
        Create vectors by adding controlled noise to a base vector.
        
        Args:
            base_vector: Reference vector
            count: Number of noisy vectors to generate
            noise_level: Amount of noise to add (0.0 to 1.0)
            
        Returns:
            List of vectors with controlled noise
        """
        base_array = np.array(base_vector)
        noisy_vectors = []
        
        for _ in range(count):
            # Add Gaussian noise
            noise = np.random.normal(0, noise_level, len(base_vector))
            noisy_vector = base_array + noise
            
            # Normalize
            noisy_vector = noisy_vector / np.linalg.norm(noisy_vector)
            noisy_vectors.append(noisy_vector.tolist())
        
        return noisy_vectors
    
    @classmethod
    def create_message_vector(cls,
                            message_id: Optional[str] = None,
                            content: Optional[str] = None,
                            author: Optional[str] = None,
                            timestamp: Optional[datetime] = None,
                            thread_id: Optional[str] = None,
                            semantic_content: Optional[str] = None) -> MessageVector:
        """
        Create a MessageVector with semantic embedding.
        
        Args:
            message_id: Message ID (generated if not provided)
            content: Message content (generated if not provided)
            author: Message author (generated if not provided)
            timestamp: Message timestamp (generated if not provided)
            thread_id: Thread ID (generated if not provided)
            semantic_content: Content type for semantic embedding
            
        Returns:
            MessageVector with realistic embedding
        """
        # Generate basic message data
        if message_id is None:
            message_id = cls._generate_id("msg")
        if content is None:
            content_type = semantic_content or "general"
            content = RealisticDataGenerator.realistic_message_content(content_type)
        if author is None:
            author = RealisticDataGenerator.realistic_username()
        if timestamp is None:
            timestamp = cls._random_timestamp()
        if thread_id is None:
            thread_id = cls._generate_id("thread")
        
        # Generate semantic embedding based on content
        embedding = cls._generate_content_embedding(content, semantic_content)
        
        return MessageVector(
            message_id=message_id,
            author=author,
            content=content,
            timestamp=timestamp,
            thread_id=thread_id,
            vector_embedding=embedding
        )
    
    @classmethod
    def create_person_vector(cls,
                           person_id: Optional[str] = None,
                           name: Optional[str] = None,
                           message_count: Optional[int] = None,
                           expertise_areas: Optional[List[str]] = None) -> PersonVector:
        """
        Create a PersonVector with expertise-based embedding.
        
        Args:
            person_id: Person ID (generated if not provided)
            name: Person name (generated if not provided)
            message_count: Number of messages (generated if not provided)
            expertise_areas: Areas of expertise (generated if not provided)
            
        Returns:
            PersonVector with expertise-based embedding
        """
        if person_id is None:
            person_id = cls._generate_id("person")
        if name is None:
            name = RealisticDataGenerator.realistic_username()
        if message_count is None:
            message_count = random.randint(10, 500)
        if expertise_areas is None:
            expertise_areas = cls._generate_expertise_areas()
        
        # Generate embedding based on expertise
        embedding = cls._generate_expertise_embedding(expertise_areas)
        
        return PersonVector(
            person_id=person_id,
            name=name,
            message_count=message_count,
            expertise_areas=expertise_areas,
            vector_embedding=embedding
        )
    
    @classmethod
    def create_thread_vector(cls,
                           thread_id: Optional[str] = None,
                           participants: Optional[List[str]] = None,
                           message_count: Optional[int] = None,
                           topic_summary: Optional[str] = None) -> ThreadVector:
        """
        Create a ThreadVector with topic-based embedding.
        
        Args:
            thread_id: Thread ID (generated if not provided)
            participants: List of participants (generated if not provided)
            message_count: Number of messages (generated if not provided)
            topic_summary: Topic summary (generated if not provided)
            
        Returns:
            ThreadVector with topic-based embedding
        """
        if thread_id is None:
            thread_id = cls._generate_id("thread")
        if participants is None:
            participant_count = random.randint(2, 8)
            participants = [
                RealisticDataGenerator.realistic_username()
                for _ in range(participant_count)
            ]
        if message_count is None:
            message_count = random.randint(5, 100)
        if topic_summary is None:
            topics = ["Python development", "Machine learning discussion", 
                     "Project planning", "Code review", "Technical debate",
                     "Learning resources", "Best practices", "Problem solving"]
            topic_summary = random.choice(topics)
        
        # Generate embedding based on topic
        embedding = cls._generate_topic_embedding(topic_summary)
        
        return ThreadVector(
            thread_id=thread_id,
            participants=participants,
            message_count=message_count,
            topic_summary=topic_summary,
            vector_embedding=embedding
        )
    
    @classmethod
    def create_search_result(cls,
                           result_id: Optional[str] = None,
                           score: Optional[float] = None,
                           payload: Optional[Dict[str, Any]] = None) -> SearchResult:
        """
        Create a SearchResult with realistic score and payload.
        
        Args:
            result_id: Result ID (generated if not provided)
            score: Similarity score (generated if not provided)
            payload: Result payload (generated if not provided)
            
        Returns:
            SearchResult with realistic data
        """
        if result_id is None:
            result_id = cls._generate_id("result")
        if score is None:
            # Generate realistic score distribution (higher scores more rare)
            score = random.betavariate(2, 5)  # Skewed toward lower values
        if payload is None:
            payload = {
                "content": RealisticDataGenerator.realistic_message_content(),
                "author": RealisticDataGenerator.realistic_username(),
                "timestamp": cls._random_timestamp().isoformat(),
                "message_type": "user"
            }
        
        return SearchResult(
            id=result_id,
            score=score,
            payload=payload
        )
    
    @classmethod
    def create_batch_message_vectors(cls, count: int) -> List[MessageVector]:
        """Create a batch of message vectors with variety."""
        return [cls.create_message_vector() for _ in range(count)]
    
    @classmethod
    def create_conversation_embeddings(cls,
                                     thread_id: str,
                                     message_count: int) -> List[MessageVector]:
        """
        Create embeddings for a coherent conversation.
        
        Args:
            thread_id: Thread identifier
            message_count: Number of messages in conversation
            
        Returns:
            List of MessageVectors with semantic coherence
        """
        # Choose a conversation topic for coherence
        topics = ["python_programming", "machine_learning", "web_development", "data_science"]
        topic = random.choice(topics)
        
        # Generate base embedding for the topic
        base_embedding = cls._generate_topic_embedding(topic)
        
        # Create participants
        participant_count = random.randint(2, 5)
        participants = [
            RealisticDataGenerator.realistic_username()
            for _ in range(participant_count)
        ]
        
        messages = []
        current_time = datetime.now(timezone.utc) - timedelta(hours=2)
        
        for i in range(message_count):
            # Generate coherent content
            content = cls._generate_topic_content(topic, i)
            author = random.choice(participants)
            
            # Create similar embedding (conversation coherence)
            if i == 0:
                embedding = base_embedding
            else:
                # Make embedding similar to base with some variation
                similar_embeddings = cls.create_similar_vectors(
                    base_embedding, 1, (0.6, 0.9)
                )
                embedding = similar_embeddings[0]
            
            # Realistic time progression
            time_gap = RealisticDataGenerator.conversation_gap()
            current_time += time_gap
            
            message = MessageVector(
                message_id=cls._generate_id("msg"),
                author=author,
                content=content,
                timestamp=current_time,
                thread_id=thread_id,
                vector_embedding=embedding
            )
            messages.append(message)
        
        return messages
    
    @classmethod
    def create_expertise_embeddings(cls,
                                  expertise_area: str,
                                  count: int) -> List[PersonVector]:
        """
        Create person vectors with expertise in a specific area.
        
        Args:
            expertise_area: Area of expertise
            count: Number of expert persons to create
            
        Returns:
            List of PersonVectors with related expertise
        """
        # Generate base embedding for the expertise area
        base_embedding = cls._generate_expertise_embedding([expertise_area])
        
        experts = []
        for _ in range(count):
            # Generate related expertise areas
            related_areas = cls._generate_related_expertise(expertise_area)
            
            # Create similar embedding
            similar_embeddings = cls.create_similar_vectors(
                base_embedding, 1, (0.7, 0.95)
            )
            
            person = PersonVector(
                person_id=cls._generate_id("person"),
                name=RealisticDataGenerator.realistic_username(),
                message_count=random.randint(50, 300),
                expertise_areas=related_areas,
                vector_embedding=similar_embeddings[0]
            )
            experts.append(person)
        
        return experts
    
    @classmethod
    def create_search_results_ranking(cls,
                                    query_embedding: List[float],
                                    count: int) -> List[SearchResult]:
        """
        Create ranked search results for a query embedding.
        
        Args:
            query_embedding: Query vector for similarity calculation
            count: Number of results to generate
            
        Returns:
            List of SearchResults ranked by similarity score
        """
        query_array = np.array(query_embedding)
        results = []
        
        for _ in range(count):
            # Generate a candidate embedding
            candidate_embedding = cls.create_normalized_vector(len(query_embedding))
            candidate_array = np.array(candidate_embedding)
            
            # Calculate cosine similarity
            score = float(np.dot(query_array, candidate_array))
            
            # Create result with realistic payload
            result = cls.create_search_result(score=abs(score))  # Ensure positive
            results.append(result)
        
        # Sort by score (descending)
        results.sort(key=lambda r: r.score, reverse=True)
        
        return results
    
    @classmethod
    def create_vector_clusters(cls,
                             cluster_count: int,
                             vectors_per_cluster: int,
                             dimensions: int = DEFAULT_DIMENSIONS) -> List[List[List[float]]]:
        """
        Create clusters of similar vectors.
        
        Args:
            cluster_count: Number of clusters
            vectors_per_cluster: Vectors per cluster
            dimensions: Vector dimensions
            
        Returns:
            List of clusters, each containing a list of vectors
        """
        clusters = []
        
        for _ in range(cluster_count):
            # Generate cluster center
            center = cls.create_normalized_vector(dimensions)
            
            # Generate vectors around the center
            cluster_vectors = cls.create_similar_vectors(
                center, vectors_per_cluster, (0.8, 0.95)
            )
            clusters.append(cluster_vectors)
        
        return clusters
    
    @classmethod
    def create_semantic_progression(cls,
                                  start_concept: str,
                                  end_concept: str,
                                  steps: int) -> List[List[float]]:
        """
        Create vectors representing semantic progression between concepts.
        
        Args:
            start_concept: Starting concept
            end_concept: Ending concept  
            steps: Number of interpolation steps
            
        Returns:
            List of vectors representing semantic progression
        """
        # Generate embeddings for start and end concepts
        start_embedding = cls._generate_concept_embedding(start_concept)
        end_embedding = cls._generate_concept_embedding(end_concept)
        
        start_array = np.array(start_embedding)
        end_array = np.array(end_embedding)
        
        progression = []
        for i in range(steps):
            # Linear interpolation with some noise
            alpha = i / (steps - 1) if steps > 1 else 0
            interpolated = (1 - alpha) * start_array + alpha * end_array
            
            # Add small amount of noise
            noise = np.random.normal(0, 0.05, len(interpolated))
            interpolated += noise
            
            # Normalize
            interpolated = interpolated / np.linalg.norm(interpolated)
            progression.append(interpolated.tolist())
        
        return progression
    
    @classmethod
    def create_multilingual_embeddings(cls,
                                     languages: List[str],
                                     concepts: List[str],
                                     vectors_per_combination: int = 1) -> List[MessageVector]:
        """
        Create multilingual embeddings for cross-language concepts.
        
        Args:
            languages: List of language codes
            concepts: List of concepts to translate
            vectors_per_combination: Vectors per language-concept pair
            
        Returns:
            List of MessageVectors with multilingual content
        """
        multilingual_vectors = []
        
        # Simple concept translations (for demonstration)
        translations = {
            ("en", "greeting"): ["hello", "hi", "hey"],
            ("es", "greeting"): ["hola", "buenos días"],
            ("fr", "greeting"): ["bonjour", "salut"],
            ("en", "question"): ["what is", "how do", "can you"],
            ("es", "question"): ["qué es", "cómo", "puedes"],
            ("fr", "question"): ["qu'est-ce que", "comment", "pouvez-vous"],
            ("en", "thanks"): ["thank you", "thanks", "appreciate"],
            ("es", "thanks"): ["gracias", "muchas gracias"],
            ("fr", "thanks"): ["merci", "merci beaucoup"]
        }
        
        for language in languages:
            for concept in concepts:
                # Get translations or use default
                phrases = translations.get((language, concept), [concept])
                
                for _ in range(vectors_per_combination):
                    phrase = random.choice(phrases)
                    content = f"{phrase} - example content in {language}"
                    
                    # Generate concept-based embedding (cross-language similarity)
                    base_embedding = cls._generate_concept_embedding(concept)
                    
                    # Add language-specific variation
                    lang_variation = cls.create_embeddings_with_noise(
                        base_embedding, 1, noise_level=0.1
                    )[0]
                    
                    vector = MessageVector(
                        message_id=cls._generate_id("msg"),
                        author=f"user_{language}",
                        content=content,
                        timestamp=cls._random_timestamp(),
                        thread_id=cls._generate_id("thread"),
                        vector_embedding=lang_variation
                    )
                    multilingual_vectors.append(vector)
        
        return multilingual_vectors
    
    @classmethod
    def create_realistic_embedding_batch(cls, count: int) -> List[List[float]]:
        """Create a batch of embeddings with realistic statistical properties."""
        return [cls.create_normalized_vector() for _ in range(count)]
    
    @classmethod
    def create_domain_embeddings(cls, domain: str, count: int) -> List[List[float]]:
        """Create embeddings specific to a domain with similar characteristics."""
        base_embedding = cls._generate_domain_embedding(domain)
        return cls.create_similar_vectors(base_embedding, count, (0.5, 0.8))
    
    @classmethod
    def create_temporal_embeddings(cls,
                                 time_span_days: int,
                                 vectors_per_day: int) -> List[MessageVector]:
        """Create embeddings with temporal patterns."""
        vectors = []
        start_date = datetime.now(timezone.utc) - timedelta(days=time_span_days)
        
        for day in range(time_span_days):
            current_date = start_date + timedelta(days=day)
            
            # Generate daily topic for coherence
            daily_topic = f"topic_day_{day % 7}"  # Weekly cycle
            daily_base_embedding = cls._generate_topic_embedding(daily_topic)
            
            for _ in range(vectors_per_day):
                # Time within the day
                hour = random.randint(0, 23)
                minute = random.randint(0, 59)
                timestamp = current_date.replace(hour=hour, minute=minute)
                
                # Similar embedding for same day
                similar_embeddings = cls.create_similar_vectors(
                    daily_base_embedding, 1, (0.6, 0.85)
                )
                
                vector = MessageVector(
                    message_id=cls._generate_id("msg"),
                    author=RealisticDataGenerator.realistic_username(),
                    content=RealisticDataGenerator.realistic_message_content(),
                    timestamp=timestamp,
                    thread_id=cls._generate_id("thread"),
                    vector_embedding=similar_embeddings[0]
                )
                vectors.append(vector)
        
        return vectors
    
    # Helper methods for semantic embedding generation
    
    @classmethod
    def _generate_content_embedding(cls, content: str, content_type: Optional[str] = None) -> List[float]:
        """Generate embedding based on content characteristics."""
        # Simple hash-based embedding generation for consistency
        content_hash = hash(content.lower())
        random.seed(content_hash)
        
        if content_type == "technical":
            # Technical content has different characteristics
            base = cls.create_normalized_vector()
            # Adjust certain dimensions for technical content
            technical_adjustment = [random.uniform(-0.1, 0.1) for _ in range(len(base))]
            adjusted = np.array(base) + np.array(technical_adjustment)
            return (adjusted / np.linalg.norm(adjusted)).tolist()
        else:
            return cls.create_normalized_vector()
    
    @classmethod
    def _generate_expertise_embedding(cls, expertise_areas: List[str]) -> List[float]:
        """Generate embedding based on expertise areas."""
        # Combine embeddings for multiple expertise areas
        if not expertise_areas:
            return cls.create_normalized_vector()
        
        combined_embedding = np.zeros(cls.DEFAULT_DIMENSIONS)
        for area in expertise_areas:
            area_embedding = cls._generate_domain_embedding(area)
            combined_embedding += np.array(area_embedding)
        
        # Normalize
        combined_embedding = combined_embedding / np.linalg.norm(combined_embedding)
        return combined_embedding.tolist()
    
    @classmethod
    def _generate_topic_embedding(cls, topic: str) -> List[float]:
        """Generate embedding for a specific topic."""
        topic_hash = hash(topic.lower())
        random.seed(topic_hash)
        embedding = cls.create_normalized_vector()
        random.seed()  # Reset seed
        return embedding
    
    @classmethod
    def _generate_domain_embedding(cls, domain: str) -> List[float]:
        """Generate embedding for a domain."""
        domain_hash = hash(domain.lower())
        random.seed(domain_hash)
        embedding = cls.create_normalized_vector()
        random.seed()  # Reset seed
        return embedding
    
    @classmethod
    def _generate_concept_embedding(cls, concept: str) -> List[float]:
        """Generate embedding for a concept."""
        concept_hash = hash(concept.lower())
        random.seed(concept_hash)
        embedding = cls.create_normalized_vector()
        random.seed()  # Reset seed
        return embedding
    
    @classmethod
    def _generate_expertise_areas(cls) -> List[str]:
        """Generate random expertise areas."""
        all_areas = []
        for domain_areas in cls.DOMAIN_VOCABULARIES.values():
            all_areas.extend(domain_areas)
        
        count = random.randint(1, 5)
        return random.sample(all_areas, min(count, len(all_areas)))
    
    @classmethod
    def _generate_related_expertise(cls, base_expertise: str) -> List[str]:
        """Generate expertise areas related to a base expertise."""
        # Find the domain of the base expertise
        related_domain = None
        for domain, areas in cls.DOMAIN_VOCABULARIES.items():
            if base_expertise.lower() in [area.lower() for area in areas]:
                related_domain = domain
                break
        
        if related_domain:
            # Select from the same domain
            domain_areas = cls.DOMAIN_VOCABULARIES[related_domain]
            count = random.randint(2, 4)
            selected = random.sample(domain_areas, min(count, len(domain_areas)))
            if base_expertise not in selected:
                selected[0] = base_expertise
            return selected
        else:
            # Fallback to base expertise
            return [base_expertise]
    
    @classmethod
    def _generate_topic_content(cls, topic: str, message_index: int) -> str:
        """Generate content related to a topic."""
        topic_patterns = {
            "python_programming": [
                "I'm having trouble with Python decorators",
                "What's the best way to handle exceptions?",
                "Anyone familiar with asyncio?",
                "Great library for data processing",
                "Django vs Flask for web development",
                "Python performance optimization tips"
            ],
            "machine_learning": [
                "Working on a neural network model",
                "Best practices for data preprocessing?",
                "TensorFlow vs PyTorch comparison",
                "Overfitting issues with my model",
                "Feature selection techniques",
                "Cross-validation strategies"
            ],
            "web_development": [
                "React component optimization",
                "CSS Grid vs Flexbox",
                "API design best practices",
                "JavaScript framework selection",
                "Responsive design challenges",
                "Web performance metrics"
            ],
            "data_science": [
                "Data visualization with matplotlib",
                "Pandas data manipulation tips",
                "Statistical analysis methods",
                "ETL pipeline design",
                "A/B testing strategies",
                "Data quality assessment"
            ]
        }
        
        patterns = topic_patterns.get(topic, ["General discussion topic"])
        base_content = random.choice(patterns)
        
        # Add some variation based on message index
        if message_index > 0:
            connectors = ["Also, ", "Additionally, ", "Furthermore, ", "Moreover, "]
            if random.random() < 0.3:  # 30% chance of connection
                base_content = random.choice(connectors) + base_content.lower()
        
        return base_content