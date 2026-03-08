"""Memory management service."""
import json
import redis.asyncio as redis
from typing import Optional, List, Dict
from datetime import datetime, timedelta
from src.models.schemas import SessionContext, Language
from src.config import get_settings

settings = get_settings()


class MemoryService:
    """Manages session and persistent memory."""
    
    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.session_ttl = settings.session_ttl
    
    async def connect(self):
        """Initialize Redis connection."""
        self.redis_client = await redis.Redis(
            host=settings.redis_host,
            port=settings.redis_port,
            db=settings.redis_db,
            password=settings.redis_password or None,
            decode_responses=True
        )
    
    async def disconnect(self):
        """Close Redis connection."""
        if self.redis_client:
            await self.redis_client.close()
    
    async def get_session(self, session_id: str) -> Optional[SessionContext]:
        """Retrieve session context."""
        key = f"session:{session_id}"
        data = await self.redis_client.get(key)
        if data:
            return SessionContext(**json.loads(data))
        return None
    
    async def save_session(self, context: SessionContext):
        """Save session context with TTL."""
        key = f"session:{context.session_id}"
        context.updated_at = datetime.utcnow()
        await self.redis_client.setex(
            key,
            self.session_ttl,
            json.dumps(context.model_dump(), default=str)
        )
    
    async def delete_session(self, session_id: str):
        """Delete session."""
        key = f"session:{session_id}"
        await self.redis_client.delete(key)
    
    async def add_conversation_turn(
        self, 
        session_id: str, 
        role: str, 
        content: str
    ):
        """Add conversation turn to history."""
        context = await self.get_session(session_id)
        if context:
            context.conversation_history.append({
                "role": role,
                "content": content,
                "timestamp": datetime.utcnow().isoformat()
            })
            # Keep only last 10 turns for context window
            context.conversation_history = context.conversation_history[-10:]
            await self.save_session(context)
    
    async def get_patient_summary(self, patient_id: str) -> Dict:
        """Get patient summary from persistent storage."""
        # In production, query PostgreSQL
        # For now, return cached summary from Redis
        key = f"patient:{patient_id}:summary"
        data = await self.redis_client.get(key)
        if data:
            return json.loads(data)
        return {
            "past_appointments": [],
            "preferences": {},
            "language": "en"
        }
    
    async def save_patient_preference(
        self, 
        patient_id: str, 
        language: Language
    ):
        """Save patient language preference."""
        key = f"patient:{patient_id}:language"
        await self.redis_client.set(key, language.value)
    
    async def get_patient_language(self, patient_id: str) -> Optional[Language]:
        """Get patient's preferred language."""
        key = f"patient:{patient_id}:language"
        lang = await self.redis_client.get(key)
        if lang:
            return Language(lang)
        return None
    
    async def acquire_slot_lock(
        self, 
        doctor_id: str, 
        slot_time: datetime
    ) -> bool:
        """Acquire lock for appointment slot."""
        key = f"lock:slot:{doctor_id}:{slot_time.isoformat()}"
        # Try to set lock with 60 second expiry
        result = await self.redis_client.set(
            key, 
            "locked", 
            nx=True, 
            ex=60
        )
        return result is not None
    
    async def release_slot_lock(
        self, 
        doctor_id: str, 
        slot_time: datetime
    ):
        """Release slot lock."""
        key = f"lock:slot:{doctor_id}:{slot_time.isoformat()}"
        await self.redis_client.delete(key)


# Global instance
memory_service = MemoryService()
