"""
Presentation Layer Public API.

Exports CLI interfaces and web application factories.
Following the barrel pattern for clean application startup.
"""

# Web application
from .web.app_refactored import create_app

# CLI interfaces
from .cli.main import main as cli_main

__all__ = [
    # Web
    'create_app',
    
    # CLI
    'cli_main'
]