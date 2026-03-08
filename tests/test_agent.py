"""Tests for agent functionality."""
import pytest
from datetime import datetime, timedelta
from src.agent.core import voice_agent
from src.models.schemas import Language
from src.services.memory import memory_service
from src.services.scheduling import scheduling_service


@pytest.mark.asyncio
async def test_agent_booking_flow():
    """Test complete booking conversation."""
    session_id = "test_session_001"
    
    # Connect memory service
    await memory_service.connect()
    
    try:
        # User wants to book appointment
        response, latency = await voice_agent.process_message(
            session_id=session_id,
            user_input="I want to book an appointment with a cardiologist",
            language=Language.ENGLISH,
            patient_id="test_patient_001"
        )
        
        assert latency < 5000  # Should be under 5 seconds
        assert "cardiologist" in response.lower() or "doctor" in response.lower()
        
        # User provides date
        tomorrow = (datetime.utcnow() + timedelta(days=1)).strftime("%Y-%m-%d")
        response, latency = await voice_agent.process_message(
            session_id=session_id,
            user_input=f"Tomorrow, {tomorrow}",
            language=Language.ENGLISH,
            patient_id="test_patient_001"
        )
        
        assert latency < 5000
        
    finally:
        await memory_service.disconnect()


@pytest.mark.asyncio
async def test_scheduling_conflict():
    """Test conflict detection."""
    tomorrow = datetime.utcnow() + timedelta(days=1)
    slot_time = tomorrow.replace(hour=10, minute=0, second=0, microsecond=0)
    
    await memory_service.connect()
    
    try:
        # Book first appointment
        result1 = await scheduling_service.book_appointment(
            patient_id="patient_001",
            doctor_id="doc1",
            slot_time=slot_time
        )
        assert result1["success"] is True
        
        # Try to book same slot
        result2 = await scheduling_service.book_appointment(
            patient_id="patient_002",
            doctor_id="doc1",
            slot_time=slot_time
        )
        assert result2["success"] is False
        assert "alternatives" in result2
        
    finally:
        await memory_service.disconnect()


@pytest.mark.asyncio
async def test_multilingual_support():
    """Test language detection and response."""
    session_id = "test_session_hindi"
    
    await memory_service.connect()
    
    try:
        response, latency = await voice_agent.process_message(
            session_id=session_id,
            user_input="मुझे एक अपॉइंटमेंट बुक करना है",
            language=Language.HINDI,
            patient_id="test_patient_002"
        )
        
        assert latency < 5000
        # Response should be in Hindi or at least acknowledge the request
        assert len(response) > 0
        
    finally:
        await memory_service.disconnect()


def test_available_slots():
    """Test slot generation."""
    tomorrow = datetime.utcnow() + timedelta(days=1)
    slots = scheduling_service.get_available_slots("doc1", tomorrow)
    
    # Should have slots from 9 AM to 5 PM (30-min intervals)
    assert len(slots) > 0
    assert all(9 <= slot.hour < 17 for slot in slots)
