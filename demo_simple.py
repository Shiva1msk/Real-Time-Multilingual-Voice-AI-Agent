"""
Simplified demo of the Voice AI Agent without external dependencies.
This demonstrates the core logic without requiring Redis, PostgreSQL, or API keys.
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from enum import Enum


class Language(str, Enum):
    ENGLISH = "en"
    HINDI = "hi"
    TAMIL = "ta"


class ConversationState(str, Enum):
    GREETING = "greeting"
    INTENT_DETECTION = "intent_detection"
    SLOT_FILLING = "slot_filling"
    CONFIRMATION = "confirmation"
    COMPLETED = "completed"


class SimpleMemory:
    """In-memory storage for demo."""
    
    def __init__(self):
        self.sessions: Dict = {}
        self.appointments: Dict = {}
        self.doctors = {
            "doc1": {"name": "Dr. Sharma", "specialization": "General Physician"},
            "doc2": {"name": "Dr. Patel", "specialization": "Cardiologist"},
            "doc3": {"name": "Dr. Kumar", "specialization": "Dermatologist"},
        }
    
    def get_session(self, session_id: str) -> Dict:
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "session_id": session_id,
                "language": Language.ENGLISH,
                "state": ConversationState.GREETING,
                "conversation_history": [],
                "slots": {}
            }
        return self.sessions[session_id]
    
    def add_conversation_turn(self, session_id: str, role: str, content: str):
        session = self.get_session(session_id)
        session["conversation_history"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
    
    def get_available_doctors(self, specialization: Optional[str] = None) -> List[Dict]:
        doctors = list(self.doctors.values())
        if specialization:
            doctors = [d for d in doctors if specialization.lower() in d["specialization"].lower()]
        return doctors
    
    def get_available_slots(self, doctor_id: str, date: datetime) -> List[str]:
        """Generate available slots for demo."""
        slots = []
        start = date.replace(hour=9, minute=0)
        for i in range(16):  # 9 AM to 5 PM, 30-min intervals
            slot_time = start + timedelta(minutes=30 * i)
            slots.append(slot_time.strftime("%I:%M %p"))
        return slots[:5]  # Return first 5 for demo
    
    def book_appointment(self, patient_id: str, doctor_id: str, slot_time: str) -> Dict:
        appointment_id = f"apt_{len(self.appointments) + 1}"
        self.appointments[appointment_id] = {
            "id": appointment_id,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
            "doctor_name": self.doctors[doctor_id]["name"],
            "slot_time": slot_time,
            "status": "scheduled"
        }
        return {
            "success": True,
            "appointment_id": appointment_id,
            "doctor_name": self.doctors[doctor_id]["name"],
            "slot_time": slot_time
        }


class SimpleAgent:
    """Simplified agent for demo."""
    
    def __init__(self, memory: SimpleMemory):
        self.memory = memory
    
    async def process_message(self, session_id: str, user_input: str, language: Language) -> str:
        """Process user message and return response."""
        session = self.memory.get_session(session_id)
        self.memory.add_conversation_turn(session_id, "user", user_input)
        
        user_lower = user_input.lower()
        
        # Intent detection
        if any(word in user_lower for word in ["book", "appointment", "schedule", "बुक", "अपॉइंटमेंट"]):
            return await self._handle_booking(session_id, user_input, language)
        
        elif any(word in user_lower for word in ["cancel", "रद्द"]):
            return self._get_response(language, "cancel")
        
        elif any(word in user_lower for word in ["reschedule", "change", "पुनर्निर्धारित"]):
            return self._get_response(language, "reschedule")
        
        else:
            return self._get_response(language, "greeting")
    
    async def _handle_booking(self, session_id: str, user_input: str, language: Language) -> str:
        """Handle booking flow."""
        session = self.memory.get_session(session_id)
        user_lower = user_input.lower()
        
        # Check for specialization
        if "cardiologist" in user_lower or "heart" in user_lower:
            doctors = self.memory.get_available_doctors("Cardiologist")
            session["slots"]["doctor_id"] = "doc2"
            session["slots"]["specialization"] = "Cardiologist"
            
            # Get available slots
            tomorrow = datetime.now() + timedelta(days=1)
            slots = self.memory.get_available_slots("doc2", tomorrow)
            
            response = self._get_response(language, "doctor_found")
            response += f"\n\nAvailable slots for tomorrow:\n"
            for i, slot in enumerate(slots, 1):
                response += f"{i}. {slot}\n"
            response += "\nWhich time works for you?"
            return response
        
        elif "dermatologist" in user_lower or "skin" in user_lower:
            doctors = self.memory.get_available_doctors("Dermatologist")
            session["slots"]["doctor_id"] = "doc3"
            session["slots"]["specialization"] = "Dermatologist"
            
            tomorrow = datetime.now() + timedelta(days=1)
            slots = self.memory.get_available_slots("doc3", tomorrow)
            
            response = self._get_response(language, "doctor_found")
            response += f"\n\nAvailable slots for tomorrow:\n"
            for i, slot in enumerate(slots, 1):
                response += f"{i}. {slot}\n"
            response += "\nWhich time works for you?"
            return response
        
        elif any(time in user_lower for time in ["morning", "10", "11", "9"]):
            # User selected a time
            if "doctor_id" in session["slots"]:
                result = self.memory.book_appointment(
                    "patient_001",
                    session["slots"]["doctor_id"],
                    "10:00 AM"
                )
                
                response = self._get_response(language, "booking_confirmed")
                response += f"\n\nAppointment Details:\n"
                response += f"Doctor: {result['doctor_name']}\n"
                response += f"Time: {result['slot_time']}\n"
                response += f"Appointment ID: {result['appointment_id']}\n"
                return response
            else:
                return self._get_response(language, "need_specialization")
        
        else:
            return self._get_response(language, "need_specialization")
    
    def _get_response(self, language: Language, intent: str) -> str:
        """Get response based on language and intent."""
        responses = {
            Language.ENGLISH: {
                "greeting": "Hello! I'm your appointment booking assistant. I can help you book, reschedule, or cancel appointments. What would you like to do?",
                "need_specialization": "I'd be happy to help you book an appointment. What type of doctor do you need? (e.g., Cardiologist, Dermatologist, General Physician)",
                "doctor_found": "Great! I found an available doctor for you.",
                "booking_confirmed": "✓ Your appointment has been successfully booked!",
                "cancel": "I can help you cancel an appointment. Please provide your appointment ID.",
                "reschedule": "I can help you reschedule. Please provide your appointment ID and preferred new time."
            },
            Language.HINDI: {
                "greeting": "नमस्ते! मैं आपका अपॉइंटमेंट बुकिंग सहायक हूं। मैं आपको अपॉइंटमेंट बुक करने, पुनर्निर्धारित करने या रद्द करने में मदद कर सकता हूं। आप क्या करना चाहेंगे?",
                "need_specialization": "मुझे आपकी मदद करने में खुशी होगी। आपको किस प्रकार के डॉक्टर की आवश्यकता है? (जैसे, हृदय रोग विशेषज्ञ, त्वचा विशेषज्ञ)",
                "doctor_found": "बढ़िया! मुझे आपके लिए एक उपलब्ध डॉक्टर मिल गया।",
                "booking_confirmed": "✓ आपका अपॉइंटमेंट सफलतापूर्वक बुक हो गया है!",
                "cancel": "मैं आपको अपॉइंटमेंट रद्द करने में मदद कर सकता हूं। कृपया अपनी अपॉइंटमेंट आईडी प्रदान करें।",
                "reschedule": "मैं आपको पुनर्निर्धारित करने में मदद कर सकता हूं। कृपया अपनी अपॉइंटमेंट आईडी और नया समय बताएं।"
            },
            Language.TAMIL: {
                "greeting": "வணக்கம்! நான் உங்கள் சந்திப்பு முன்பதிவு உதவியாளர். நான் உங்களுக்கு சந்திப்புகளை முன்பதிவு செய்ய, மாற்றியமைக்க அல்லது ரத்து செய்ய உதவ முடியும். நீங்கள் என்ன செய்ய விரும்புகிறீர்கள்?",
                "need_specialization": "உங்களுக்கு சந்திப்பு முன்பதிவு செய்ய நான் மகிழ்ச்சியாக உதவுவேன். உங்களுக்கு எந்த வகையான மருத்துவர் தேவை?",
                "doctor_found": "சிறப்பு! உங்களுக்கு ஒரு கிடைக்கக்கூடிய மருத்துவரை நான் கண்டுபிடித்தேன்.",
                "booking_confirmed": "✓ உங்கள் சந்திப்பு வெற்றிகரமாக முன்பதிவு செய்யப்பட்டது!",
                "cancel": "நான் உங்களுக்கு சந்திப்பை ரத்து செய்ய உதவ முடியும். தயவுசெய்து உங்கள் சந்திப்பு ஐடியை வழங்கவும்.",
                "reschedule": "நான் உங்களுக்கு மாற்றியமைக்க உதவ முடியும். தயவுசெய்து உங்கள் சந்திப்பு ஐடி மற்றும் புதிய நேரத்தை வழங்கவும்."
            }
        }
        
        return responses.get(language, responses[Language.ENGLISH]).get(intent, responses[Language.ENGLISH]["greeting"])


async def demo_conversation():
    """Run a demo conversation."""
    print("=" * 80)
    print("VOICE AI AGENT - DEMO MODE")
    print("Real-time Multilingual Appointment Booking System")
    print("=" * 80)
    print("\nNOTE: This is a simplified demo without external dependencies.")
    print("The full system requires Redis, PostgreSQL, and API keys.")
    print("See README.md for complete setup instructions.\n")
    print("=" * 80)
    
    memory = SimpleMemory()
    agent = SimpleAgent(memory)
    session_id = "demo_session_001"
    
    # Demo scenarios
    scenarios = [
        {
            "language": Language.ENGLISH,
            "messages": [
                "Hello",
                "I want to book an appointment with a cardiologist",
                "10 AM tomorrow works for me"
            ]
        },
        {
            "language": Language.HINDI,
            "messages": [
                "नमस्ते",
                "मुझे अपॉइंटमेंट बुक करना है"
            ]
        }
    ]
    
    print("\n🎬 DEMO SCENARIO 1: English Booking Flow")
    print("-" * 80)
    
    for i, message in enumerate(scenarios[0]["messages"], 1):
        print(f"\n👤 User: {message}")
        
        # Simulate processing time
        await asyncio.sleep(0.5)
        
        response = await agent.process_message(
            session_id,
            message,
            scenarios[0]["language"]
        )
        
        print(f"🤖 Agent: {response}")
    
    print("\n" + "=" * 80)
    print("\n🎬 DEMO SCENARIO 2: Hindi Greeting")
    print("-" * 80)
    
    session_id_2 = "demo_session_002"
    for message in scenarios[1]["messages"]:
        print(f"\n👤 User: {message}")
        
        await asyncio.sleep(0.5)
        
        response = await agent.process_message(
            session_id_2,
            message,
            scenarios[1]["language"]
        )
        
        print(f"🤖 Agent: {response}")
    
    print("\n" + "=" * 80)
    print("\n✅ DEMO COMPLETE")
    print("\nKey Features Demonstrated:")
    print("  ✓ Multilingual support (English, Hindi)")
    print("  ✓ Intent detection")
    print("  ✓ Conversation flow")
    print("  ✓ Appointment booking")
    print("  ✓ Slot availability")
    print("  ✓ Confirmation")
    
    print("\n📊 System Statistics:")
    print(f"  • Sessions created: {len(memory.sessions)}")
    print(f"  • Appointments booked: {len(memory.appointments)}")
    print(f"  • Available doctors: {len(memory.doctors)}")
    
    print("\n📚 For Full System:")
    print("  1. Install Redis: See QUICKSTART.md")
    print("  2. Add API keys: Edit .env file")
    print("  3. Run: python src/main.py")
    print("  4. Or use Docker: docker-compose up")
    
    print("\n" + "=" * 80)


async def interactive_demo():
    """Interactive demo mode."""
    print("\n🎮 INTERACTIVE MODE")
    print("-" * 80)
    print("Type your messages (or 'quit' to exit):\n")
    
    memory = SimpleMemory()
    agent = SimpleAgent(memory)
    session_id = "interactive_session"
    language = Language.ENGLISH
    
    while True:
        try:
            user_input = input("👤 You: ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'bye']:
                print("\n👋 Goodbye! Thank you for trying the demo.")
                break
            
            if not user_input:
                continue
            
            # Detect language (simple heuristic)
            if any(char in user_input for char in ['अ', 'आ', 'इ', 'ई', 'उ', 'ऊ']):
                language = Language.HINDI
            elif any(char in user_input for char in ['அ', 'ஆ', 'இ', 'ஈ', 'உ', 'ஊ']):
                language = Language.TAMIL
            else:
                language = Language.ENGLISH
            
            response = await agent.process_message(session_id, user_input, language)
            print(f"🤖 Agent: {response}\n")
            
        except KeyboardInterrupt:
            print("\n\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {e}\n")


async def main():
    """Main entry point."""
    print("\nSelect mode:")
    print("1. Automated Demo (recommended)")
    print("2. Interactive Chat")
    
    try:
        choice = input("\nEnter choice (1 or 2): ").strip()
        
        if choice == "2":
            await interactive_demo()
        else:
            await demo_conversation()
    
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")


if __name__ == "__main__":
    asyncio.run(main())
