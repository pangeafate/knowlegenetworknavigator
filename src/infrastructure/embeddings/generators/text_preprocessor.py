"""
Text Preprocessor for Message Embedding.

Handles cleaning and preprocessing of message text including HTML tag removal,
emoji handling, and whitespace normalization.
"""
import re
from bs4 import BeautifulSoup


class TextPreprocessor:
    """
    Handles text preprocessing for message embedding.
    
    Performs HTML cleaning, emoji removal, and text normalization
    to prepare text for embedding generation.
    """
    
    def __init__(self) -> None:
        """Initialize preprocessor with compiled regex patterns."""
        self._html_pattern = re.compile(r'<[^>]+>')
        self._emoji_pattern = re.compile(
            r'[\U0001F600-\U0001F64F'  # emoticons
            r'\U0001F300-\U0001F5FF'   # symbols & pictographs
            r'\U0001F680-\U0001F6FF'   # transport & map symbols
            r'\U0001F1E0-\U0001F1FF'   # flags (iOS)
            r'\U00002702-\U000027B0'   # dingbats
            r'\U000024C2-\U0001F251]+'
        )
        self._whitespace_pattern = re.compile(r'\s+')
    
    def preprocess(self, text: str) -> str:
        """
        Clean and preprocess text for embedding generation.
        
        Performs:
        1. HTML tag removal using BeautifulSoup
        2. Emoji removal/replacement
        3. Whitespace normalization
        
        Args:
            text: Raw text to preprocess
            
        Returns:
            Cleaned text ready for embedding
        """
        if not text:
            return ""
        
        # Remove HTML tags using BeautifulSoup for robust parsing
        soup = BeautifulSoup(text, 'html.parser')
        text_without_html = soup.get_text()
        
        # Remove emojis (replace with empty string)
        text_without_emojis = self._emoji_pattern.sub('', text_without_html)
        
        # Normalize whitespace
        normalized_text = self._whitespace_pattern.sub(' ', text_without_emojis)
        
        return normalized_text.strip()
    
    def remove_html_tags(self, text: str) -> str:
        """Remove HTML tags from text using BeautifulSoup."""
        if not text:
            return ""
        soup = BeautifulSoup(text, 'html.parser')
        return soup.get_text()
    
    def remove_emojis(self, text: str) -> str:
        """Remove emoji characters from text."""
        if not text:
            return ""
        return self._emoji_pattern.sub('', text)
    
    def normalize_whitespace(self, text: str) -> str:
        """Normalize multiple whitespaces to single spaces."""
        if not text:
            return ""
        return self._whitespace_pattern.sub(' ', text).strip()