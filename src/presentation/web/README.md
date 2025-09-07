# Flask Web Demo

## Overview

Simple Flask web server that demonstrates our HTML parsing results with a clean web interface.

## Features

- **Statistics Display**: Shows total messages, participants, and parsing accuracy
- **Sample Messages**: Displays formatted sample messages with timestamps and authors  
- **Real Data Integration**: Uses actual HTML parsing service to process files
- **Responsive Design**: Clean, modern UI with CSS styling
- **Error Handling**: Graceful handling of parsing errors and missing files

## Usage

### Start the Web Server

```bash
# From project root
python run_web_demo.py
```

Open: http://localhost:5001

### Current Results

Based on processing HTML files in `HTML_DATA/`:

- **Total Messages**: 1,843 (combining messages.html + messages2.html)
- **Participants**: 109 unique users  
- **Parsing Accuracy**: 100.00%
- **Sample Messages**: Shows 5 recent messages with full formatting

### Architecture

- `app.py`: Flask application with statistics endpoint (149 lines)
- `StatsService`: Service for aggregating parsing statistics
- `HTMLParsingService`: Integration with existing parsing pipeline
- **Clean Architecture**: Proper separation of presentation and application layers

### Testing

```bash
# Run web component tests
pytest test/unit/presentation/web/ -v

# Test with coverage
pytest test/unit/presentation/web/ --cov=src/presentation/web
```

### Implementation Notes

- Follows TDD approach with comprehensive test suite
- All files under 150-line limit per GL-RDD standards
- Integration with existing domain entities and services
- Error resilient with graceful fallbacks
- No external template files - self-contained HTML template

This demonstrates successful completion of the HTML parsing pipeline (SP_001) with a user-friendly web interface.