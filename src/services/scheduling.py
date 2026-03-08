"""Appointment scheduling service."""
from datetime import datetime, timedelta
from typing import List, Optional, Dict
from uuid import uuid4
from src.models.schemas import Appointment, Doctor, AppointmentStatus
from src.services.memory import memory_service


class SchedulingService:
    """Manages appointment scheduling and conflicts."""
    
    def __init__(self):
        # Mock data - in production, use database
        self.doctors = {
            "doc1": Doctor(
                id="doc1",
                name="Dr. Sharma",
                specialization="General Physician",
                available_slots=[]
            ),
            "doc2": Doctor(
                id="doc2",
                name="Dr. Patel",
                specialization="Cardiologist",
                available_slots=[]
            ),
            "doc3": Doctor(
                id="doc3",
                name="Dr. Kumar",
                specialization="Dermatologist",
                available_slots=[]
            ),
        }
        self.appointments: Dict[str, Appointment] = {}
    
    def get_available_doctors(self, specialization: Optional[str] = None) -> List[Dict]:
        """Get list of available doctors."""
        doctors = list(self.doctors.values())
        if specialization:
            doctors = [d for d in doctors if specialization.lower() in d.specialization.lower()]
        
        return [
            {
                "id": d.id,
                "name": d.name,
                "specialization": d.specialization
            }
            for d in doctors
        ]
    
    def get_available_slots(
        self, 
        doctor_id: str, 
        date: datetime
    ) -> List[datetime]:
        """Get available time slots for a doctor on a date."""
        # Generate slots from 9 AM to 5 PM, 30-min intervals
        slots = []
        start = date.replace(hour=9, minute=0, second=0, microsecond=0)
        end = date.replace(hour=17, minute=0, second=0, microsecond=0)
        
        current = start
        while current < end:
            # Check if slot is not booked
            if not self._is_slot_booked(doctor_id, current):
                slots.append(current)
            current += timedelta(minutes=30)
        
        return slots
    
    def _is_slot_booked(self, doctor_id: str, slot_time: datetime) -> bool:
        """Check if a slot is already booked."""
        for apt in self.appointments.values():
            if (apt.doctor_id == doctor_id and 
                apt.scheduled_time == slot_time and
                apt.status == AppointmentStatus.SCHEDULED):
                return True
        return False
    
    async def book_appointment(
        self,
        patient_id: str,
        doctor_id: str,
        slot_time: datetime,
        notes: Optional[str] = None
    ) -> Dict:
        """Book an appointment with conflict checking."""
        # Validate doctor exists
        if doctor_id not in self.doctors:
            return {
                "success": False,
                "error": "Doctor not found",
                "alternatives": []
            }
        
        # Check if slot is in the past
        if slot_time < datetime.utcnow():
            return {
                "success": False,
                "error": "Cannot book appointments in the past",
                "alternatives": self.get_available_slots(doctor_id, datetime.utcnow())
            }
        
        # Acquire lock for slot
        lock_acquired = await memory_service.acquire_slot_lock(doctor_id, slot_time)
        if not lock_acquired:
            # Slot is being booked by another session
            alternatives = self.get_available_slots(doctor_id, slot_time.date())
            return {
                "success": False,
                "error": "Slot is currently being booked. Please choose another time.",
                "alternatives": alternatives[:3]
            }
        
        try:
            # Double-check availability
            if self._is_slot_booked(doctor_id, slot_time):
                alternatives = self.get_available_slots(doctor_id, slot_time.date())
                return {
                    "success": False,
                    "error": "Slot is already booked",
                    "alternatives": alternatives[:3]
                }
            
            # Create appointment
            appointment = Appointment(
                id=str(uuid4()),
                patient_id=patient_id,
                doctor_id=doctor_id,
                scheduled_time=slot_time,
                status=AppointmentStatus.SCHEDULED,
                notes=notes
            )
            
            self.appointments[appointment.id] = appointment
            
            return {
                "success": True,
                "appointment_id": appointment.id,
                "doctor_name": self.doctors[doctor_id].name,
                "scheduled_time": slot_time.isoformat()
            }
        
        finally:
            # Release lock
            await memory_service.release_slot_lock(doctor_id, slot_time)
    
    async def cancel_appointment(self, appointment_id: str) -> Dict:
        """Cancel an appointment."""
        if appointment_id not in self.appointments:
            return {"success": False, "error": "Appointment not found"}
        
        appointment = self.appointments[appointment_id]
        appointment.status = AppointmentStatus.CANCELLED
        
        return {
            "success": True,
            "message": "Appointment cancelled successfully"
        }
    
    async def reschedule_appointment(
        self,
        appointment_id: str,
        new_slot_time: datetime
    ) -> Dict:
        """Reschedule an existing appointment."""
        if appointment_id not in self.appointments:
            return {"success": False, "error": "Appointment not found"}
        
        old_appointment = self.appointments[appointment_id]
        
        # Book new slot
        result = await self.book_appointment(
            old_appointment.patient_id,
            old_appointment.doctor_id,
            new_slot_time,
            old_appointment.notes
        )
        
        if result["success"]:
            # Cancel old appointment
            old_appointment.status = AppointmentStatus.RESCHEDULED
            return {
                "success": True,
                "new_appointment_id": result["appointment_id"],
                "scheduled_time": new_slot_time.isoformat()
            }
        
        return result
    
    def get_patient_appointments(self, patient_id: str) -> List[Dict]:
        """Get all appointments for a patient."""
        appointments = [
            apt for apt in self.appointments.values()
            if apt.patient_id == patient_id and apt.status == AppointmentStatus.SCHEDULED
        ]
        
        return [
            {
                "id": apt.id,
                "doctor_name": self.doctors[apt.doctor_id].name,
                "scheduled_time": apt.scheduled_time.isoformat(),
                "status": apt.status.value
            }
            for apt in sorted(appointments, key=lambda x: x.scheduled_time)
        ]


# Global instance
scheduling_service = SchedulingService()
