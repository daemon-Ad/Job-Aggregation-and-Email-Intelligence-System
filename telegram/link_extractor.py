"""
Extract job URLs from telegram message text
"""
import re
from typing import List

def extract_freshersdunia_urls(text: str) -> List[str]:
    """
    Extract all freshersdunia.in URLs from message text
    Excludes whatsapp/telegram promotional links
    
    Args:
        text: Message text to parse
    
    Returns:
        List of valid job URLs
    """
    if not text:
        return []
    
    # Regex to find URLs
    pattern = r'https?://freshersdunia\.in/[^\s)>"]+'
    urls = re.findall(pattern, text)
    
    # Filter out whatsapp/telegram promotional links
    excluded_paths = ['/whatsapp/', '/telegram/', '/instagram/']
    valid_urls = [
        url for url in urls
        if not any(excluded in url for excluded in excluded_paths)
    ]
    
    # Remove duplicates while preserving order
    seen = set()
    unique_urls = []
    for url in valid_urls:
        if url not in seen:
            seen.add(url)
            unique_urls.append(url)
    
    return unique_urls

