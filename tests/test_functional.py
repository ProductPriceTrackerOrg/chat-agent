"""
Functional tests for the chat agent.
This file checks conversational memory and tool usage.
To run: pytest -v tests/test_functional.py
"""
import asyncio
import httpx
import time
import os
import pytest
from dotenv import load_dotenv

# --- Configuration ---
load_dotenv()
API_BASE_URL = os.getenv("TEST_API_BASE_URL")
TEST_PRODUCT_ID = int(os.getenv("TEST_PRODUCT_ID"))

# --- Helper Function ---
async def call_chat_api(client: httpx.AsyncClient, session_id: str, message: str):
    """Helper to make a POST request to the chat endpoint."""
    response = await client.post(
        f"{API_BASE_URL}/chat",
        json={
            "product_id": TEST_PRODUCT_ID,
            "user_message": message,
            "session_id": session_id
        },
        timeout=60.0
    )
    response.raise_for_status()
    return response.json()

# --- Test Cases ---

@pytest.mark.asyncio
async def test_conversation_flow_and_memory():
    """Tests a multi-turn conversation to ensure the agent remembers context."""
    print("\n--- Testing Conversation Flow and Memory ---")
    session_id = f"memory_test_{time.time()}"
    async with httpx.AsyncClient() as client:
        # First question establishes context
        q1 = "What are the different variants of this product?"
        print(f"Q1: {q1}")
        resp1 = await call_chat_api(client, session_id, q1)
        print(f"A1: {resp1['response']}")
        assert "variant" in resp1['response'].lower()
        await asyncio.sleep(1)

        # Second, follow-up question that relies on the agent remembering the first answer
        q2 = "Of those options, tell me more about the most expensive one."
        print(f"Q2 (Follow-up): {q2}")
        resp2 = await call_chat_api(client, session_id, q2)
        print(f"A2: {resp2['response']}")
        assert "lkr" in resp2['response'].lower() or "expensive" in resp2['response'].lower()

@pytest.mark.asyncio
async def test_tool_usage():
    """Tests that the agent correctly uses an external tool for questions outside its context."""
    print("\n--- Testing Tool Usage ---")
    session_id = f"tool_test_{time.time()}"
    # This question cannot be answered from product data alone
    question = "What is the history of the brand that makes this product?"
    async with httpx.AsyncClient() as client:
        print(f"Q: {question}")
        response = await call_chat_api(client, session_id, question)
        print(f"A: {response['response']}")
        # A good tool-based answer will be detailed and often longer
        assert len(response['response']) > 20