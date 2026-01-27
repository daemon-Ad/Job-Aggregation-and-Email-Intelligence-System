"""
PostgreSQL database operations with deduplication
"""
import asyncio
import json
from datetime import datetime, timezone
from typing import Dict
import asyncpg
from utils import log, url_hash
from config import Config

class Database:
    def __init__(self, apply_link_queue: asyncio.Queue):
        """
        Initialize database
        
        Args:
            apply_link_queue: Queue to get apply links from
        """
        self.apply_link_queue = apply_link_queue
        self.pool = None
        self.stats_cache = {"total_jobs": 0, "unique_urls": 0}
    
    async def connect(self):
        """Create database connection pool"""
        try:
            self.pool = await asyncpg.create_pool(
                host=Config.DB_HOST,
                port=Config.DB_PORT,
                database=Config.DB_NAME,
                user=Config.DB_USER,
                password=Config.DB_PASSWORD,
                min_size=2,
                max_size=10
            )
            log("✅ Database connection pool created")
            await self._load_stats()
        except Exception as e:
            log(f"❌ Database connection failed: {e}")
            raise
    
    async def _load_stats(self):
        """Load current database statistics"""
        try:
            async with self.pool.acquire() as conn:
                count = await conn.fetchval("SELECT COUNT(*) FROM opportunities")
                self.stats_cache["total_jobs"] = count
                self.stats_cache["unique_urls"] = count
                log(f"📊 Loaded {count} existing jobs from database")
        except Exception as e:
            log(f"⚠️  Could not load stats: {e}")
    
    async def is_duplicate(self, apply_url: str) -> bool:
        """
        Check if URL already exists in database
        
        Args:
            apply_url: URL to check
        
        Returns:
            True if duplicate, False otherwise
        """
        try:
            async with self.pool.acquire() as conn:
                exists = await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM opportunities WHERE apply_url = $1)",
                    apply_url
                )
                return exists
        except Exception as e:
            log(f"❌ Error checking duplicate: {e}")
            return False
    
    async def add_job(self, job_data: Dict) -> bool:
        """
        Add job to database
        
        Args:
            job_data: Job data dictionary
        
        Returns:
            True if added, False if duplicate or error
        """
        apply_url = job_data["apply_url"]
        url_id = url_hash(apply_url)
        
        try:
            async with self.pool.acquire() as conn:
                # The new INSERT statement uses the generic columns
                await conn.execute(
                    """
                    INSERT INTO opportunities 
                    (id, job_url, apply_url, link_text, score, reasons, 
                     source_type, source_id, metadata, discovered_at)
                    VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    ON CONFLICT (apply_url) DO NOTHING
                    """,
                    url_id,
                    job_data["job_url"],
                    apply_url,
                    job_data["link_text"],
                    job_data["score"],
                    json.dumps(job_data.get("reasons", [])),
                    'telegram',  # Hardcoded source_type
                    str(job_data["source_message"]["message_id"]),  # Generic source_id
                    job_data["source_message"].get("chat_title"),   # Generic metadata
                    datetime.now(timezone.utc)
                )
                
                # Check if actually inserted
                inserted = await conn.fetchval(
                    "SELECT EXISTS(SELECT 1 FROM opportunities WHERE id = $1)",
                    url_id
                )
                
                if inserted:
                    self.stats_cache["total_jobs"] += 1
                    self.stats_cache["unique_urls"] += 1
                    return True
                
                return False
        
        except Exception as e:
            log(f"❌ Error adding job to database: {e}")
            return False
    
    async def run(self):
        """Main database worker loop"""
        log("💾 Database worker started")
        
        while True:
            try:
                link_data = await self.apply_link_queue.get()
                
                added = await self.add_job(link_data)
                
                if added:
                    log(f"💾 Saved to DB: {link_data['apply_url']} (score: {link_data['score']})")
                else:
                    log(f"🔄 Duplicate skipped: {link_data['apply_url']}")
                
                self.apply_link_queue.task_done()
            
            except Exception as e:
                log(f"❌ Error in database worker: {e}")
                self.apply_link_queue.task_done()
    
    def get_stats(self) -> Dict:
        """Get database statistics"""
        return self.stats_cache
    
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            log("🛑 Database connection pool closed")

