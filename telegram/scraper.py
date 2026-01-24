"""
Web scraper for job application links
"""
import asyncio
from typing import List, Dict
from utils import log
from config import Config

# Import your existing scraper function
from httpx_find import extract_apply_links

class ScraperWorker:
    def __init__(
        self, 
        worker_id: int, 
        job_url_queue: asyncio.Queue,
        apply_link_queue: asyncio.Queue
    ):
        """
        Initialize scraper worker
        
        Args:
            worker_id: Unique ID for this worker
            job_url_queue: Queue to get job URLs from
            apply_link_queue: Queue to put scraped links to
        """
        self.worker_id = worker_id
        self.job_url_queue = job_url_queue
        self.apply_link_queue = apply_link_queue
    
    async def run(self):
        """Main worker loop"""
        log(f"🕷️  Scraper worker #{self.worker_id} started")
        
        while True:
            try:
                job_data = await self.job_url_queue.get()
                url = job_data["url"]
                
                log(f"[Worker-{self.worker_id}] 🌐 Scraping: {url}")
                
                # Use your existing scraper
                apply_links = await extract_apply_links(
                    url, 
                    top_n=Config.TOP_LINKS_TO_EXTRACT
                )
                
                if apply_links:
                    log(f"[Worker-{self.worker_id}] ✅ Found {len(apply_links)} apply link(s)")
                    
                    for link in apply_links:
                        await self.apply_link_queue.put({
                            "job_url": url,
                            "apply_url": link["url"],
                            "link_text": link["text"],
                            "score": link["score"],
                            "reasons": link.get("reasons", []),
                            "source_message": job_data["source_message"]
                        })
                else:
                    log(f"[Worker-{self.worker_id}] ⚠️  No apply links for {url}")
                
                self.job_url_queue.task_done()
                
                # Rate limiting
                await asyncio.sleep(Config.SCRAPE_DELAY)
            
            except Exception as e:
                log(f"❌ Error in scraper worker {self.worker_id}: {e}")
                self.job_url_queue.task_done()

