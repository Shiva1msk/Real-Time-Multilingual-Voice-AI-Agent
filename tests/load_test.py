"""Load testing script for voice agent."""
import asyncio
import time
import statistics
from concurrent.futures import ThreadPoolExecutor
from src.agent.core import voice_agent
from src.models.schemas import Language
from src.services.memory import memory_service


async def single_request(session_id: str, message: str) -> float:
    """Execute single request and return latency."""
    start = time.perf_counter()
    
    try:
        response, agent_latency = await voice_agent.process_message(
            session_id=session_id,
            user_input=message,
            language=Language.ENGLISH,
            patient_id=f"patient_{session_id}"
        )
        
        total_latency = (time.perf_counter() - start) * 1000
        return total_latency
    except Exception as e:
        print(f"Error in request {session_id}: {e}")
        return -1


async def load_test(num_requests: int = 100, concurrency: int = 10):
    """Run load test with specified parameters."""
    print(f"Starting load test: {num_requests} requests, {concurrency} concurrent")
    print("-" * 60)
    
    await memory_service.connect()
    
    try:
        latencies = []
        
        # Create batches
        batches = [
            num_requests // concurrency + (1 if i < num_requests % concurrency else 0)
            for i in range(concurrency)
        ]
        
        start_time = time.perf_counter()
        
        # Run concurrent requests
        tasks = []
        request_id = 0
        
        for batch_size in batches:
            for _ in range(batch_size):
                session_id = f"load_test_{request_id}"
                message = "I want to book an appointment"
                tasks.append(single_request(session_id, message))
                request_id += 1
        
        results = await asyncio.gather(*tasks)
        latencies = [r for r in results if r > 0]
        
        total_time = time.perf_counter() - start_time
        
        # Calculate statistics
        if latencies:
            print("\n=== Results ===")
            print(f"Total requests: {num_requests}")
            print(f"Successful: {len(latencies)}")
            print(f"Failed: {num_requests - len(latencies)}")
            print(f"Total time: {total_time:.2f}s")
            print(f"Requests/sec: {len(latencies) / total_time:.2f}")
            print(f"\nLatency Statistics:")
            print(f"  Min: {min(latencies):.2f}ms")
            print(f"  Max: {max(latencies):.2f}ms")
            print(f"  Mean: {statistics.mean(latencies):.2f}ms")
            print(f"  Median: {statistics.median(latencies):.2f}ms")
            print(f"  P95: {statistics.quantiles(latencies, n=20)[18]:.2f}ms")
            print(f"  P99: {statistics.quantiles(latencies, n=100)[98]:.2f}ms")
            
            # Check target
            target_met = sum(1 for l in latencies if l < 450)
            target_pct = (target_met / len(latencies)) * 100
            print(f"\nTarget (<450ms): {target_pct:.1f}% of requests")
        
    finally:
        await memory_service.disconnect()


if __name__ == "__main__":
    import sys
    
    num_requests = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    concurrency = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    
    asyncio.run(load_test(num_requests, concurrency))
