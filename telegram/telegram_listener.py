"""
Telegram message listener
"""
import asyncio
from datetime import timezone
from telethon import TelegramClient, events
from config import Config
from utils import log

class TelegramListener:
    def __init__(self, message_queue: asyncio.Queue):
        """
        Initialize Telegram listener
        
        Args:
            message_queue: Queue to put incoming messages
        """
        self.message_queue = message_queue
        self.client = TelegramClient(
            Config.TG_SESSION_NAME,
            Config.TG_API_ID,
            Config.TG_API_HASH
        )
    
    async def start(self):
        """Start listening to telegram messages"""
        log("🎧 Telegram Listener starting...")
        
        @self.client.on(events.NewMessage(chats=Config.TARGET_CHAT_ID))
        async def handler(event):
            msg = event.message
            
            data = {
                "chat_id": event.chat_id,
                "chat_title": event.chat.title if event.chat else None,
                "message_id": msg.id,
                "sender_id": msg.sender_id,
                "date": msg.date.astimezone(timezone.utc).isoformat() if msg.date else None,
                "text": msg.text or msg.raw_text,
                "has_media": bool(msg.media),
                "views": msg.views,
                "forwards": msg.forwards,
            }
            
            log(f"📨 New message: ID={msg.id}")
            await self.message_queue.put(data)
        
        await self.client.start()
        log(f"✅ Listening to: {Config.TARGET_CHAT_ID}")
        await self.client.run_until_disconnected()
    
    async def stop(self):
        """Stop the telegram client"""
        await self.client.disconnect()
        log("🛑 Telegram listener stopped")


