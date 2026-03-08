"""Demo client for testing voice agent."""
import asyncio
import json
import websockets
import pyaudio
from pathlib import Path


class VoiceClient:
    """WebSocket client for voice interaction."""
    
    def __init__(self, server_url: str = "ws://localhost:8000/ws/voice"):
        self.server_url = server_url
        self.session_id = "demo_session_001"
    
    async def send_audio_file(self, audio_path: Path):
        """Send audio file to server and receive response."""
        async with websockets.connect(self.server_url) as websocket:
            # Read audio file
            with open(audio_path, "rb") as f:
                audio_data = f.read()
            
            # Send audio
            message = {
                "type": "audio",
                "session_id": self.session_id,
                "data": audio_data.hex()
            }
            
            print(f"Sending audio file: {audio_path}")
            await websocket.send(json.dumps(message))
            
            # Receive response
            response = await websocket.recv()
            response_data = json.loads(response)
            
            print("\n=== Response ===")
            print(f"Text: {response_data['text']}")
            print(f"Language: {response_data['language']}")
            print("\n=== Metrics ===")
            metrics = response_data['metrics']
            print(f"STT: {metrics['stt_ms']}ms")
            print(f"Agent: {metrics['agent_ms']}ms")
            print(f"TTS: {metrics['tts_ms']}ms")
            print(f"Total: {metrics['total_ms']}ms")
            print(f"Target (<450ms): {'✓ PASS' if metrics['target_met'] else '✗ FAIL'}")
            
            # Save response audio
            if response_data.get('audio'):
                audio_bytes = bytes.fromhex(response_data['audio'])
                output_path = Path("demo/response.mp3")
                output_path.parent.mkdir(exist_ok=True)
                with open(output_path, "wb") as f:
                    f.write(audio_bytes)
                print(f"\nResponse audio saved to: {output_path}")
    
    async def interactive_session(self):
        """Interactive voice session with microphone."""
        print("Interactive mode not implemented in demo.")
        print("Use send_audio_file() with pre-recorded audio files.")


async def main():
    """Run demo scenarios."""
    client = VoiceClient()
    
    print("=== Voice AI Agent Demo ===\n")
    
    # Demo scenario 1: Book appointment
    print("Scenario 1: Booking an appointment")
    print("-" * 50)
    
    # In a real demo, you would have audio files
    # For now, we'll show the structure
    demo_audio = Path("demo/sample_audio/book_appointment.wav")
    
    if demo_audio.exists():
        await client.send_audio_file(demo_audio)
    else:
        print("Demo audio file not found. Create sample audio files in demo/sample_audio/")
        print("\nExpected files:")
        print("  - book_appointment.wav: 'I want to book an appointment'")
        print("  - reschedule.wav: 'I need to reschedule my appointment'")
        print("  - cancel.wav: 'I want to cancel my appointment'")
        print("  - hindi_booking.wav: 'मुझे अपॉइंटमेंट बुक करना है'")


if __name__ == "__main__":
    asyncio.run(main())
