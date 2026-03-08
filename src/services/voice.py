"""Voice processing services."""
import asyncio
import time
from typing import Optional, Tuple
from deepgram import DeepgramClient, PrerecordedOptions, LiveOptions
from elevenlabs import generate, Voice, VoiceSettings
from src.models.schemas import Language, LatencyMetrics
from src.config import get_settings

settings = get_settings()


class VoiceService:
    """Handles STT and TTS operations."""
    
    def __init__(self):
        self.deepgram = DeepgramClient(settings.deepgram_api_key)
        self.voice_map = {
            Language.ENGLISH: settings.tts_voice_en,
            Language.HINDI: settings.tts_voice_hi,
            Language.TAMIL: settings.tts_voice_ta,
        }
    
    async def transcribe(
        self, 
        audio_data: bytes, 
        language: Optional[Language] = None
    ) -> Tuple[str, Language, float]:
        """
        Transcribe audio to text.
        Returns: (text, detected_language, latency_ms)
        """
        start_time = time.perf_counter()
        
        options = PrerecordedOptions(
            model="nova-2",
            language=language.value if language else None,
            detect_language=settings.stt_language_auto_detect,
            smart_format=True,
            punctuate=True,
        )
        
        try:
            response = await asyncio.to_thread(
                self.deepgram.listen.rest.v("1").transcribe_file,
                {"buffer": audio_data},
                options
            )
            
            transcript = response.results.channels[0].alternatives[0].transcript
            detected_lang = response.results.channels[0].detected_language
            
            # Map detected language to our enum
            lang_map = {"en": Language.ENGLISH, "hi": Language.HINDI, "ta": Language.TAMIL}
            detected = lang_map.get(detected_lang, Language.ENGLISH)
            
            latency_ms = (time.perf_counter() - start_time) * 1000
            return transcript, detected, latency_ms
            
        except Exception as e:
            print(f"STT Error: {e}")
            return "", Language.ENGLISH, 0.0
    
    async def synthesize(
        self, 
        text: str, 
        language: Language
    ) -> Tuple[bytes, float]:
        """
        Synthesize text to speech.
        Returns: (audio_bytes, latency_ms)
        """
        start_time = time.perf_counter()
        
        voice_id = self.voice_map.get(language, self.voice_map[Language.ENGLISH])
        
        try:
            audio = await asyncio.to_thread(
                generate,
                text=text,
                voice=Voice(
                    voice_id=voice_id,
                    settings=VoiceSettings(
                        stability=0.5,
                        similarity_boost=0.75,
                        style=0.0,
                        use_speaker_boost=True
                    )
                ),
                model="eleven_multilingual_v2"
            )
            
            latency_ms = (time.perf_counter() - start_time) * 1000
            return audio, latency_ms
            
        except Exception as e:
            print(f"TTS Error: {e}")
            return b"", 0.0
    
    async def process_voice_message(
        self, 
        audio_data: bytes, 
        language: Optional[Language] = None
    ) -> Tuple[str, Language, LatencyMetrics]:
        """
        Complete voice processing pipeline.
        Returns: (transcript, language, metrics)
        """
        # STT
        transcript, detected_lang, stt_latency = await self.transcribe(
            audio_data, 
            language
        )
        
        metrics = LatencyMetrics(
            stt_latency_ms=stt_latency,
            agent_latency_ms=0.0,
            tts_latency_ms=0.0,
            total_latency_ms=stt_latency
        )
        
        return transcript, detected_lang, metrics


# Global instance
voice_service = VoiceService()
