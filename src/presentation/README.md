# Presentation Layer

The presentation layer provides user interfaces and external API access points. It handles user interaction and delegates business operations to the application layer.

## Purpose

Provide clean interfaces for users and external systems to interact with the Telegram HTML parser functionality while maintaining separation from business logic.

## Structure

```
presentation/
└── cli/                    # Command-line interface
    └── parser_cli.py       # Main CLI application entry point
```

## Command-Line Interface

### Parser CLI (`cli/parser_cli.py`)
- **Purpose**: Provide command-line access to parsing functionality
- **Responsibilities**:
  - Command-line argument parsing and validation
  - User input handling and confirmation prompts
  - Progress reporting and status updates
  - Error reporting and help message display
  - Output formatting and file generation

## CLI Features

### Command Structure
```bash
# Basic parsing command
python -m src.presentation.cli.parser_cli parse --input telegram_export.html

# Multiple file parsing
python -m src.presentation.cli.parser_cli parse --input-dir ./exports/ --output-dir ./parsed/

# Validation only mode
python -m src.presentation.cli.parser_cli validate --input telegram_export.html

# Batch processing with configuration
python -m src.presentation.cli.parser_cli parse --config parser_config.json --batch-size 5000
```

### Command Options
- `--input`: Single HTML file to parse
- `--input-dir`: Directory containing multiple HTML files
- `--output`: Output file for parsed results (JSON/CSV)
- `--output-dir`: Directory for batch processing outputs
- `--config`: Configuration file for parsing options
- `--batch-size`: Number of messages to process in each batch
- `--validate-only`: Validate without full parsing
- `--verbose`: Enable detailed logging and progress reporting
- `--quiet`: Suppress all non-error output
- `--format`: Output format (json, csv, pickle)

### Progress Reporting
```python
class ProgressReporter:
    def __init__(self, total_items: int):
        self.total_items = total_items
        self.processed_items = 0
    
    def update(self, increment: int = 1) -> None:
        self.processed_items += increment
        self._display_progress()
    
    def _display_progress(self) -> None:
        percentage = (self.processed_items / self.total_items) * 100
        print(f"\rProgress: {percentage:.1f}% ({self.processed_items}/{self.total_items})", end="")
```

## Error Handling

### User-Friendly Error Messages
```python
class CLIErrorHandler:
    def handle_parse_error(self, error: ParseError) -> None:
        print(f"❌ Parsing failed: {error.message}")
        if error.context:
            print(f"   Context: {error.context}")
        print(f"   Suggestion: {self._get_suggestion(error)}")
    
    def handle_file_error(self, error: FileNotFoundError) -> None:
        print(f"❌ File not found: {error.filename}")
        print("   Please check the file path and try again.")
```

### Exit Codes
- `0`: Success - All operations completed successfully
- `1`: Parse Error - Issues during HTML parsing
- `2`: File Error - File access or I/O problems
- `3`: Validation Error - Data validation failures
- `4`: Configuration Error - Invalid configuration or arguments

## Output Formats

### JSON Output
```json
{
    "metadata": {
        "file_processed": "telegram_export.html",
        "processing_time": "2.34s",
        "total_messages": 15420,
        "total_participants": 89,
        "date_range": {
            "start": "2023-01-01T00:00:00Z",
            "end": "2025-09-06T15:30:00Z"
        }
    },
    "messages": [...],
    "participants": [...],
    "threads": [...],
    "statistics": {...}
}
```

### CSV Output
```csv
message_id,timestamp,author,content,thread_id,reply_to,reactions
msg_001,2025-09-06T15:30:00Z,john_doe,"Hello world!",thread_001,,👍:3;❤️:1
msg_002,2025-09-06T15:31:00Z,jane_smith,"Hi there!",thread_001,msg_001,👋:2
```

## Configuration Management

### Configuration File Format
```json
{
    "parsing": {
        "batch_size": 1000,
        "strict_mode": false,
        "encoding": "utf-8",
        "parser_type": "lxml"
    },
    "output": {
        "format": "json",
        "include_metadata": true,
        "pretty_print": true
    },
    "logging": {
        "level": "INFO",
        "log_file": "parser.log",
        "console_output": true
    }
}
```

### Environment Variables
- `TELEGRAM_PARSER_CONFIG`: Path to default configuration file
- `TELEGRAM_PARSER_OUTPUT_DIR`: Default output directory
- `TELEGRAM_PARSER_LOG_LEVEL`: Default logging level
- `TELEGRAM_PARSER_BATCH_SIZE`: Default batch size

## Usage Examples

### Basic File Parsing
```bash
# Parse single file with default settings
python -m src.presentation.cli.parser_cli parse --input telegram_chat.html

# Parse with custom output location
python -m src.presentation.cli.parser_cli parse \
    --input telegram_chat.html \
    --output parsed_messages.json
```

### Batch Processing
```bash
# Process all HTML files in directory
python -m src.presentation.cli.parser_cli parse \
    --input-dir ./telegram_exports/ \
    --output-dir ./parsed_data/ \
    --batch-size 5000 \
    --verbose
```

### Validation Mode
```bash
# Validate file structure without full parsing
python -m src.presentation.cli.parser_cli validate \
    --input telegram_chat.html \
    --verbose
```

## Integration Points

### Application Layer Integration
```python
class ParserCLI:
    def __init__(self):
        self.parse_use_case = ParseTelegramFile(...)
        self.validation_service = ValidationService(...)
    
    def execute_parse_command(self, args: Args) -> None:
        try:
            result = self.parse_use_case.execute(args.input)
            self._handle_success(result)
        except Exception as e:
            self._handle_error(e)
```

## Testing Strategy

- **CLI Tests**: Test command-line argument parsing and validation
- **Integration Tests**: Test complete CLI workflows
- **Error Tests**: Verify error handling and user feedback
- **Output Tests**: Validate output formatting and file generation
- **Performance Tests**: Test CLI responsiveness with large files

## Design Principles

1. **User Experience First**: Clear, helpful error messages and progress feedback
2. **Convention Over Configuration**: Sensible defaults with customization options
3. **Fail Fast**: Validate inputs early and provide immediate feedback
4. **Progressive Enhancement**: Basic functionality works, advanced features add value
5. **Scriptable**: Support for automation and batch processing scenarios