"""
CLI Commands for HTML parsing operations.

This module provides Click-based command implementations for parsing 
HTML files and displaying results.
"""
from pathlib import Path
from typing import List
import click

from src.application.services.html_parsing_service import HTMLParsingService
from src.application.services.parsing_models import ParsingResult
from src.domain.entities.message import Message


@click.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--verbose', '-v', is_flag=True, help='Show verbose output')
@click.option('--sample-count', '-s', default=5, help='Number of sample messages to show')
def parse_html(file_path: str, verbose: bool = False, sample_count: int = 5) -> None:
    """
    Parse HTML file and display parsing results and statistics.
    
    Args:
        file_path: Path to the HTML file to parse
        verbose: Show detailed output
        sample_count: Number of sample messages to display
    """
    try:
        # Initialize service
        service = HTMLParsingService()
        
        # Parse file
        click.echo(f"Parsing HTML file: {file_path}")
        result = service.parse_html_file(Path(file_path))
        
        # Handle parsing errors
        if result.errors:
            _display_errors(result.errors)
            if not result.messages:
                click.echo("No messages could be parsed due to errors.", err=True)
                raise click.ClickException("Parsing failed")
        
        # Display results
        _display_parsing_summary(result, verbose)
        _display_sample_messages(result.messages, sample_count, verbose)
        
        if verbose:
            _display_detailed_statistics(result)
        
        click.echo("Parsing completed successfully!")
        
    except Exception as e:
        click.echo(f"Error processing file: {str(e)}", err=True)
        raise click.ClickException(f"Failed to process {file_path}")


def _display_errors(errors: List[str]) -> None:
    """Display parsing errors and warnings."""
    if errors:
        click.echo("Warnings and Errors encountered during parsing:")
        for error in errors:
            click.echo(f"  ⚠️  {error}", err=True)
        click.echo()


def _display_parsing_summary(result: ParsingResult, verbose: bool) -> None:
    """Display high-level parsing summary."""
    stats = result.parsing_stats
    chat_session = result.chat_session
    
    click.echo("\n📊 Parsing Summary:")
    click.echo("=" * 50)
    
    # Basic statistics
    click.echo(f"Total messages parsed: {len(result.messages)}")
    click.echo(f"Parsing accuracy: {stats.get('accuracy_percentage', 0):.2f}%")
    
    # Chat session info
    if chat_session:
        click.echo(f"Participants: {chat_session.participant_count}")
        click.echo(f"Chat duration: {chat_session.duration}")
        
        if verbose:
            click.echo(f"Chat name: {chat_session.chat_name}")
            click.echo(f"Date range: {chat_session.start_date.strftime('%Y-%m-%d')} to {chat_session.end_date.strftime('%Y-%m-%d')}")


def _display_sample_messages(messages: List[Message], sample_count: int, verbose: bool) -> None:
    """Display sample messages from parsing results."""
    if not messages:
        return
        
    click.echo(f"\n💬 Sample Messages (showing {min(sample_count, len(messages))} of {len(messages)}):")
    click.echo("=" * 50)
    
    for i, message in enumerate(messages[:sample_count], 1):
        click.echo(f"\n{i}. {message.author} ({message.timestamp.strftime('%Y-%m-%d %H:%M:%S')})")
        
        # Truncate long messages unless verbose
        content = message.content
        if not verbose and len(content) > 100:
            content = content[:100] + "..."
        
        click.echo(f"   {content}")
        
        if verbose:
            click.echo(f"   ID: {message.id}")
            click.echo(f"   Type: {message.message_type.value}")


def _display_detailed_statistics(result: ParsingResult) -> None:
    """Display detailed parsing statistics in verbose mode."""
    stats = result.parsing_stats
    
    click.echo("\n📈 Detailed Statistics:")
    click.echo("=" * 50)
    
    click.echo(f"Total HTML elements found: {stats.get('total_elements', 0)}")
    click.echo(f"Successfully parsed: {stats.get('successfully_parsed', 0)}")
    click.echo(f"Failed to parse: {stats.get('failed_to_parse', 0)}")
    click.echo(f"Service messages: {stats.get('service_messages', 0)}")
    click.echo(f"User messages: {stats.get('user_messages', 0)}")
    click.echo(f"Unique authors: {stats.get('unique_authors', 0)}")
    
    date_range = stats.get('date_range')
    if date_range and len(date_range) == 2:
        start_date, end_date = date_range
        if start_date and end_date:
            click.echo(f"Date range: {start_date.strftime('%Y-%m-%d %H:%M:%S')} to {end_date.strftime('%Y-%m-%d %H:%M:%S')}")