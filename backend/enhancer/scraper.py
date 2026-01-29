# backend/enhancer/scraper.py
import httpx
import re
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from typing import Optional, Dict, Any


async def enhance_job_details(url: str) -> dict:
    """
    Extract job details from a given URL by scraping the page.
    Uses intelligent generic extraction for all platforms.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
    except httpx.HTTPError as e:
        raise Exception(f"Failed to fetch URL: {str(e)}")
    
    soup = BeautifulSoup(response.text, "lxml")
    
    # Initialize data structure
    data = {
        "company": None,
        "position": None,
        "source": urlparse(url).netloc,
        "applyUrl": url,
        "jobId": None,
        "url": url,
        "metadata": {}
    }
    
    # Use generic extraction for all platforms
    data = extract_generic(soup, url, data)
    
    # Add additional metadata safely
    if soup.title and soup.title.string:
        data["metadata"]["title"] = soup.title.string.strip()
    else:
        data["metadata"]["title"] = ""
    
    data["metadata"]["url_domain"] = urlparse(url).netloc
    
    # Try to extract additional metadata from meta tags
    try:
        additional_meta = extract_meta_tags(soup)
        data["metadata"].update(additional_meta)
    except Exception:
        pass  # Ignore metadata extraction errors
    
    return data


def extract_generic(soup: BeautifulSoup, url: str, data: dict) -> dict:
    """
    Generic extraction that works for ANY job posting platform.
    Uses multiple strategies to find job information.
    """
    # Extract company
    data["company"] = extract_company(soup)
    
    # Extract position/title
    data["position"] = extract_position(soup)
    
    # Extract location (store in metadata)
    location = extract_location(soup)
    if location:
        data["metadata"]["location"] = location
    
    # Extract job ID from URL or page content
    data["jobId"] = extract_job_id(soup, url)
    
    return data


def extract_company(soup: BeautifulSoup) -> Optional[str]:
    """
    Try multiple strategies to extract company name.
    """
    # Strategy 1: Common class names and data attributes
    selectors = [
        # Common class patterns
        '.company-name', '.company', '.employer-name', '.employer',
        '[class*="company"]', '[class*="employer"]', '[class*="organization"]',
        # Workday specific
        '[data-automation-id="jobPostingCompanyName"]',
        # Greenhouse
        '.company-name',
        # Lever
        '.main-header-text',
        # LinkedIn
        '.jobs-unified-top-card__company-name a',
        '.jobs-unified-top-card__company-name',
        # Generic headers
        'h2.company', 'h3.company', 'span.company',
    ]
    
    for selector in selectors:
        try:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if text and len(text) > 0:
                    return text
        except Exception:
            continue
    
    # Strategy 2: Meta tags
    meta_tags = [
        ('meta', {'property': 'og:site_name'}),
        ('meta', {'name': 'og:site_name'}),
        ('meta', {'property': 'twitter:site'}),
        ('meta', {'name': 'company'}),
        ('meta', {'name': 'author'}),
    ]
    
    for tag_name, attrs in meta_tags:
        try:
            tag = soup.find(tag_name, attrs)
            if tag and tag.get('content'):
                content = tag.get('content').strip()
                if content:
                    # Clean up Twitter handle if present
                    content = content.lstrip('@')
                    return content
        except Exception:
            continue
    
    # Strategy 3: Look for company in structured data (JSON-LD)
    try:
        for script in soup.find_all('script', type='application/ld+json'):
            import json
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    if 'hiringOrganization' in data:
                        org = data['hiringOrganization']
                        if isinstance(org, dict) and 'name' in org:
                            return org['name']
                    if 'name' in data and 'JobPosting' in str(data.get('@type', '')):
                        # Company might be in parent context
                        continue
            except:
                continue
    except Exception:
        pass
    
    return None


def extract_position(soup: BeautifulSoup) -> Optional[str]:
    """
    Try multiple strategies to extract job position/title.
    """
    # Strategy 1: Common selectors
    selectors = [
        # Common heading patterns
        'h1', 'h1.job-title', 'h1[class*="title"]', 'h1[class*="position"]',
        # Workday
        '[data-automation-id="jobPostingHeader"]',
        'h2[data-automation-id]',
        # Greenhouse
        '.app-title',
        # Lever  
        '.posting-headline h2',
        # LinkedIn
        '.jobs-unified-top-card__job-title',
        'h2.jobs-unified-top-card__job-title',
        # Generic patterns
        '[class*="job-title"]', '[class*="position-title"]',
        '[class*="posting-title"]', '[class*="role-title"]',
        'h2[class*="title"]', 'h3[class*="title"]',
    ]
    
    for selector in selectors:
        try:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if text and len(text) > 0 and len(text) < 200:  # Reasonable title length
                    return text
        except Exception:
            continue
    
    # Strategy 2: Meta tags
    meta_tags = [
        ('meta', {'property': 'og:title'}),
        ('meta', {'name': 'og:title'}),
        ('meta', {'property': 'twitter:title'}),
        ('meta', {'name': 'title'}),
    ]
    
    for tag_name, attrs in meta_tags:
        try:
            tag = soup.find(tag_name, attrs)
            if tag and tag.get('content'):
                content = tag.get('content').strip()
                if content:
                    # Often og:title includes company name, try to clean it
                    # e.g., "Software Engineer - Google" -> "Software Engineer"
                    parts = re.split(r'\s*[-|@]\s*', content)
                    return parts[0].strip() if parts else content
        except Exception:
            continue
    
    # Strategy 3: Page title as last resort
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
        # Split by common separators
        parts = re.split(r'\s*[-|@]\s*', title)
        if parts:
            return parts[0].strip()
    
    return None


def extract_location(soup: BeautifulSoup) -> Optional[str]:
    """
    Try to extract job location.
    """
    selectors = [
        # Common patterns
        '.location', '[class*="location"]', '[data-automation-id*="location"]',
        # Workday
        '[data-automation-id="jobPostingLocation"]',
        # Greenhouse
        '.location',
        # Lever
        '.location',
        # LinkedIn
        '.jobs-unified-top-card__job-location',
        '.jobs-unified-top-card__bullet',
        # Generic
        'span[class*="location"]', 'div[class*="location"]',
        '[itemprop="jobLocation"]',
    ]
    
    for selector in selectors:
        try:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if text and len(text) > 0:
                    return text
        except Exception:
            continue
    
    return None


def extract_job_id(soup: BeautifulSoup, url: str) -> Optional[str]:
    """
    Extract job ID from URL or page content using multiple patterns.
    """
    # Strategy 1: Common URL patterns
    url_patterns = [
        # Workday: ends with job ID after last underscore
        r'_([A-Z0-9]+)$',
        r'/([A-Z]{2}\d+)$',
        # General patterns
        r'job[_-]?id[=/:]([a-zA-Z0-9\-_]+)',
        r'jid[=/:]([a-zA-Z0-9\-_]+)',
        r'gh_jid=(\d+)',  # Greenhouse
        r'req[_-]?id[=/:]([a-zA-Z0-9\-_]+)',
        r'requisition[=/:]([a-zA-Z0-9\-_]+)',
        r'/jobs?/([a-zA-Z0-9\-_]+)$',
        r'/([a-f0-9\-]{36})',  # UUID format (Lever)
        r'view/(\d+)',  # LinkedIn
    ]
    
    for pattern in url_patterns:
        match = re.search(pattern, url, re.IGNORECASE)
        if match:
            job_id = match.group(1)
            # Validate it's not too long or too short
            if 3 <= len(job_id) <= 50:
                return job_id
    
    # Strategy 2: Look for job ID in page content
    selectors = [
        '[data-automation-id="jobPostingId"]',
        '[class*="job-id"]', '[class*="requisition"]',
        '.job-id', '.requisition-id',
    ]
    
    for selector in selectors:
        try:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                # Try to extract ID from text like "Job ID: 12345"
                match = re.search(r'[:\s#]+([a-zA-Z0-9\-_]+)', text)
                if match:
                    return match.group(1).strip()
                # Or use the whole text if it looks like an ID
                if text and 3 <= len(text) <= 50:
                    return text
        except Exception:
            continue
    
    # Strategy 3: Search in page text
    try:
        body_text = soup.get_text()[:5000]  # First 5000 chars only
        
        patterns = [
            r'Job ID[:\s#]+([a-zA-Z0-9\-_]+)',
            r'Requisition ID[:\s#]+([a-zA-Z0-9\-_]+)',
            r'Job Number[:\s#]+([a-zA-Z0-9\-_]+)',
            r'Position ID[:\s#]+([a-zA-Z0-9\-_]+)',
            r'Req\.?\s*#?\s*:?\s*([a-zA-Z0-9\-_]+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, body_text, re.IGNORECASE)
            if match:
                job_id = match.group(1).strip()
                if 3 <= len(job_id) <= 50:
                    return job_id
    except Exception:
        pass
    
    return None


def extract_meta_tags(soup: BeautifulSoup) -> Dict[str, Any]:
    """Extract useful metadata from meta tags."""
    metadata = {}
    
    # Common meta tags to extract
    meta_mappings = {
        'og:description': 'description',
        'description': 'description',
        'og:image': 'image_url',
        'og:type': 'page_type',
        'keywords': 'keywords',
    }
    
    for meta_property, key in meta_mappings.items():
        try:
            # Try property attribute
            meta_tag = soup.find('meta', property=meta_property)
            if not meta_tag:
                # Try name attribute
                meta_tag = soup.find('meta', attrs={'name': meta_property})
            
            if meta_tag and meta_tag.get('content'):
                content = meta_tag.get('content')
                if content:
                    metadata[key] = content.strip()
        except Exception:
            continue
    
    return metadata
