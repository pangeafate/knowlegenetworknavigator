"""
Stage management module for migration operations.

Handles stage lifecycle management, stage transitions, and progress calculations.
"""
from typing import List, Dict, Optional, Any
import logging

logger = logging.getLogger(__name__)


class StageManager:
    """Stage management component for migration operations."""
    
    def __init__(self):
        """Initialize stage manager with default state."""
        self.stages: Dict[str, Dict[str, Any]] = {}
        self.current_stage: Optional[str] = None
    
    def initialize_stages(self, stages: List[str]) -> None:
        """Initialize multi-stage progress tracking."""
        self.stages = {stage: {"completed": False, "progress": 0} for stage in stages}
    
    def start_stage(self, stage_name: str) -> None:
        """Mark stage as started."""
        if stage_name in self.stages:
            self.current_stage = stage_name
        else:
            logger.warning(f"Attempted to start unknown stage: {stage_name}")
    
    def complete_stage(self, stage_name: str) -> None:
        """Mark stage as completed."""
        if stage_name in self.stages:
            self.stages[stage_name]["completed"] = True
            self.stages[stage_name]["progress"] = 100
    
    def update_stage_progress(self, stage_name: str, current: int, total: int) -> None:
        """Update progress for specific stage."""
        if stage_name in self.stages:
            progress = (current / total * 100) if total > 0 else 0
            self.stages[stage_name]["progress"] = progress
    
    def get_stage_percentage(self) -> float:
        """Get percentage of completed stages."""
        if not self.stages:
            return 100.0
        completed_stages = sum(1 for stage in self.stages.values() if stage["completed"])
        return (completed_stages / len(self.stages)) * 100.0
    
    def get_overall_percentage(self) -> float:
        """Get overall progress percentage across all stages."""
        if not self.stages:
            return 100.0
        
        total_progress = sum(stage["progress"] for stage in self.stages.values())
        return total_progress / len(self.stages)
    
    def get_current_stage_info(self) -> Optional[Dict[str, Any]]:
        """Get information about the current active stage."""
        if not self.current_stage or self.current_stage not in self.stages:
            return None
        
        stage_info = self.stages[self.current_stage].copy()
        stage_info["name"] = self.current_stage
        return stage_info
    
    def get_stage_info(self, stage_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific stage."""
        return self.stages[stage_name].copy() if stage_name in self.stages else None
    
    def get_all_stages_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all stages."""
        return {name: stage.copy() for name, stage in self.stages.items()}
    
    def get_completed_stages(self) -> List[str]:
        """Get list of completed stage names."""
        return [name for name, stage in self.stages.items() if stage["completed"]]
    
    def get_remaining_stages(self) -> List[str]:
        """Get list of remaining (incomplete) stage names."""
        return [name for name, stage in self.stages.items() if not stage["completed"]]
    
    def is_stage_completed(self, stage_name: str) -> bool:
        """Check if a specific stage is completed."""
        return self.stages.get(stage_name, {}).get("completed", False)
    
    def get_total_stages(self) -> int:
        """Get total number of stages."""
        return len(self.stages)
    
    def reset_stages(self) -> None:
        """Reset all stages to initial state."""
        for stage in self.stages.values():
            stage["completed"] = False
            stage["progress"] = 0
        self.current_stage = None