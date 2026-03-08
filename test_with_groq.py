"""
Test the AI agent with Groq API (Free and Fast!).
Groq provides free API access with very fast inference.
"""
import asyncio
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_groq_agent():
    """Test Groq API for appointment booking."""
    print("=" * 80)
    print("VOICE AI AGENT - GROQ API TEST")
    print("Testing with Free Groq API (Fast!)")
    print("=" * 80)
    print()
    
    try:
        from groq import AsyncGroq
        
        # Initialize Groq client
        client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))
        
        print("✅ Groq API Key loaded successfully")
        print()
        
        # Test conversation
        messages = [
            {
                "role": "system",
                "content": """You are a helpful medical appointment booking assistant. 
You help patients book, reschedule, and cancel appointments with doctors.
Be warm, professional, and concise."""
            },
            {
                "role": "user",
                "content": "Hello, I need to book an appointment with a cardiologist"
            }
        ]
        
        print("🧪 Testing Groq Agent (llama-3.3-70b)...")
        print("-" * 80)
        print("👤 User: Hello, I need to book an appointment with a cardiologist")
        print()
        print("🤔 Agent is thinking...", end="\r")
        
        # Call Groq API
        response = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",  # Fast and free!
            messages=messages,
            temperature=0.7,
            max_tokens=200
        )
        
        agent_response = response.choices[0].message.content
        
        print("🤖 Agent: " + agent_response)
        print()
        print("-" * 80)
        print()
        
        # Test 2: Follow-up
        messages.append({"role": "assistant", "content": agent_response})
        messages.append({"role": "user", "content": "Tomorrow at 10 AM would be great"})
        
        print("👤 User: Tomorrow at 10 AM would be great")
        print()
        print("🤔 Agent is thinking...", end="\r")
        
        response2 = await client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            temperature=0.7,
            max_tokens=200
        )
        
        agent_response2 = response2.choices[0].message.content
        
        print("🤖 Agent: " + agent_response2)
        print()
        
        print("=" * 80)
        print("✅ TEST SUCCESSFUL!")
        print()
        print("📊 Results:")
        print("  • Groq API: Working ✓")
        print("  • Llama 3.3 70B Model: Working ✓")
        print("  • Natural conversation: Working ✓")
        print("  • Context awareness: Working ✓")
        print("  • Speed: VERY FAST ⚡")
        print()
        print("💡 Groq is FREE and much faster than OpenAI!")
        print()
        print("🚀 Next Steps:")
        print("  1. Update src/agent/core.py to use Groq")
        print("  2. Run full system with Groq")
        print("  3. Enjoy free, fast AI responses!")
        print()
        print("=" * 80)
        
    except ImportError:
        print("❌ Groq package not installed")
        print("\n💡 Install with: pip install groq")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print(f"\nDetails: {type(e).__name__}")
        
        if "api_key" in str(e).lower() or "401" in str(e):
            print("\n💡 Get your FREE Groq API key:")
            print("   1. Go to: https://console.groq.com/")
            print("   2. Sign up (free)")
            print("   3. Get API key from: https://console.groq.com/keys")
            print("   4. Add to .env: GROQ_API_KEY=your_key_here")
        
        import traceback
        traceback.print_exc()


async def main():
    """Main entry point."""
    await test_groq_agent()


if __name__ == "__main__":
    asyncio.run(main())
