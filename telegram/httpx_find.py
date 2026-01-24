import httpx
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import asyncio
import sys
import re

# Known career platforms (BONUS points, not required)
CAREER_DOMAINS = [
    'lever.co', 'greenhouse.io', 'workday.com', 'taleo.net',
    'myworkdayjobs.com', 'smartrecruiters.com', 'icims.com',
    'brassring.com', 'joinsuperset.com', 'oraclecloud.com',
    'fa.em2.oraclecloud', 'bamboohr.com', 'jobvite.com',
    'recruiterbox.com', 'workable.com', 'careers.', 'jobs.',
    'apply.', 'talent.', 'recruit'
]

# Strong URL patterns (work for any domain)
STRONG_URL_PATTERNS = [
    'apply', 'application', 'careers/apply', 'jobs/apply',
    'recruitment', 'join', 'signup', 'register',
    'jobprofile', 'candidateportal', 'candidate',
    'job-application', 'apply-now', 'career-opportunities'
]

# Medium URL patterns
MEDIUM_URL_PATTERNS = [
    'career', 'jobs', 'hiring', 'vacancy', 'position',
    'opening', 'jobid', 'jobdetails', 'job-details'
]

# Exclude domains
EXCLUDE_DOMAINS = ['freshersdunia.in', 'linkedin.com/sharing']

# Social/sharing patterns
EXCLUDE_PATTERNS = [
    'facebook.com', 'twitter.com', 'linkedin.com/sharing',
    'instagram.com', 'whatsapp.com', 'telegram.me',
    'javascript:', 'mailto:', 'pinterest.com', 'share.php',
    'intent/tweet', 'shareaholic', 'addthis', 'wikipedia'
]

# Strong text patterns
STRONG_TEXT_PATTERNS = [
    r'\bapply\s*now\b',
    r'\bapply\s*here\b',
    r'\bapply\s*online\b',
    r'\bsubmit\s*application\b',
    r'\bjoin\s*us\b',
    r'\bregister\s*now\b',
]

# Medium text patterns
MEDIUM_TEXT_PATTERNS = [
    r'\bclick\s*here\b',
    r'\bapply\b',
    r'\bregister\b',
    r'\bjoin\b',
]


def is_valid_application_link(url: str, source_url: str) -> tuple[bool, int, list]:
    """
    Domain-agnostic link validation with multi-tier scoring.
    Returns: (is_valid, score, reasons)
    """
    url_lower = url.lower()
    parsed = urlparse(url)
    domain = parsed.netloc
    path = parsed.path.lower()
    source_domain = urlparse(source_url).netloc
    
    score = 0
    reasons = []
    
    # === EXCLUSIONS (Hard Filter) ===
    
    # Exclude internal job listing sites
    if any(exclude in domain for exclude in EXCLUDE_DOMAINS):
        return False, -100, ["Excluded domain (job listing aggregator)"]
    
    # Exclude social/sharing links
    if any(pattern in url_lower for pattern in EXCLUDE_PATTERNS):
        return False, -100, ["Social/sharing link"]
    
    # Exclude anchor-only links (same page navigation)
    if parsed.fragment and not path.strip('/'):
        return False, -100, ["Anchor link (same page)"]
    
    # Exclude empty or invalid URLs
    if not domain or not path or path == '/':
        return False, -100, ["Invalid or homepage URL"]
    
    # === SCORING (Multi-tier) ===
    
    # TIER 1: Known career platforms (+10)
    for career_domain in CAREER_DOMAINS:
        if career_domain in domain:
            score += 10
            reasons.append(f"✓ Known career platform: {career_domain}")
            break
    
    # TIER 2: Strong URL patterns (+8)
    for pattern in STRONG_URL_PATTERNS:
        if pattern in path or pattern in url_lower:
            score += 8
            reasons.append(f"✓ Strong URL pattern: '{pattern}'")
            break
    
    # TIER 3: Medium URL patterns (+4)
    if score < 5:  # Only if no strong pattern found
        for pattern in MEDIUM_URL_PATTERNS:
            if pattern in path:
                score += 4
                reasons.append(f"✓ Medium URL pattern: '{pattern}'")
                break
    
    # TIER 4: External link (+3)
    if domain != source_domain:
        score += 3
        reasons.append("✓ External link (different domain)")
    
    # TIER 5: Has query parameters (often job IDs) (+2)
    if parsed.query:
        # Check for job-related parameters
        query_lower = parsed.query.lower()
        if any(x in query_lower for x in ['job', 'position', 'id', 'req', 'vacancy']):
            score += 2
            reasons.append("✓ Has job-related parameters")
    
    # TIER 6: HTTPS (+1)
    if parsed.scheme == 'https':
        score += 1
        reasons.append("✓ Secure link (HTTPS)")
    
    # Must have at least some positive score to be valid
    is_valid = score > 0
    
    return is_valid, score, reasons


