"""Agent tools for appointment management."""
from datetime import datetime
from typing import List, Dict, Optional
from langchain.tools import tool
from src.services.scheduling import scheduling_service


@tool
def get_available_doctors(specialization: Optional[str] = None) -> List[Dict]:
    """
    Get list of available doctors.
    
    Args:
        specialization: Optional specialization filter (e.g., "cardiologist", "dermatologist")
    
    Returns:
        List of doctors with id, name, and specialization
    """
    return scheduling_service.get_available_doctors(specialization)


@tool
def get_available_slots(doctor_id: str, date_str: str) -> List[str]:
    """
    Get available appointment slots for a doctor on a specific date.
    
    Args:
        doctor_id: Doctor's unique identifier
        date_str: Date in ISO format (YYYY-MM-DD)
    
    Returns:
        List of available time slots in ISO format
    """
    try:
        date = datetime.fromisoformat(date_str)
        slots = scheduling_service.get_available_slots(doctor_id, date)
        return [slot.isoformat() for slot in slots]
    except Exception as e:
        return [f"Error: {str(e)}"]


@tool
async def book_appointment(
    patient_id: str,
    doctor_id: str,
    slot_time_str: str,
    notes: Optional[str] = None
) -> Dict:
    """
    Book an appointment for a patient.
    
    Args:
        patient_id: Patient's unique identifier
        doctor_id: Doctor's unique identifier
        slot_time_str: Appointment time in ISO format
        notes: Optional notes about the appointment
    
    Returns:
        Booking result with success status and details
    """
    try:
        slot_time = datetime.fromisoformat(slot_time_str)
        result = await scheduling_service.book_appointment(
            patient_id, doctor_id, slot_time, notes
        )
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


@tool
async def cancel_appointment(appointment_id: str) -> Dict:
    """
    Cancel an existing appointment.
    
    Args:
        appointment_id: Appointment's unique identifier
    
    Returns:
        Cancellation result with success status
    """
    return await scheduling_service.cancel_appointment(appointment_id)


@tool
async def reschedule_appointment(
    appointment_id: str,
    new_slot_time_str: str
) -> Dict:
    """
    Reschedule an existing appointment to a new time.
    
    Args:
        appointment_id: Appointment's unique identifier
        new_slot_time_str: New appointment time in ISO format
    
    Returns:
        Rescheduling result with success status and new details
    """
    try:
        new_slot_time = datetime.fromisoformat(new_slot_time_str)
        result = await scheduling_service.reschedule_appointment(
            appointment_id, new_slot_time
        )
        return result
    except Exception as e:
        return {"success": False, "error": str(e)}


@tool
def get_patient_appointments(patient_id: str) -> List[Dict]:
    """
    Get all scheduled appointments for a patient.
    
    Args:
        patient_id: Patient's unique identifier
    
    Returns:
        List of appointments with details
    """
    return scheduling_service.get_patient_appointments(patient_id)


# Tool list for agent
APPOINTMENT_TOOLS = [
    get_available_doctors,
    get_available_slots,
    book_appointment,
    cancel_appointment,
    reschedule_appointment,
    get_patient_appointments,
]
