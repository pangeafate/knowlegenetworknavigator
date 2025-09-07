"""
Main CLI entry point for the HTML parsing application.

This module provides the main Click group and command registration
for the HTML parsing CLI tool.
"""
import click
from .commands import parse_html


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """
    HTML Parser CLI - A tool for parsing and analyzing HTML chat exports.
    
    This tool helps you parse HTML files from various chat platforms
    and extract meaningful conversation data and statistics.
    """
    pass


# Register commands
cli.add_command(parse_html, name='parse')


# Main function for compatibility with imports - reference to cli
main = cli


if __name__ == '__main__':
    cli()