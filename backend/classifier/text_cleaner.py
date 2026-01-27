"""
Module for cleaning and sanitizing email text.
This helps reduce noise and token count before classification and extraction.
"""

import re
from typing import List, Tuple

# --- Main email cleaning function ---
def clean_email(text: str, is_subject: bool = False) -> Tuple[str, List[str]]:
    """
    Cleans and sanitizes email text, replacing URLs with placeholders
    while also extracting the original URLs.
    
    Args:
        text (str): The raw email text.
        is_subject (bool): True if the text is a subject line.
                           
    Returns:
        Tuple[str, List[str]]: A tuple containing:
            - The cleaned text with URLs replaced by '[URL]'.
            - A list of the original, raw URLs that were found.
    """
    if not text:
        return "", []

    cleaned_text = text
    extracted_urls = []

    # Regex to find all URLs
    # Excludes common wrapping characters: <>"'()[]{}
    url_pattern = r'https?://[^\s<>"\'()\[\]{}]+'

    if not is_subject:
        # For the body, find URLs first before doing other cleaning
        extracted_urls = re.findall(url_pattern, cleaned_text, re.IGNORECASE)
        
        # Post-process: strip any remaining trailing punctuation as safety net
        extracted_urls = [url.rstrip('.,;:!?>)\]}\'') for url in extracted_urls]

        # Now, replace them with a placeholder for the classification step
        cleaned_text = re.sub(url_pattern, '[URL]', cleaned_text, flags=re.IGNORECASE)

        # 1. Remove "Forwarded message" headers (improved pattern)
        cleaned_text = re.sub(
            r'(?si)-+\s*Forwarded message\s*-+\s*\n(?:From:.*?\n)?(?:Date:.*?\n)?(?:Subject:.*?\n)?(?:To:.*?\n)?',
            '',
            cleaned_text
        )
        
        # Remove reply headers
        cleaned_text = re.sub(r'(?si)On\s+.*?\s+wrote:.*?\n', '', cleaned_text)
        cleaned_text = re.sub(r'^\s*>.+', '', cleaned_text, flags=re.MULTILINE)

        # 2. Remove only invisible/zero-width unicode characters (keep ₹, ★, etc.)
        # Remove markdown bold/italic markers
        cleaned_text = re.sub(r'\*+', '', cleaned_text)

        # 3. Remove image placeholders
        cleaned_text = re.sub(r'\[image:.*?\]', '', cleaned_text, flags=re.IGNORECASE)

    # 4. Collapse multiple whitespace characters
    cleaned_text = re.sub(r'\s+', ' ', cleaned_text).strip()
    
    # 5. Truncate for safety
    max_length = 15000
    if len(cleaned_text) > max_length:
        cleaned_text = cleaned_text[:max_length] + '... [TRUNCATED_FOR_LENGTH]'

    return cleaned_text, extracted_urls
