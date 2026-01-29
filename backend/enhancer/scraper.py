# backend/enhancer/scraper.py
import httpx
from bs4 import BeautifulSoup
from urllib.parse import urlparse

async def enhance_job_details(url: str) -> dict:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
        response = await client.get(url, headers=headers)
        response.raise_for_status()

    soup = BeautifulSoup(response.text, "lxml")
    
    # This is where we will replicate the logic from content.js
    # For now, let's just implement a generic fallback
    
    data = {
        "company": None,
        "position": None,
        "source": urlparse(url).netloc,
        "applyUrl": url,
        "jobId": None,
        "url": url,
        "metadata": {"title": soup.title.string if soup.title else ""}
    }

    # Example of porting logic for a specific site (e.g., Greenhouse)
    if "greenhouse.io" in url:
        data["company"] = soup.find(class_="company-name").get_text(strip=True) if soup.find(class_="company-name") else None
        data["position"] = soup.find(class_="app-title").get_text(strip=True) if soup.find(class_="app-title") else None
    
    # We will add more platform-specific logic here later

    return data
