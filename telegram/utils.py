"""
Utility functions
"""
import hashlib
from datetime import datetime
from pathlib import Path
from config import Config

def log(message: str):
    """Simple logger with timestamp"""
    timestamp = datetime.now().isoformat()
    log_line = f"[{timestamp}] {message}"
    print(log_line)
    
    with Config.LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(log_line + "\n")

def url_hash(url: str) -> str:
    """Generate MD5 hash for URL deduplication"""
    return hashlib.md5(url.encode()).hexdigest()

