import os
from pathlib import Path

class Config:
    # Telegram
    TG_API_ID = int(os.getenv("TG_API_ID"))
    TG_API_HASH = os.getenv("TG_API_HASH")
    TG_SESSION_NAME = "session"
    TARGET_CHAT_ID = -1002346476310  # Change as needed
    
    # Pipeline
    NUM_SCRAPER_WORKERS = 3
    SCRAPE_DELAY = 2  # seconds between scrapes
    STATS_INTERVAL = 60  # seconds
    
    # Database
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", 5433))
    DB_NAME = os.getenv("DB_NAME", "job_tracker")
    DB_USER = os.getenv("DB_USER", "job_user")
    DB_PASSWORD = os.getenv("DB_PASSWORD")

    # Logging
    LOG_FILE = Path("pipeline.log")
    
    # Scraper
    TOP_LINKS_TO_EXTRACT = 2
