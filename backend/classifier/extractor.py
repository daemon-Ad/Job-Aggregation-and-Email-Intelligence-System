"""
Module for extracting specific data points from email text.
This includes company names, role titles, dates, and scoring/finding job links.
"""

import re
from typing import List, Optional
from urllib.parse import urlparse

# --- Text Extraction Functions ---

def extract_company(text: str) -> Optional[str]:
    """Extract company name with strict validation to avoid false matches."""
    # Common false positives to exclude
    EXCLUDED_WORDS = [
        'to', 'from', 'subject', 'date', 'email', 'hi', 'dear', 'regards',
        'the scheduled time', 'your', 'our', 'this', 'that', 'team', 'best',
        'thanks', 'thank you', 'sincerely', 'please', 'kindly', 'time',
        'scheduled', 'kindly request', 'we kindly', 'greetings'
    ]
    
    patterns = [
        # Very specific patterns first
        r"(?:Greetings from|From|Company:|Hiring Organization:)\s+\*?([A-Z][A-Za-z][A-Za-z\s&\.x\-]{2,40})\*?",
        r"(?:at|@)\s+([A-Z][A-Za-z][A-Za-z\s&\.]{2,30}?)\s+(?:for|in|is hiring|\|)",
        r"([A-Z][A-Z]+(?:\s+x\s+[A-Z][A-Za-z]+)?)\s*\|\s*",  # Pattern like "COMPANY x COMPANY |"
        r"([A-Z][A-Za-z\s&\.]{3,30})\s+(?:is\s+)?hiring",
        r"join(?:ing)?\s+([A-Z][A-Za-z\s&\.]{3,30})",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            company = match.group(1).strip().rstrip('*').rstrip('|').strip()
            
            # Validation checks
            company_lower = company.lower()
            
            # Skip if it's in the excluded list
            if company_lower in EXCLUDED_WORDS:
                continue
            
            # Skip if it's too short or too long
            if len(company) < 3 or len(company) > 50:
                continue
            
            # Skip if it's all caps with less than 3 chars (likely an acronym fragment)
            if company.isupper() and len(company) < 3:
                continue
            
            # Skip if it contains certain phrases
            if any(bad in company_lower for bad in ['the scheduled', 'your ', 'kindly', 'request']):
                continue
            
            # Must have at least one letter
            if not re.search(r'[A-Za-z]', company):
                continue
                
            return company
    
    return None


def extract_role(text: str) -> Optional[str]:
    """Extract role/position with strict validation."""
    EXCLUDED_ROLES = [
        'your', 'our', 'the', 'this', 'that', 'to', 'from', 'with',
        'request', 'kindly', 'please', 'time', 'test', 'date'
    ]
    
    patterns = [
        # Specific role patterns first
        r"(?:Position|Role|Job)(?:\s+(?:Title|Name))?:\s*([A-Z][A-Za-z0-9\s\-\/]+?)(?:\s*[\n\|]|$)",
        r"(?:for the|for|as|as a|as an)\s+(?:position of|role of)?\s*([A-Z][A-Za-z][A-Za-z0-9\s\-\/]{2,60}?)\s+(?:position|role|at|in|\(|$)",
        # Common tech roles
        r"((?:Senior|Junior|Lead|Staff|Principal)?\s*(?:Software|Backend|Frontend|Full[\s\-]?Stack|Data|Machine Learning|DevOps|Cloud)\s+(?:Engineer|Developer|Architect|Analyst|Scientist)(?:\s+[IVX0-9\-]+)?)",
        r"((?:Product|Project|Engineering|Technical|Program)\s+Manager(?:\s+[IVX0-9\-]+)?)",
        # Generic patterns (more careful)
        r"([A-Z][A-Za-z]+\s+(?:Engineer|Developer|Manager|Analyst|Designer|Architect|Specialist|Consultant)(?:\s+[IVX0-9\-]+)?)",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            role = match.group(1).strip()
            role_lower = role.lower()
            
            # Validation checks
            if role_lower in EXCLUDED_ROLES:
                continue
            
            # Length check
            if len(role) < 4 or len(role) > 80:
                continue
            
            # Skip if it's just a number
            if re.match(r'^\d+$', role):
                continue
            
            # Skip if it starts with excluded words
            if any(role_lower.startswith(word) for word in EXCLUDED_ROLES):
                continue
            
            # Must contain at least one job-related keyword
            job_keywords = [
                'engineer', 'developer', 'manager', 'analyst', 'designer',
                'architect', 'specialist', 'consultant', 'scientist', 'lead',
                'director', 'coordinator', 'administrator', 'officer'
            ]
            if not any(keyword in role_lower for keyword in job_keywords):
                continue
            
            return role
    
    return None


def extract_dates(text: str) -> Optional[str]:
    """Extract dates with better specificity."""
    date_patterns = [
        # Specific formats first
        r"\b(\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4})\b",
        r"\b((?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})\b",
        r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",
        r"\b(\d{4}[/-]\d{1,2}[/-]\d{1,2})\b"
    ]
    
    for pattern in date_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            date_str = match.group(1)
            # Clean up ordinal suffixes
            date_str = re.sub(r'(\d+)(st|nd|rd|th)\b', r'\1', date_str, flags=re.IGNORECASE)
            return date_str
    
    return None


def extract_ref_id(text: str) -> Optional[str]:
    """Extract reference ID with stricter validation."""
    patterns = [
        r"(?:Ref(?:erence)?|Job|Req(?:uisition)?|Position)(?:\s+(?:ID|Code|Number|#))?:\s*([A-Z0-9\-_]{4,})",
        r"(?:Job|Req)\s*#?\s*([A-Z0-9\-_]{4,})\b",
        r"\b(?:JDID|JRID|REQ)[:\s#]*([A-Z0-9\-_]{4,})\b"
    ]
    
    EXCLUDED_IDS = ['uest', 'your', 'the', 'and', 'or', 'for']
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            ref_id = match.group(1).strip()
            
            # Validation
            if ref_id.lower() in EXCLUDED_IDS:
                continue
                
            # Must be between 4 and 50 characters
            if not (4 <= len(ref_id) <= 50):
                continue
            
            # Must contain at least one digit or be all uppercase
            if not (re.search(r'\d', ref_id) or ref_id.isupper()):
                continue
            
            # Skip if it's too generic (like "test", "id", etc.)
            if ref_id.lower() in ['test', 'code', 'number', 'link', 'here']:
                continue
                
            return ref_id
    
    return None


def get_date_context(category: str) -> Optional[str]:
    """Get context for what the date represents."""
    mapping = {
        "INTERVIEW_SIGNAL": "interview scheduled",
        "ASSESSMENT_SIGNAL": "assessment date",
        "OFFER_SIGNAL": "joining date",
        "APPLICATION_ACK": "application received date"
    }
    return mapping.get(category)


def extract_all_data(full_text: str, category: str) -> 'ExtractedData':
    """Extract all relevant data from text based on category."""
    from schemas import ExtractedData
    
    extracted = ExtractedData()
    
    # Only extract if text is substantial enough
    if len(full_text) < 10:
        return extracted
    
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
    'glassdoor.co', 'glassdoor.com', 'indeed.com', 'linkedin.com/jobs',
    'naukri.com', 'monster.com', 'shine.com', 'instahyre.com',
    'wellfound.com', 'angel.co'
]

STRONG_URL_PATTERNS = [
    'apply', 'careers/apply', 'jobs/apply', 'job-application',
    '/job/', '/jobs/', '/jobListing', '/careers', '/positions',
    'job-details', 'job_details', 'view-job'
]

EXCLUDE_PATTERNS = [
    'unsubscribe', 'privacy', 'terms', 'feedback', 'mailto:',
    'instagram.com', 'twitter.com', 'x.com', 'facebook.com',
    'youtube.com', 'linkedin.com/company',  # Company pages, not job pages
    'play.google.com', 'apps.apple.com'  # App store links
]


def _score_url(url: str) -> int:
    """Scores a single URL based on its structure and keywords."""
    url_lower = url.lower()
    parsed_url = urlparse(url_lower)
    score = 0
    
    # First check exclusions (these override everything)
    if any(exclude in url_lower for exclude in EXCLUDE_PATTERNS):
        return -100
    
    # Check for career domains
    if any(domain in parsed_url.netloc for domain in CAREER_DOMAINS):
        score += 10
    
    # Check for job-specific paths
    if any(pattern in parsed_url.path for pattern in STRONG_URL_PATTERNS):
        score += 8
    
    # Bonus for query parameters that suggest job postings
    if any(param in parsed_url.query for param in ['job', 'position', 'role', 'vacancy']):
        score += 3
    
    # Check for tracking/redirect URLs from job sites (like Naukri)
    if 'redirect=' in url_lower or 'cm.naukri' in url_lower:
        score += 5
    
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