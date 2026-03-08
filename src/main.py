"""Main FastAPI application."""
import asyncio
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import structlog
from src.services.memory import memory_service
from src.services.voice import voice_service
from src.agent.core import voice_agent
from src.models.schemas import Language, LatencyMetrics
from src.config import get_settings

settings = get_settings()
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    await memory_service.connect()
    logger.info("Application started")
    yield
    # Shutdown
    await memory_service.disconnect()
    logger.info("Application stopped")


app = FastAPI(
    title="Voice AI Agent",
    description="Real-time multilingual voice agent for appointment booking",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": time.time()}


@app.websocket("/ws/voice")
async def voice_websocket(websocket: WebSocket):
    """
    WebSocket endpoint for real-time voice interaction.
    
    Protocol:
    - Client sends: {"type": "audio", "data": base64_audio, "session_id": "..."}
    - Server sends: {"type": "response", "text": "...", "audio": base64_audio, "metrics": {...}}
    """
    await websocket.accept()
    session_id = None
    
    try:
        while True:
            # Receive message
            message = await websocket.receive_json()
            
            if message["type"] == "audio":
                session_id = message.get("session_id")
                audio_data = bytes.fromhex(message["data"])
                
                # Start timing
                pipeline_start = time.perf_counter()
                
                # Get or create session
                context = await memory_service.get_session(session_id)
                language = context.language if context else Language.ENGLISH
                
                # STT
                stt_start = time.perf_counter()
                transcript, detected_lang, stt_latency = await voice_service.transcribe(
                    audio_data, language
                )
                
                logger.info(
                    "stt_complete",
                    transcript=transcript,
                    language=detected_lang.value,
                    latency_ms=stt_latency
                )
                
                # Update language if detected
                if context and detected_lang != context.language:
                    context.language = detected_lang
                    await memory_service.save_session(context)
                
                # Agent processing
                agent_start = time.perf_counter()
                response_text, agent_latency = await voice_agent.process_message(
                    session_id=session_id,
                    user_input=transcript,
                    language=detected_lang,
                    patient_id="patient_001"  # In production, get from auth
                )
                
                logger.info(
                    "agent_complete",
                    response=response_text,
                    latency_ms=agent_latency
                )
                
                # TTS
                tts_start = time.perf_counter()
                audio_response, tts_latency = await voice_service.synthesize(
                    response_text, detected_lang
                )
                
                logger.info(
                    "tts_complete",
                    latency_ms=tts_latency
                )
                
                # Calculate total latency
                total_latency = (time.perf_counter() - pipeline_start) * 1000
                
                # Create metrics
                metrics = LatencyMetrics(
                    stt_latency_ms=stt_latency,
                    agent_latency_ms=agent_latency,
                    tts_latency_ms=tts_latency,
                    total_latency_ms=total_latency
                )
                
                logger.info(
                    "pipeline_complete",
                    total_latency_ms=total_latency,
                    target_met=total_latency < 450
                )
                
                # Send response
                await websocket.send_json({
                    "type": "response",
                    "text": response_text,
                    "audio": audio_response.hex(),
                    "language": detected_lang.value,
                    "metrics": {
                        "stt_ms": round(metrics.stt_latency_ms, 2),
                        "agent_ms": round(metrics.agent_latency_ms, 2),
                        "tts_ms": round(metrics.tts_latency_ms, 2),
                        "total_ms": round(metrics.total_latency_ms, 2),
                        "target_met": metrics.total_latency_ms < 450
                    }
                })
            
            elif message["type"] == "ping":
                await websocket.send_json({"type": "pong"})
    
    except WebSocketDisconnect:
        logger.info("websocket_disconnected", session_id=session_id)
    except Exception as e:
        logger.error("websocket_error", error=str(e), session_id=session_id)
        await websocket.close(code=1011, reason=str(e))


@app.post("/api/campaign/trigger")
async def trigger_campaign(campaign_id: str, patient_ids: list[str]):
    """Trigger outbound campaign for patients."""
    # In production, queue these as background jobs
    return {
        "campaign_id": campaign_id,
        "queued_calls": len(patient_ids),
        "status": "queued"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )
