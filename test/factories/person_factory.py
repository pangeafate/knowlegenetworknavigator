"""
PersonFactory for generating realistic test person data.

Creates Person domain entities with realistic names, activity patterns,
temporal consistency, and diverse characteristics for comprehensive testing.
"""
import random
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple, Dict, Any

from test.factories.base_factory import BaseFactory, RealisticDataGenerator, ConstraintManager
from src.domain.entities.person import Person


class PersonFactory(BaseFactory[Person]):
    """
    Factory for generating realistic Person test data.
    
    Creates Person entities with realistic names, user IDs, activity patterns,
    and temporal consistency for testing scenarios.
    """
    
    # Name patterns for different types of users
    TECH_NAME_PATTERNS = [
        "{first_name}Dev", "Code{first_name}", "{first_name}Engineer",
        "Admin{first_name}", "{first_name}Tech", "API{first_name}",
        "{first_name}.{word}", "dev_{first_name}", "tech{number}"
    ]
    
    CASUAL_NAME_PATTERNS = [
        "{first_name} {last_name}", "{first_name}", "{nickname}",
        "{first_name}_{year}", "{first_name}{number}", "@{first_name}"
    ]
    
    @classmethod
    def create(cls,
               name: Optional[str] = None,
               user_id: Optional[str] = None,
               first_seen: Optional[datetime] = None,
               last_seen: Optional[datetime] = None,
               message_count: Optional[int] = None,
               activity_duration: Optional[timedelta] = None,
               activity_period: Optional[Tuple[datetime, datetime]] = None) -> Person:
        """
        Create a single Person with realistic data.
        
        Args:
            name: Person name (generated if not provided)
            user_id: User ID (generated if not provided)
            first_seen: First activity timestamp (generated if not provided)
            last_seen: Last activity timestamp (generated if not provided)
            message_count: Number of messages (generated if not provided)
            activity_duration: Duration of activity (used to set last_seen)
            activity_period: Tuple of (start, end) for activity period
            
        Returns:
            Person entity with realistic data and consistent timeline
        """
        # Generate name
        if name is None:
            name = cls._generate_realistic_name()
        
        # Generate user ID (based on name for consistency)
        if user_id is None:
            user_id = cls._generate_user_id_from_name(name)
        
        # Generate temporal data with consistency
        if activity_period:
            period_start, period_end = activity_period
            if first_seen is None:
                first_seen = cls._random_timestamp(period_start, period_end)
            if last_seen is None:
                if activity_duration:
                    last_seen = first_seen + activity_duration
                else:
                    last_seen = cls._random_timestamp(first_seen, period_end)
        else:
            if first_seen is None:
                # Default to activity starting 1-365 days ago
                days_ago = random.randint(1, 365)
                first_seen = datetime.now(timezone.utc) - timedelta(days=days_ago)
            
            if last_seen is None:
                if activity_duration:
                    last_seen = first_seen + activity_duration
                else:
                    # Last seen between first_seen and now
                    max_last_seen = datetime.now(timezone.utc)
                    last_seen = cls._random_timestamp(first_seen, max_last_seen)
        
        # Generate message count based on activity duration and pattern
        if message_count is None:
            duration_days = (last_seen - first_seen).days
            message_count = cls._generate_realistic_message_count(duration_days)
        
        return Person(
            name=name,
            user_id=user_id,
            first_seen=first_seen,
            last_seen=last_seen,
            message_count=message_count
        )
    
    @classmethod
    def create_batch(cls,
                     count: int,
                     activity_period: Optional[Tuple[datetime, datetime]] = None,
                     **kwargs) -> List[Person]:
        """
        Create a batch of persons with variety in characteristics.
        
        Args:
            count: Number of persons to create
            activity_period: Optional shared activity period
            **kwargs: Additional arguments passed to create()
            
        Returns:
            List of Person entities with realistic variety
        """
        persons = []
        
        for _ in range(count):
            person = cls.create(activity_period=activity_period, **kwargs)
            persons.append(person)
        
        # Ensure uniqueness of user_ids
        used_user_ids = set()
        for person in persons:
            original_id = person.user_id
            counter = 1
            while person.user_id in used_user_ids:
                person = Person(
                    name=person.name,
                    user_id=f"{original_id}_{counter}",
                    first_seen=person.first_seen,
                    last_seen=person.last_seen,
                    message_count=person.message_count
                )
                counter += 1
            used_user_ids.add(person.user_id)
        
        return persons
    
    @classmethod
    def create_active_users(cls, count: int) -> List[Person]:
        """
        Create persons who have been active recently.
        
        Args:
            count: Number of active users to create
            
        Returns:
            List of recently active persons
        """
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=30)
        now = datetime.now(timezone.utc)
        
        persons = []
        for _ in range(count):
            # Last seen within last 30 days
            last_seen = cls._random_timestamp(cutoff_date, now)
            
            # First seen could be much earlier
            first_seen_start = last_seen - timedelta(days=random.randint(1, 180))
            first_seen = cls._random_timestamp(first_seen_start, last_seen)
            
            person = cls.create(
                first_seen=first_seen,
                last_seen=last_seen
            )
            persons.append(person)
        
        return persons
    
    @classmethod
    def create_with_activity_pattern(cls, count: int, pattern: str) -> List[Person]:
        """
        Create persons with specific activity patterns.
        
        Args:
            count: Number of persons to create
            pattern: Activity pattern ('heavy_user', 'occasional', 'new_user', 'lurker')
            
        Returns:
            List of persons with the specified activity pattern
        """
        persons = []
        
        for _ in range(count):
            if pattern == "heavy_user":
                # Active for months, many messages
                duration_days = random.randint(90, 365)
                first_seen = datetime.now(timezone.utc) - timedelta(days=duration_days)
                last_seen = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 7))
                message_count = random.randint(100, 1000)
                
            elif pattern == "occasional":
                # Sporadic activity, fewer messages
                duration_days = random.randint(30, 180)
                first_seen = datetime.now(timezone.utc) - timedelta(days=duration_days)
                last_seen = datetime.now(timezone.utc) - timedelta(days=random.randint(1, 30))
                message_count = random.randint(5, 50)
                
            elif pattern == "new_user":
                # Recently joined, few messages
                duration_days = random.randint(1, 14)
                first_seen = datetime.now(timezone.utc) - timedelta(days=duration_days)
                last_seen = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 3))
                message_count = random.randint(0, 20)
                
            elif pattern == "lurker":
                # Long-time member, very few messages
                duration_days = random.randint(180, 365)
                first_seen = datetime.now(timezone.utc) - timedelta(days=duration_days)
                last_seen = datetime.now(timezone.utc) - timedelta(days=random.randint(7, 60))
                message_count = random.randint(0, 10)
                
            else:  # default to balanced
                duration_days = random.randint(30, 180)
                first_seen = datetime.now(timezone.utc) - timedelta(days=duration_days)
                last_seen = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 14))
                message_count = random.randint(10, 100)
            
            person = cls.create(
                first_seen=first_seen,
                last_seen=last_seen,
                message_count=message_count
            )
            persons.append(person)
        
        return persons
    
    @classmethod
    def create_conversation_participants(cls,
                                       count: int,
                                       conversation_duration_days: int = 60) -> List[Person]:
        """
        Create persons who could realistically participate in conversations together.
        
        Args:
            count: Number of participants
            conversation_duration_days: Duration of the conversation period
            
        Returns:
            List of persons with overlapping activity periods
        """
        # Define the conversation period
        conversation_end = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 30))
        conversation_start = conversation_end - timedelta(days=conversation_duration_days)
        
        persons = []
        for _ in range(count):
            # Each person's activity should overlap with the conversation period
            person_start = cls._random_timestamp(
                conversation_start - timedelta(days=random.randint(0, 60)),
                conversation_end - timedelta(days=random.randint(1, 30))
            )
            person_end = cls._random_timestamp(
                max(person_start + timedelta(days=1), conversation_start),
                conversation_end + timedelta(days=random.randint(0, 30))
            )
            
            # Message count based on overlap with conversation period
            overlap_days = min(person_end, conversation_end) - max(person_start, conversation_start)
            overlap_days = max(overlap_days.days, 1)
            message_count = random.randint(1, overlap_days * 5)
            
            person = cls.create(
                first_seen=person_start,
                last_seen=person_end,
                message_count=message_count
            )
            persons.append(person)
        
        return persons
    
    @classmethod
    def create_with_expertise(cls, count: int, expertise_area: str) -> List[Person]:
        """
        Create persons with names suggesting expertise in a specific area.
        
        Args:
            count: Number of persons to create
            expertise_area: Area of expertise ('technology', 'design', 'business')
            
        Returns:
            List of persons with expertise-indicating names
        """
        persons = []
        
        for _ in range(count):
            if expertise_area == "technology":
                name = cls._generate_tech_oriented_name()
            elif expertise_area == "design":
                name = cls._generate_design_oriented_name()
            elif expertise_area == "business":
                name = cls._generate_business_oriented_name()
            else:
                name = cls._generate_realistic_name()
            
            person = cls.create(name=name)
            persons.append(person)
        
        return persons
    
    @classmethod
    def create_minimal_activity(cls) -> Person:
        """Create a person with minimal activity."""
        duration = timedelta(days=random.randint(1, 7))
        first_seen = datetime.now(timezone.utc) - duration
        last_seen = datetime.now(timezone.utc) - timedelta(hours=random.randint(1, 24))
        
        return cls.create(
            first_seen=first_seen,
            last_seen=last_seen,
            message_count=random.randint(0, 5)
        )
    
    @classmethod
    def create_high_activity(cls) -> Person:
        """Create a person with high activity."""
        duration = timedelta(days=random.randint(180, 365))
        first_seen = datetime.now(timezone.utc) - duration
        last_seen = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 7))
        
        return cls.create(
            first_seen=first_seen,
            last_seen=last_seen,
            message_count=random.randint(500, 2000)
        )
    
    @classmethod
    def create_inactive_user(cls) -> Person:
        """Create a person who has been inactive recently."""
        # Last seen more than 30 days ago
        last_seen = datetime.now(timezone.utc) - timedelta(days=random.randint(31, 365))
        first_seen = last_seen - timedelta(days=random.randint(30, 180))
        
        return cls.create(
            first_seen=first_seen,
            last_seen=last_seen,
            message_count=random.randint(10, 100)
        )
    
    @classmethod
    def create_group_with_dynamics(cls, size: int, group_type: str = "general") -> List[Person]:
        """
        Create a group of persons with realistic group dynamics.
        
        Args:
            size: Size of the group
            group_type: Type of group ('study_group', 'work_team', 'hobby_group')
            
        Returns:
            List of persons with realistic group interaction patterns
        """
        # Define group formation period
        if group_type == "study_group":
            formation_period = timedelta(days=7)  # Quick formation
            activity_duration = timedelta(days=120)  # Semester-like
        elif group_type == "work_team":
            formation_period = timedelta(days=30)  # Gradual formation
            activity_duration = timedelta(days=365)  # Long-term
        else:  # hobby_group
            formation_period = timedelta(days=14)
            activity_duration = timedelta(days=180)
        
        group_start = datetime.now(timezone.utc) - activity_duration
        formation_end = group_start + formation_period
        
        persons = []
        for i in range(size):
            # Stagger group member joining
            join_time = cls._random_timestamp(group_start, formation_end)
            
            # Most stay active until recently
            leave_time = datetime.now(timezone.utc) - timedelta(days=random.randint(0, 30))
            
            # Activity level based on group dynamics (some more active than others)
            if i < size * 0.2:  # 20% are very active
                message_count = random.randint(100, 300)
            elif i < size * 0.6:  # 40% are moderately active
                message_count = random.randint(30, 100)
            else:  # 40% are less active
                message_count = random.randint(5, 30)
            
            person = cls.create(
                first_seen=join_time,
                last_seen=leave_time,
                message_count=message_count
            )
            persons.append(person)
        
        return persons
    
    @classmethod
    def _generate_realistic_name(cls) -> str:
        """Generate a realistic person name."""
        pattern_choice = random.choice([
            "full_name",      # 40%
            "first_only",     # 30% 
            "nickname",       # 20%
            "username_style"  # 10%
        ])
        
        if pattern_choice == "full_name":
            first = cls._faker.first_name()
            last = cls._faker.last_name()
            return f"{first} {last}"
        elif pattern_choice == "first_only":
            return cls._faker.first_name()
        elif pattern_choice == "nickname":
            nicknames = [
                cls._faker.first_name() + "ie",
                cls._faker.first_name()[:4] + "y",
                cls._faker.word().capitalize(),
                "The" + cls._faker.word().capitalize()
            ]
            return random.choice(nicknames)
        else:  # username_style
            return RealisticDataGenerator.realistic_username()
    
    @classmethod
    def _generate_user_id_from_name(cls, name: str) -> str:
        """Generate a user ID that's consistent with the name."""
        # Clean up the name for user ID generation
        name_parts = name.lower().replace(" ", "_").split("_")
        base_name = name_parts[0]
        
        patterns = [
            base_name,
            base_name + str(random.randint(1, 999)),
            base_name + "_" + str(random.randint(1990, 2010)),
            base_name + "_" + cls._faker.word()[:4],
            base_name + "." + (name_parts[1] if len(name_parts) > 1 else cls._faker.word()[:4]),
            cls._generate_id("user").replace("user_", base_name + "_")
        ]
        
        return random.choice(patterns)[:30]  # Limit length
    
    @classmethod
    def _generate_tech_oriented_name(cls) -> str:
        """Generate name suggesting technical expertise."""
        first_name = cls._faker.first_name()
        pattern = random.choice(cls.TECH_NAME_PATTERNS)
        
        return pattern.format(
            first_name=first_name,
            word=cls._faker.word(),
            number=random.randint(1, 99)
        )
    
    @classmethod
    def _generate_design_oriented_name(cls) -> str:
        """Generate name suggesting design expertise."""
        first_name = cls._faker.first_name()
        design_terms = ["Design", "Creative", "Art", "Visual", "UX", "UI"]
        
        patterns = [
            f"{first_name}{random.choice(design_terms)}",
            f"Creative{first_name}",
            f"{first_name}.design",
            f"{first_name}_creative"
        ]
        
        return random.choice(patterns)
    
    @classmethod
    def _generate_business_oriented_name(cls) -> str:
        """Generate name suggesting business expertise."""
        first_name = cls._faker.first_name()
        business_terms = ["Biz", "Corp", "Exec", "Lead", "Manager", "Director"]
        
        patterns = [
            f"{first_name} {random.choice(business_terms)}",
            f"Biz{first_name}",
            f"{first_name}.biz",
            f"{first_name}_lead"
        ]
        
        return random.choice(patterns)
    
    @classmethod
    def _generate_realistic_message_count(cls, duration_days: int) -> int:
        """Generate realistic message count based on activity duration."""
        if duration_days <= 0:
            return 0
        
        # Base activity level
        daily_rates = {
            "inactive": (0, 0.1),
            "light": (0.1, 1),
            "moderate": (1, 5),
            "active": (5, 20),
            "heavy": (20, 50)
        }
        
        # Choose activity level with realistic weights
        activity_levels = ["inactive", "light", "moderate", "active", "heavy"]
        weights = [0.1, 0.3, 0.4, 0.15, 0.05]
        activity_level = cls._random_choice(activity_levels, weights)
        
        min_daily, max_daily = daily_rates[activity_level]
        daily_rate = random.uniform(min_daily, max_daily)
        
        base_count = int(duration_days * daily_rate)
        
        # Add some randomness
        variance = random.uniform(0.8, 1.2)
        final_count = int(base_count * variance)
        
        return max(0, final_count)