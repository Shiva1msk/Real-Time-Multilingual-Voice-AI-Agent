"""Background worker for outbound campaigns."""
import asyncio
from datetime import datetime
from celery import Celery
from src.services.voice import voice_service
from src.agent.core import voice_agent
from src.models.schemas import Language
from src.config import get_settings

settings = get_settings()

# Celery app
celery_app = Celery(
    "campaign_worker",
    broker=f"redis://{settings.redis_host}:{settings.redis_port}/{settings.redis_db}",
    backend=f"redis://{settings.redis_host}:{settings.redis_port}/{settings.redis_db}"
)


@celery_app.task
def initiate_outbound_call(patient_id: str, campaign_type: str, language: str):
    """
    Initiate an outbound call to a patient.
    
    Args:
        patient_id: Patient identifier
        campaign_type: Type of campaign (reminder, followup)
        language: Patient's preferred language
    """
    asyncio.run(_make_outbound_call(patient_id, campaign_type, language))


async def _make_outbound_call(patient_id: str, campaign_type: str, language: str):
    """Execute outbound call logic."""
    lang_enum = Language(language)
    
    # Generate initial message based on campaign type
    if campaign_type == "reminder":
        initial_messages = {
            "en": "Hello! This is a reminder about your upcoming appointment. Would you like to confirm or reschedule?",
            "hi": "नमस्ते! यह आपकी आगामी नियुक्ति के बारे में एक अनुस्मारक है। क्या आप पुष्टि करना या पुनर्निर्धारित करना चाहेंगे?",
            "ta": "வணக்கம்! இது உங்கள் வரவிருக்கும் சந்திப்பு பற்றிய நினைவூட்டல். நீங்கள் உறுதிப்படுத்த அல்லது மாற்றியமைக்க விரும்புகிறீர்களா?"
        }
    else:  # followup
        initial_messages = {
            "en": "Hello! This is a follow-up call. How are you feeling after your last visit?",
            "hi": "नमस्ते! यह एक अनुवर्ती कॉल है। आपकी पिछली यात्रा के बाद आप कैसा महसूस कर रहे हैं?",
            "ta": "வணக்கம்! இது ஒரு பின்தொடர்தல் அழைப்பு. உங்கள் கடைசி வருகைக்குப் பிறகு நீங்கள் எப்படி உணர்கிறீர்கள்?"
        }
    
    initial_text = initial_messages.get(language, initial_messages["en"])
    
    # Synthesize initial message
    audio, _ = await voice_service.synthesize(initial_text, lang_enum)
    
    # In production, this would:
    # 1. Place call via telephony API (Twilio, etc.)
    # 2. Play initial message
    # 3. Listen for response
    # 4. Process through agent
    # 5. Continue conversation until completion
    
    print(f"Outbound call initiated for patient {patient_id}")
    print(f"Campaign: {campaign_type}, Language: {language}")
    print(f"Initial message: {initial_text}")


@celery_app.task
def schedule_campaign(campaign_id: str, patient_ids: list, campaign_type: str):
    """
    Schedule a campaign for multiple patients.
    
    Args:
        campaign_id: Campaign identifier
        patient_ids: List of patient IDs
        campaign_type: Type of campaign
    """
    for patient_id in patient_ids:
        # In production, get patient's preferred language from DB
        language = "en"
        
        # Queue individual call
        initiate_outbound_call.delay(patient_id, campaign_type, language)
    
    print(f"Campaign {campaign_id} scheduled for {len(patient_ids)} patients")


if __name__ == "__main__":
    # Start worker
    celery_app.worker_main([
        "worker",
        "--loglevel=info",
        "--concurrency=4"
    ])
