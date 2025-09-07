"""
Test suite for StageManager module.

Tests stage lifecycle management, stage transitions, stage-specific progress calculations,
and multi-stage operation coordination.
Following TDD approach with comprehensive coverage.
"""
import pytest
from typing import List, Dict

from src.application.utils.stage_manager import StageManager


class TestStageManager:
    """Test suite for StageManager class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.stage_manager = StageManager()
    
    def test_initialization_state(self):
        """Test StageManager initializes with correct default state."""
        assert self.stage_manager.stages == {}
        assert self.stage_manager.current_stage is None
        assert self.stage_manager.get_total_stages() == 0
    
    def test_initialize_stages_with_list(self):
        """Test stage initialization with list of stage names."""
        stages = ["validate", "import_persons", "import_messages", "create_relationships"]
        
        self.stage_manager.initialize_stages(stages)
        
        assert len(self.stage_manager.stages) == 4
        assert "validate" in self.stage_manager.stages
        assert "import_persons" in self.stage_manager.stages
        assert "import_messages" in self.stage_manager.stages
        assert "create_relationships" in self.stage_manager.stages
        
        # Check initial state
        for stage in stages:
            stage_info = self.stage_manager.stages[stage]
            assert stage_info["completed"] == False
            assert stage_info["progress"] == 0
    
    def test_initialize_stages_empty_list(self):
        """Test stage initialization with empty list."""
        self.stage_manager.initialize_stages([])
        
        assert self.stage_manager.stages == {}
        assert self.stage_manager.get_total_stages() == 0
    
    def test_start_stage_valid_stage(self):
        """Test starting a valid stage."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.start_stage("import")
        
        assert self.stage_manager.current_stage == "import"
    
    def test_start_stage_invalid_stage(self):
        """Test starting an invalid stage (not in initialized stages)."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        # Should handle gracefully - either raise exception or ignore
        self.stage_manager.start_stage("nonexistent")
        # Current stage should remain None or unchanged
        # Implementation will determine exact behavior
    
    def test_complete_stage_valid_stage(self):
        """Test completing a valid stage."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.complete_stage("validate")
        
        stage_info = self.stage_manager.stages["validate"]
        assert stage_info["completed"] == True
        assert stage_info["progress"] == 100
    
    def test_complete_stage_invalid_stage(self):
        """Test completing an invalid stage."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        # Should handle gracefully
        self.stage_manager.complete_stage("nonexistent")
        # Should not affect other stages
        assert all(not stage["completed"] for stage in self.stage_manager.stages.values())
    
    def test_update_stage_progress_valid_stage(self):
        """Test updating progress for a valid stage."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.update_stage_progress("import", current=25, total=100)
        
        stage_info = self.stage_manager.stages["import"]
        assert stage_info["progress"] == 25.0
        assert stage_info["completed"] == False
    
    def test_update_stage_progress_zero_total(self):
        """Test updating stage progress with zero total."""
        stages = ["validate"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.update_stage_progress("validate", current=0, total=0)
        
        stage_info = self.stage_manager.stages["validate"]
        assert stage_info["progress"] == 0  # Should handle division by zero
    
    def test_update_stage_progress_complete(self):
        """Test updating stage progress to 100%."""
        stages = ["validate"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.update_stage_progress("validate", current=100, total=100)
        
        stage_info = self.stage_manager.stages["validate"]
        assert stage_info["progress"] == 100.0
        # Note: progress update doesn't automatically mark as completed
        assert stage_info["completed"] == False
    
    def test_get_stage_percentage_no_stages(self):
        """Test stage percentage calculation with no stages."""
        percentage = self.stage_manager.get_stage_percentage()
        
        assert percentage == 100.0  # Complete by definition
    
    def test_get_stage_percentage_no_completed_stages(self):
        """Test stage percentage calculation with no completed stages."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        percentage = self.stage_manager.get_stage_percentage()
        
        assert percentage == 0.0  # 0 out of 3 stages completed
    
    def test_get_stage_percentage_some_completed_stages(self):
        """Test stage percentage calculation with some completed stages."""
        stages = ["validate", "import", "complete", "cleanup"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.complete_stage("validate")
        self.stage_manager.complete_stage("import")
        
        percentage = self.stage_manager.get_stage_percentage()
        
        assert percentage == 50.0  # 2 out of 4 stages completed
    
    def test_get_stage_percentage_all_completed_stages(self):
        """Test stage percentage calculation with all stages completed."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        for stage in stages:
            self.stage_manager.complete_stage(stage)
        
        percentage = self.stage_manager.get_stage_percentage()
        
        assert percentage == 100.0  # All stages completed
    
    def test_get_overall_percentage_no_stages(self):
        """Test overall progress percentage with no stages."""
        percentage = self.stage_manager.get_overall_percentage()
        
        assert percentage == 100.0  # Complete by definition when no stages
    
    def test_get_overall_percentage_mixed_progress(self):
        """Test overall progress percentage with mixed stage progress."""
        stages = ["validate", "import", "complete", "cleanup"]  # 4 stages
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.complete_stage("validate")  # 100% progress
        self.stage_manager.update_stage_progress("import", 50, 100)  # 50% progress
        self.stage_manager.update_stage_progress("complete", 25, 100)  # 25% progress
        # cleanup remains at 0% progress
        
        percentage = self.stage_manager.get_overall_percentage()
        
        # Expected: (100 + 50 + 25 + 0) / 4 = 175 / 4 = 43.75%
        assert percentage == 43.75
    
    def test_get_overall_percentage_all_complete(self):
        """Test overall progress percentage with all stages complete."""
        stages = ["validate", "import"]
        self.stage_manager.initialize_stages(stages)
        
        for stage in stages:
            self.stage_manager.complete_stage(stage)
        
        percentage = self.stage_manager.get_overall_percentage()
        
        assert percentage == 100.0
    
    def test_get_current_stage_info_valid_stage(self):
        """Test getting current stage information."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.start_stage("import")
        self.stage_manager.update_stage_progress("import", 30, 100)
        
        stage_info = self.stage_manager.get_current_stage_info()
        
        assert stage_info["name"] == "import"
        assert stage_info["progress"] == 30.0
        assert stage_info["completed"] == False
    
    def test_get_current_stage_info_no_current_stage(self):
        """Test getting current stage info when no stage is active."""
        stages = ["validate", "import"]
        self.stage_manager.initialize_stages(stages)
        # No stage started
        
        stage_info = self.stage_manager.get_current_stage_info()
        
        assert stage_info is None
    
    def test_get_stage_info_valid_stage(self):
        """Test getting specific stage information."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.update_stage_progress("validate", 75, 100)
        
        stage_info = self.stage_manager.get_stage_info("validate")
        
        assert stage_info["progress"] == 75.0
        assert stage_info["completed"] == False
    
    def test_get_stage_info_invalid_stage(self):
        """Test getting info for invalid stage."""
        stages = ["validate", "import"]
        self.stage_manager.initialize_stages(stages)
        
        stage_info = self.stage_manager.get_stage_info("nonexistent")
        
        assert stage_info is None
    
    def test_get_all_stages_info(self):
        """Test getting information for all stages."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.complete_stage("validate")
        self.stage_manager.update_stage_progress("import", 60, 100)
        
        all_stages = self.stage_manager.get_all_stages_info()
        
        assert len(all_stages) == 3
        assert all_stages["validate"]["completed"] == True
        assert all_stages["import"]["progress"] == 60.0
        assert all_stages["complete"]["progress"] == 0
    
    def test_get_completed_stages(self):
        """Test getting list of completed stages."""
        stages = ["validate", "import", "complete", "cleanup"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.complete_stage("validate")
        self.stage_manager.complete_stage("complete")
        
        completed = self.stage_manager.get_completed_stages()
        
        assert len(completed) == 2
        assert "validate" in completed
        assert "complete" in completed
        assert "import" not in completed
        assert "cleanup" not in completed
    
    def test_get_remaining_stages(self):
        """Test getting list of remaining (incomplete) stages."""
        stages = ["validate", "import", "complete", "cleanup"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.complete_stage("validate")
        
        remaining = self.stage_manager.get_remaining_stages()
        
        assert len(remaining) == 3
        assert "import" in remaining
        assert "complete" in remaining
        assert "cleanup" in remaining
        assert "validate" not in remaining
    
    def test_is_stage_completed_true(self):
        """Test checking if stage is completed (true case)."""
        stages = ["validate", "import"]
        self.stage_manager.initialize_stages(stages)
        
        self.stage_manager.complete_stage("validate")
        
        assert self.stage_manager.is_stage_completed("validate") == True
        assert self.stage_manager.is_stage_completed("import") == False
    
    def test_is_stage_completed_invalid_stage(self):
        """Test checking completion status for invalid stage."""
        stages = ["validate"]
        self.stage_manager.initialize_stages(stages)
        
        assert self.stage_manager.is_stage_completed("nonexistent") == False
    
    def test_get_total_stages(self):
        """Test getting total number of stages."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        assert self.stage_manager.get_total_stages() == 3
    
    def test_reset_stages(self):
        """Test resetting all stages to initial state."""
        stages = ["validate", "import", "complete"]
        self.stage_manager.initialize_stages(stages)
        
        # Make some progress
        self.stage_manager.complete_stage("validate")
        self.stage_manager.update_stage_progress("import", 50, 100)
        self.stage_manager.start_stage("import")
        
        # Reset
        self.stage_manager.reset_stages()
        
        # Check all stages are reset
        for stage_name in stages:
            stage_info = self.stage_manager.stages[stage_name]
            assert stage_info["completed"] == False
            assert stage_info["progress"] == 0
        
        assert self.stage_manager.current_stage is None