"""
User journey builder for complex user journey test scenarios.

Provides builders for creating realistic user journeys with proper timing,
workflow patterns, and success/failure branch scenarios.
"""
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Tuple


@dataclass
class UserJourneyResult:
    """Result of building a user journey."""
    stages: List[str]
    user_type: str
    stage_timestamps: Dict[str, datetime]
    success_paths: List[List[str]]
    failure_points: List[str]
    shortcuts_used: List[str] = field(default_factory=list)
    advanced_features: List[str] = field(default_factory=list)
    
    def get_stage_timestamp(self, stage: str) -> datetime:
        return self.stage_timestamps.get(stage, datetime.now(timezone.utc))
    
    def get_stage_durations(self) -> List[timedelta]:
        sorted_stages = sorted(self.stage_timestamps.items(), key=lambda x: x[1])
        durations = []
        for i in range(1, len(sorted_stages)):
            duration = sorted_stages[i][1] - sorted_stages[i-1][1]
            durations.append(duration)
        return durations
    
    def get_total_duration(self) -> timedelta:
        if not self.stage_timestamps:
            return timedelta()
        earliest = min(self.stage_timestamps.values())
        latest = max(self.stage_timestamps.values())
        return latest - earliest


class UserJourneyBuilder:
    """Builder for user journey scenarios."""
    
    def __init__(self):
        self._user_type = "general"
        self._journey_stages = ["start", "end"]
        self._has_realistic_timing = False
        self._has_branches = False
        self._workflow_pattern = None
        self._has_shortcuts = False
        self._has_advanced_features = False
    
    def with_user_type(self, user_type: str) -> 'UserJourneyBuilder':
        self._user_type = user_type
        return self
    
    def with_journey_stages(self, stages: List[str]) -> 'UserJourneyBuilder':
        self._journey_stages = stages
        return self
    
    def with_realistic_timing(self) -> 'UserJourneyBuilder':
        self._has_realistic_timing = True
        return self
    
    def with_success_failure_branches(self) -> 'UserJourneyBuilder':
        self._has_branches = True
        return self
    
    def with_workflow_pattern(self, pattern: str) -> 'UserJourneyBuilder':
        self._workflow_pattern = pattern
        return self
    
    def with_shortcuts_and_optimizations(self) -> 'UserJourneyBuilder':
        self._has_shortcuts = True
        return self
    
    def with_advanced_features(self) -> 'UserJourneyBuilder':
        self._has_advanced_features = True
        return self
    
    def build(self) -> UserJourneyResult:
        # Create stage timestamps
        stage_timestamps = self._create_stage_timestamps()
        
        # Create success/failure paths
        success_paths, failure_points = self._create_paths()
        
        # Create shortcuts and advanced features
        shortcuts = []
        advanced_features = []
        
        if self._has_shortcuts:
            shortcuts = self._create_shortcuts()
        
        if self._has_advanced_features:
            advanced_features = self._create_advanced_features()
        
        return UserJourneyResult(
            stages=self._journey_stages,
            user_type=self._user_type,
            stage_timestamps=stage_timestamps,
            success_paths=success_paths,
            failure_points=failure_points,
            shortcuts_used=shortcuts,
            advanced_features=advanced_features
        )
    
    def _create_stage_timestamps(self) -> Dict[str, datetime]:
        timestamps = {}
        current_time = datetime.now(timezone.utc)
        
        for i, stage in enumerate(self._journey_stages):
            if self._user_type == "power_user":
                # Power users are faster
                time_increment = timedelta(minutes=random.randint(5, 30))
            elif self._user_type == "new_developer":
                # New users take longer
                time_increment = timedelta(hours=random.randint(1, 24))
            else:
                time_increment = timedelta(hours=random.randint(1, 8))
            
            current_time += time_increment
            timestamps[stage] = current_time
        
        return timestamps
    
    def _create_paths(self) -> Tuple[List[List[str]], List[str]]:
        success_paths = []
        failure_points = []
        
        if self._has_branches:
            # Create main success path
            success_paths.append(self._journey_stages.copy())
            
            # Create alternative success path
            if len(self._journey_stages) > 2:
                alt_path = self._journey_stages[:2] + ["alternative"] + self._journey_stages[2:]
                success_paths.append(alt_path)
            
            # Create failure points
            for i, stage in enumerate(self._journey_stages[1:-1], 1):
                if random.random() < 0.3:  # 30% chance of failure point
                    failure_points.append(f"{stage}_failure")
        
        return success_paths, failure_points
    
    def _create_shortcuts(self) -> List[str]:
        shortcuts = [
            "keyboard_shortcut_usage",
            "bulk_operations",
            "template_usage",
            "automation_features",
            "advanced_search"
        ]
        
        # Power users use more shortcuts
        if self._user_type == "power_user":
            return random.sample(shortcuts, random.randint(3, len(shortcuts)))
        else:
            return random.sample(shortcuts, random.randint(1, 3))
    
    def _create_advanced_features(self) -> List[str]:
        features = [
            "custom_configurations",
            "api_integrations", 
            "advanced_analytics",
            "batch_processing",
            "custom_scripts"
        ]
        
        if self._user_type == "power_user":
            return random.sample(features, random.randint(2, len(features)))
        else:
            return random.sample(features, random.randint(0, 2))