"""
Test to verify CLI import functionality following TDD approach.

This test specifically targets the ImportError issue with importing 'main' 
from src.presentation.cli.main module.
"""
import pytest


class TestCLIImportFix:
    """Test suite for CLI import functionality."""
    
    def test_main_function_can_be_imported_from_cli_main(self):
        """
        Test that a 'main' function can be imported from cli.main module.
        
        This test should fail initially, demonstrating the current ImportError.
        After fixing, it should pass.
        """
        # This should not raise ImportError
        from src.presentation.cli.main import main
        
        # main should be callable
        assert callable(main)
    
    def test_presentation_package_can_import_cli_main(self):
        """
        Test that the presentation package can successfully import cli_main.
        
        This verifies the barrel pattern works correctly.
        """
        # This should not raise ImportError
        from src.presentation import cli_main
        
        # cli_main should be callable
        assert callable(cli_main)
    
    def test_main_function_behaves_like_cli_function(self):
        """
        Test that main function provides same interface as cli function.
        
        Ensures backward compatibility and proper wrapping.
        """
        from src.presentation.cli.main import main, cli
        
        # Both should be Click command groups
        assert hasattr(main, 'commands')
        assert hasattr(cli, 'commands')
        
        # They should have same command structure
        assert main.commands == cli.commands
    
    def test_cli_main_import_integration(self):
        """
        Test the full import chain works as expected.
        
        This is an integration test verifying the entire import path.
        """
        # Import through the barrel pattern should work
        from src.presentation import cli_main
        
        # Direct import should also work  
        from src.presentation.cli.main import main
        
        # They should be the same function
        assert cli_main == main