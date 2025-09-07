# HTML Parser CLI - Demonstration

This document demonstrates the complete working HTML parsing system with its CLI interface.

## Overview

The CLI provides a complete interface to parse HTML files exported from chat platforms (specifically Telegram) and extract meaningful conversation data.

## System Architecture

The system follows clean architecture principles with clear layer separation:

- **Presentation Layer**: CLI interface (`src/presentation/cli/`)
- **Application Layer**: Services and use cases (`src/application/services/`)
- **Domain Layer**: Core entities and business logic (`src/domain/`)
- **Infrastructure Layer**: HTML parsing components (`src/infrastructure/`)

## Key Features

✅ **Complete TDD Implementation**: All components were developed test-first
✅ **Clean Architecture**: Proper layer separation with dependency inversion
✅ **Comprehensive Parsing**: Extracts messages, timestamps, authors, and metadata
✅ **Error Handling**: Graceful handling of malformed HTML and missing data
✅ **Statistics Generation**: Detailed parsing and conversation statistics
✅ **Multiple Output Modes**: Standard and verbose output options

## CLI Usage Examples

### Basic Usage
```bash
# Parse a single HTML file
python cli.py parse HTML_DATA/messages.html
```

### Verbose Output
```bash
# Show detailed statistics and message metadata
python cli.py parse --verbose HTML_DATA/messages.html
```

### Help Information
```bash
# Show available commands and options
python cli.py --help
python cli.py parse --help
```

## Sample Output

### File 1: messages.html
```
📊 Parsing Summary:
==================================================
Total messages parsed: 867
Parsing accuracy: 100.00%
Participants: 83
Chat duration: 253 days, 18:06:02

💬 Sample Messages (showing 5 of 867):
==================================================
1. Pavel [on fire] Orlov (2019-02-17 16:28:12)
   Alumni Club Principles - первая версияhttps://docs.google.com/document/d/...

2. Artur Yumaev (2019-02-17 16:28:21)
   Finally!@doublepavelmany thanks for the initiative!!!

3. Artyom Chinakov (2019-02-18 18:34:51)
   [Message content]
```

### File 2: messages2.html
```
📊 Parsing Summary:
==================================================
Total messages parsed: 976
Parsing accuracy: 100.00%
Participants: 94
Chat duration: 153 days, 6:12:40
```

## Technical Implementation

### File Structure (Under 150 lines each)
```
src/presentation/cli/
├── __init__.py
├── main.py              # CLI group and entry point
└── commands.py          # Click command implementations

src/application/services/
├── html_parsing_service.py    # Main orchestration service
├── message_converter.py       # Domain entity conversion
└── parsing_models.py          # Data transfer objects

test/unit/presentation/
└── test_cli_commands.py       # Comprehensive CLI tests
```

### Key Capabilities Demonstrated

1. **HTML Structure Recognition**: Correctly identifies Telegram HTML format
2. **Timestamp Parsing**: Handles complex timestamp formats with timezones
3. **Message Classification**: Distinguishes between user and service messages
4. **Error Resilience**: Continues parsing despite individual message failures
5. **Statistical Analysis**: Generates comprehensive conversation metrics
6. **User Experience**: Clean, informative CLI output with progress indicators

### Parsing Statistics

- **File 1 (messages.html)**: 867 messages, 83 participants, 253-day conversation
- **File 2 (messages2.html)**: 976 messages, 94 participants, 153-day conversation
- **Combined**: 1,843 messages successfully parsed from complex HTML structure

## Testing

The system includes comprehensive tests covering:

- ✅ CLI command functionality
- ✅ File path validation
- ✅ Error handling scenarios
- ✅ Statistics display
- ✅ Verbose mode operation
- ✅ Mocked service integration

Run tests with:
```bash
source venv/bin/activate
python -m pytest test/unit/presentation/test_cli_commands.py -v
```

## Validation

The CLI successfully demonstrates:

1. **End-to-end functionality**: Complete parsing pipeline from HTML files to structured output
2. **Real-world data handling**: Processing actual exported chat files with complex formatting
3. **Robust error handling**: Graceful handling of parsing issues and malformed data
4. **Comprehensive output**: Detailed statistics and sample data verification
5. **User-friendly interface**: Clear, informative CLI with help text and error messages

This implementation showcases a production-ready HTML parsing system built with clean architecture principles, comprehensive testing, and excellent user experience.