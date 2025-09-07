"""
Performance benchmarks for the chat agent.
This file measures and reports on API response times.
To run: pytest -v tests/test_benchmarks.py
"""
import httpx
import time
import os
import pytest
import statistics
from dotenv import load_dotenv

# --- Configuration ---
load_dotenv()
API_BASE_URL = os.getenv("TEST_API_BASE_URL")
TEST_PRODUCT_ID_STR = os.getenv("TEST_PRODUCT_ID")

if not all([API_BASE_URL, TEST_PRODUCT_ID_STR]):
    raise ValueError("Required environment variables are not set in .env.test")

TEST_PRODUCT_ID = int(TEST_PRODUCT_ID_STR)

# --- Helper Function ---
async def measure_latency(client: httpx.AsyncClient, session_id: str, message: str) -> float:
    """Measures the response time for a single API call."""
    start_time = time.time()
    await client.post(
        f"{API_BASE_URL}/chat",
        json={
            "product_id": TEST_PRODUCT_ID,
            "user_message": message,
            "session_id": session_id
        },
        timeout=60.0
    )
    end_time = time.time()
    return end_time - start_time

# --- Test Case ---
@pytest.mark.asyncio
async def test_response_latency():
    """Benchmarks response times for context-based vs. tool-using questions."""
    print("\n--- Testing Response Time Benchmark ---")
    context_latencies = []
    tool_latencies = []
    
    context_questions = [
        "What is the product name?",
        "How much does it cost?",
    ]
    tool_questions = [
        "What are the main competitors to this product's brand?",
        "Summarize a recent online review for this product category.",
    ]
    
    async with httpx.AsyncClient() as client:
        # Benchmark context-based questions
        session_id_context = f"bench_context_{time.time()}"
        print("\n--- Measuring Context-Based Latency ---")
        for question in context_questions:
            latency = await measure_latency(client, session_id_context, question)
            print(f"Context Q ('{question[:30]}...'): {latency:.2f}s")
            context_latencies.append(latency)

        # Benchmark tool-using questions
        session_id_tool = f"bench_tool_{time.time()}"
        print("\n--- Measuring Tool-Using Latency ---")
        for question in tool_questions:
            latency = await measure_latency(client, session_id_tool, question)
            print(f"Tool Q ('{question[:30]}...'): {latency:.2f}s")
            tool_latencies.append(latency)

    # --- Report Results ---
    avg_context = statistics.mean(context_latencies) if context_latencies else 0
    avg_tool = statistics.mean(tool_latencies) if tool_latencies else 0
    
    print("\n--- Benchmark Summary ---")
    print(f"Average Context-Based Response Time: {avg_context:.2f} seconds")
    print(f"Average Tool-Requiring Response Time: {avg_tool:.2f} seconds")
    if avg_context > 0:
        print(f"Performance Impact of Tool Usage: +{avg_tool - avg_context:.2f} seconds")
    
    assert avg_context < 5, "Average context response time is too slow (> 5s)."
    assert avg_tool < 20, "Average tool response time is too slow (> 20s)."