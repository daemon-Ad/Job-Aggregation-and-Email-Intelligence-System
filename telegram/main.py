"""
Main pipeline orchestrator
"""
import asyncio
from config import Config
from utils import log
from link_extractor import extract_freshersdunia_urls
from telegram_listener import TelegramListener
from scraper import ScraperWorker
from database import Database

# Queues
message_queue = asyncio.Queue()
job_url_queue = asyncio.Queue()
apply_link_queue = asyncio.Queue()


async def link_extractor_worker():
    """Extract job URLs from telegram messages"""
    log("🔗 Link Extractor worker started")
    
    while True:
        try:
            message = await message_queue.get()
            text = message.get("text", "")
            
            urls = extract_freshersdunia_urls(text)
            
            if urls:
                log(f"🔍 Found {len(urls)} job URL(s) in message {message['message_id']}")
                for url in urls:
                    await job_url_queue.put({
                        "url": url,
                        "source_message": message
                    })
            else:
                log(f"⚠️  No job URLs in message {message['message_id']}")
            
            message_queue.task_done()
        
        except Exception as e:
            log(f"❌ Error in link extractor: {e}")


async def stats_reporter(database: Database):
    """Report pipeline statistics periodically"""
    while True:
        await asyncio.sleep(Config.STATS_INTERVAL)
        
        db_stats = database.get_stats()
        
        stats = f"""
📊 Pipeline Statistics:
- Messages in queue: {message_queue.qsize()}
- Job URLs in queue: {job_url_queue.qsize()}
- Apply links in queue: {apply_link_queue.qsize()}
- Total jobs saved: {db_stats['total_jobs']}
- Unique URLs: {db_stats['unique_urls']}
        """
        log(stats.strip())


async def main():
    """Main entry point"""
    log("🚀 Starting Job Aggregation Pipeline")
    log(f"📋 Config: {Config.NUM_SCRAPER_WORKERS} scrapers, {Config.SCRAPE_DELAY}s delay")
    
    # Initialize components
    telegram_listener = TelegramListener(message_queue)
    database = Database(apply_link_queue)
    
    # Connect to database
    await database.connect()
    
    scrapers = [
        ScraperWorker(i, job_url_queue, apply_link_queue)
        for i in range(1, Config.NUM_SCRAPER_WORKERS + 1)
    ]
    
    # Start all workers
    tasks = [
        asyncio.create_task(telegram_listener.start()),
        asyncio.create_task(link_extractor_worker()),
        *[asyncio.create_task(scraper.run()) for scraper in scrapers],
        asyncio.create_task(database.run()),
        asyncio.create_task(stats_reporter(database)),
    ]
    
    log("✅ All workers started. Pipeline is running...")
    
    try:
        await asyncio.gather(*tasks)
    except KeyboardInterrupt:
        log("🛑 Shutting down pipeline...")
        await telegram_listener.stop()
        await database.close()
        
        db_stats = database.get_stats()
        log(f"📊 Final: {db_stats['total_jobs']} jobs collected")


if __name__ == "__main__":
    asyncio.run(main())

