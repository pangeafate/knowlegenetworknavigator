# Telegram HTML Parsers

## Purpose
Infrastructure layer components for parsing HTML-exported Telegram chat data, extracting structured message information including content, metadata, and user details while maintaining clear separation of concerns.

## Interface

### TelegramHTMLParser
```python
from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser

parser = TelegramHTMLParser()

# Parse a single message element
message_data = parser.parse_message(message_element)

# Extract specific components
message_id = parser.extract_message_id(message_element)
content = parser.extract_content(message_element)
timestamp = parser.extract_timestamp(message_element)
author = parser.extract_author(message_element)
msg_type = parser.determine_message_type(message_element)
```

### TelegramContentExtractor
```python
from src.infrastructure.parsers.telegram_content_extractor import TelegramContentExtractor

# Static methods for focused content extraction
content = TelegramContentExtractor.extract_content(element)
timestamp = TelegramContentExtractor.extract_timestamp(element)
author = TelegramContentExtractor.extract_author(element)
msg_type = TelegramContentExtractor.determine_message_type(element)
```

## Dependencies

### Internal
None - These are infrastructure layer components with minimal internal dependencies.

### External
- beautifulsoup4 v4.13.5+: HTML parsing and DOM traversal
- typing: Type hints for better code documentation

## Configuration
No configuration required. Parser works with standard Telegram HTML export format.

## Usage Examples

### Basic Message Parsing
```python
from bs4 import BeautifulSoup
from src.infrastructure.parsers.telegram_html_parser import TelegramHTMLParser

# Load HTML file
with open('telegram_export.html', 'r', encoding='utf-8') as f:
    soup = BeautifulSoup(f.read(), 'html.parser')

# Parse all messages
parser = TelegramHTMLParser()
messages = []

for element in soup.find_all('div', class_='message'):
    message_data = parser.parse_message(element)
    if message_data:
        messages.append(message_data)
```

### Service vs User Message Handling
```python
message_data = parser.parse_message(element)

if message_data['type'] == 'service':
    # Handle service message (group changes, user joins, etc.)
    print(f"Service: {message_data['content']}")
elif message_data['type'] == 'user':
    # Handle user message with author
    print(f"{message_data['author']}: {message_data['content']}")
```

### Russian/Multilingual Text Support
```python
# Parser automatically handles Unicode/Russian text
russian_message = parser.parse_message(element)
print(russian_message['content'])  # "Сергей Шершень joined group"
```

## Error Handling

| Error | Cause | Resolution |
|-------|-------|------------|
| AttributeError | Invalid BeautifulSoup element | Check element is not None and has expected structure |
| UnicodeDecodeError | Incorrect file encoding | Ensure HTML file opened with encoding='utf-8' |
| TypeError | Wrong input type | Validate input is BeautifulSoup Tag element |

## Performance Considerations
- Parser processes elements individually for memory efficiency
- No caching implemented - suitable for streaming/batch processing
- BeautifulSoup operations are O(n) for DOM traversal
- Recommended batch size: 1000-5000 messages per processing cycle

## Testing
- Unit tests: `pytest test/unit/test_telegram_html_parser.py`
- Integration tests: `pytest test/integration/test_telegram_html_parser_integration.py`
- Coverage target: 90%+ achieved (100% for main parser, 88% for extractor)

## Expected Message Structure

### Service Messages
```html
<div class="message service" id="message1">
    <div class="body details">
        Service message content here
    </div>
</div>
```

### User Messages
```html
<div class="message default clearfix" id="message3">
    <div class="body">
        <div class="pull_right date details" title="17.02.2019 16:28:12 UTC+02:00">16:28</div>
        <div class="from_name">Author Name</div>
        <div class="text">Message content here</div>
    </div>
</div>
```

### Date Separator Messages
```html
<div class="message service" id="message-1">
    <div class="body details">17 February 2019</div>
</div>
```

## Maintenance Notes

### Known Limitations
- Currently supports standard Telegram HTML export format only
- Media attachments and file links are extracted as text content
- Emoji and special characters preserved as-is from HTML
- Reply chains and forwarded messages treated as regular content

### Future Improvements
- Add support for media metadata extraction
- Implement message threading/reply parsing
- Add date parsing and normalization
- Consider streaming parser for very large files

### Technical Debt
- Content extractor could benefit from plugin architecture for different content types
- Consider adding validation for expected HTML structure
- Message type detection could be more robust with additional patterns