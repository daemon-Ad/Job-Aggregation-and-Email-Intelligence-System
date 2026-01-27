"""
Module for extracting specific data points from email text.
This includes company names, role titles, dates, and scoring/finding job links.
"""

import re
from typing import List, Optional
from urllib.parse import urlparse

# --- Text Extraction Functions ---

def extract_company(text: str) -> Optional[str]:
    patterns = [
        r"(?:from|sender)[:\s]+([A-Z][A-Za-z\s&\.]+?)(?:\s+<|,|\n)",
        r"at\s+([A-Z][A-Za-z\s&\.]+?)(?:\s+for|\s+in|\.|$)",
        r"([A-Z][A-Za-z\s&\.]{2,30})\s+(?:is\s+)?hiring",
        r"join\s+([A-Z][A-Za-z\s&\.]+)",
        r"Company: ([A-Z][A-Za-z\s&\.]+)",
        r"Hiring Organization: ([A-Z][A-Za-z\s&\.]+)"
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            company = match.group(1).strip()
            if len(company) > 2 and company.lower() not in ['to', 'from', 'subject', 'date', 'email', 'hi', 'dear']:
                return company
    return None

def extract_role(text: str) -> Optional[str]:
    patterns = [
        r"(?:for|role|position|job)(?:\s+of)?:?\s+([A-Z][A-Za-z0-9\s\-\/\[\(\]\)]+?)(?:\s+at|\s+in|\s*\(|\n|$)",
        r"(Software\s+(?:Engineer|Developer)(?:\s+[IVX0-9\-]+)?)",
        r"(Data\s+(?:Scientist|Analyst|Engineer))",
        r"(Full[\s\-]?Stack\s+Developer)",
        r"(Backend\s+Developer)",
        r"(Frontend\s+Developer)",
        r"([A-Z][A-Za-z\s]+(?:Engineer|Developer|Manager|Analyst|Designer))",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            role = match.group(1).strip()
            if 3 < len(role) < 80 and not re.search(r'^\d+$', role):
                return role
    return None

def extract_dates(text: str) -> Optional[str]:
    date_patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b",
        r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b",
        r"\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b"
    ]
    for pattern in date_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            date_str = match.group(0)
            date_str = re.sub(r'(\d+)(st|nd|rd|th)\b', r'\1', date_str, flags=re.IGNORECASE)
            return date_str
    return None

def extract_ref_id(text: str) -> Optional[str]:
    patterns = [
        r"(?:ref|reference|job|req|position)(?:\s+id|code|#)?:?\s*([A-Z0-9\-_]+)",
        r"Job\s+ID[:\s]+([A-Z0-9\-_]+)",
        r"Req[:\s#]*([A-Z0-9\-_]+)",
        r"\b(?:JD|JR)ID[:\s]*([A-Z0-9\-_]+)\b"
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            ref_id = match.group(1).strip()
            if 3 < len(ref_id) < 50:
                return ref_id
    return None

def get_date_context(category: str) -> Optional[str]:
    mapping = {
        "INTERVIEW_SIGNAL": "interview scheduled",
        "ASSESSMENT_SIGNAL": "assessment",
        "OFFER_SIGNAL": "joining date",
        "APPLICATION_ACK": "application received date"
    }
    return mapping.get(category)

def extract_all_data(full_text: str, category: str) -> 'ExtractedData':
    from .schemas import ExtractedData
    extracted = ExtractedData()
    extracted.company_name = extract_company(full_text)
    extracted.role_title = extract_role(full_text)
    extracted.external_ref_id = extract_ref_id(full_text)
    extracted.extracted_date = extract_dates(full_text)
    extracted.date_context = get_date_context(category)
    return extracted

# --- Link Scoring & Extraction Functions ---

# Define constants
CAREER_DOMAINS = [
    'lever.co', 'greenhouse.io', 'workday.com', 'myworkdayjobs.com',
    'glassdoor.co', 'glassdoor.com', 'indeed.com', 'linkedin.com'
]
STRONG_URL_PATTERNS = [
    'apply', 'careers/apply', 'jobs/apply', 'job-application',
    '/Job/', '/jobs', '/jobListing'
]
EXCLUDE_PATTERNS = ['unsubscribe', 'privacy', 'terms', 'feedback', 'mailto:']

def _score_url(url: str) -> int:
    """Scores a single URL based on its structure and keywords."""
    url_lower = url.lower()
    parsed_url = urlparse(url_lower)
    score = 0
    if any(domain in parsed_url.netloc for domain in CAREER_DOMAINS):
        score += 10
    if any(pattern in parsed_url.path for pattern in STRONG_URL_PATTERNS):
        score += 8
    if any(exclude in url_lower for exclude in EXCLUDE_PATTERNS):
        score = -100
    return score

def find_best_job_links(urls: List[str]) -> List[str]:
    """
    Takes a list of raw URLs, scores them, and returns the best candidates.
    This function scores URLs without fetching content to stay fast and cheap.
    """
    if not urls:
        return []

    candidates = []
    for url in urls:
        score = _score_url(url)
        if score > 0:
            candidates.append({"url": url, "score": score})

    # Sort by score in descending order
    candidates.sort(key=lambda x: x["score"], reverse=True)

    # Return the URLs of the top candidates, up to a max of 3
    return [c["url"] for c in candidates[:3]]