def score_link_text(text: str) -> tuple[int, list]:
    """Score link based on text content."""
    score = 0
    reasons = []
    text_lower = text.lower().strip()
    
    if not text_lower:
        return 0, []
    
    # Strong text patterns (+5)
    for pattern in STRONG_TEXT_PATTERNS:
        if re.search(pattern, text_lower):
            score += 5
            reasons.append(f"✓ Strong text: matches '{pattern}'")
            break
    
    # Medium text patterns (+2)
    if score < 5:
        for pattern in MEDIUM_TEXT_PATTERNS:
            if re.search(pattern, text_lower):
                score += 2
                reasons.append(f"✓ Medium text: matches '{pattern}'")
                break
    
    # Bonus: Short action text (+1)
    if 3 < len(text_lower) < 25:
        score += 1
        reasons.append("✓ Concise action text")
    
    return score, reasons


def score_context(a_tag, how_to_apply_section) -> tuple[int, list]:
    """Score based on context (position in page)."""
    score = 0
    reasons = []
    
    # Check if link is after "How To Apply" section
    if how_to_apply_section:
        # Simple heuristic: check parent elements
        parents = [p.name for p in a_tag.parents]
        apply_parents = [p.name for p in how_to_apply_section.parents]
        
        # If the link appears after the heading in DOM
        all_elements = list(how_to_apply_section.find_all_next())
        if a_tag in all_elements[:50]:  # Within next 50 elements
            score += 6
            reasons.append("✓ Appears after 'How To Apply' section")
    
    # Check parent element context
    parent = a_tag.parent
    if parent:
        parent_text = parent.get_text(strip=True).lower()
        if any(keyword in parent_text for keyword in ['apply', 'application', 'registration', 'join']):
            score += 3
            reasons.append("✓ In application-related context")
    
    return score, reasons


async def extract_apply_links(url: str, top_n: int = 2):
    """
    Extract top N application links using domain-agnostic multi-tier scoring.
    """
    async with httpx.AsyncClient(
        timeout=15,
        headers={"User-Agent": "JobBot/1.0"},
        follow_redirects=True
    ) as client:
        try:
            r = await client.get(url)
            r.raise_for_status()
        except Exception as e:
            print(f"❌ Error fetching URL: {e}")
            return []

    soup = BeautifulSoup(r.text, "lxml")
    
    # Find article/content area
    article = (soup.find("article", class_="page-content-single") or 
               soup.find("article") or 
               soup.find("main") or 
               soup)
    
    # Find "How To Apply" section
    how_to_apply_section = None
    for tag in article.find_all(["h1", "h2", "h3", "h4", "h5", "strong", "b"]):
        tag_text = tag.get_text(strip=True).lower()
        if "how to apply" in tag_text or "apply now" in tag_text:
            how_to_apply_section = tag
            break
    
    candidates = []
    seen_urls = set()
    
    # Extract and score all links
    for a_tag in article.find_all("a", href=True):
        href = a_tag["href"].strip()
        
        # Skip empty hrefs
        if not href:
            continue
        
        # Convert to absolute URL
        if href.startswith("http"):
            absolute_url = href
        else:
            absolute_url = urljoin(url, href)
        
        # Skip duplicates
        if absolute_url in seen_urls:
            continue
        seen_urls.add(absolute_url)
        
        link_text = a_tag.get_text(strip=True)
        
        # Multi-tier scoring
        is_valid, url_score, url_reasons = is_valid_application_link(absolute_url, url)
        
        if not is_valid:
            continue
        
        text_score, text_reasons = score_link_text(link_text)
        context_score, context_reasons = score_context(a_tag, how_to_apply_section)
        
        # Total score
        total_score = url_score + text_score + context_score
        all_reasons = url_reasons + text_reasons + context_reasons
        
        candidates.append({
            "url": absolute_url,
            "text": link_text,
            "score": total_score,
            "reasons": all_reasons,
            "breakdown": {
                "url": url_score,
                "text": text_score,
                "context": context_score
            }
        })
    
    # Sort by score
    candidates.sort(key=lambda x: x["score"], reverse=True)
    
    return candidates[:top_n]


async def main():
    if len(sys.argv) < 2:
        print("Usage: python3 httpx_find.py <URL>")
        print("Example: python3 httpx_find.py 'https://example.com/job-post'")
        sys.exit(1)
    
    url = sys.argv[1]
    
    print(f"🔍 Analyzing: {url}\n")
    
    top_links = await extract_apply_links(url, top_n=3)
    
    if not top_links:
        print("❌ No application links found\n")
        return
    
    print(f"✅ Top {len(top_links)} Application Link(s):\n")
    
    for i, link in enumerate(top_links, 1):
        print(f"{'='*70}")
        print(f"Rank #{i} | Total Score: {link['score']}")
        print(f"{'='*70}")
        print(f"URL:  {link['url']}")
        print(f"Text: '{link['text']}'")
        print(f"\nScore Breakdown:")
        print(f"  • URL Score:     {link['breakdown']['url']}")
        print(f"  • Text Score:    {link['breakdown']['text']}")
        print(f"  • Context Score: {link['breakdown']['context']}")
        print(f"\nReasons:")
        for reason in link['reasons']:
            print(f"  {reason}")
        print()
    
    return top_links[0]['url'] if top_links else None


if __name__ == "__main__":
    asyncio.run(main())
