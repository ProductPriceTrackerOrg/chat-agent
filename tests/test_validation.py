"""
Ground truth validation for the chat agent.
This file validates that the agent's answers are factually correct based on provided context.
To run: pytest -v tests/test_validation.py
"""
import httpx
import time
import os
import json
import pytest
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# --- Configuration ---
load_dotenv()

API_BASE_URL = os.getenv("TEST_API_BASE_URL")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY") # Explicitly load the key for the judge
TEST_PRODUCT_ID_STR = os.getenv("TEST_PRODUCT_ID")

# Add a check to ensure the environment variables are loaded
if not all([API_BASE_URL, GOOGLE_API_KEY, TEST_PRODUCT_ID_STR]):
    raise ValueError("One or more required environment variables are not set in .env.test")

TEST_PRODUCT_ID = int(TEST_PRODUCT_ID_STR)

# Ground truth questions
GROUND_TRUTH_QA = [
    "What is the official name of this product?",
    "What brand makes this item?",
    "What are the different options or variants I can buy?",
    "How much does it cost in LKR?",
    "Provide a detailed description of this product.",
]

# --- Helper Functions ---
async def call_chat_api(client: httpx.AsyncClient, session_id: str, message: str):
    """Helper to make a POST request to the chat endpoint."""
    response = await client.post(
        f"{API_BASE_URL}/chat",
        json={
            "product_id": TEST_PRODUCT_ID,
            "user_message": message,
            "session_id": session_id
        },
        timeout=100.0
    )
    response.raise_for_status()
    return response.json()

async def validate_with_llm(question: str, context: str, agent_answer: str) -> bool:
    """Uses Gemini as a 'judge' to validate if the agent's answer is faithful to the context."""
    # IMPROVEMENT: Explicitly pass the API key
    llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, google_api_key=GOOGLE_API_KEY)
    
    # IMPROVEMENT: A more robust prompt that asks for justification
    prompt = f"""
    You are a validation expert. Your task is to determine if the "Agent's Answer" is a factually correct and faithful response to the "User's Question", based ONLY on the provided "Ground Truth Context".
    The answer must be derivable from the context. First, provide a one-sentence justification for your decision, then on a new line, answer with only "verdict: yes" or "verdict: no".

    --- Ground Truth Context ---
    {context}
    ---
    User's Question: {question}
    ---
    Agent's Answer: {agent_answer}
    ---
    Justification and Verdict:
    """
    response = await llm.ainvoke(prompt)
    print(f"    LLM Judge Justification: {response.content.split('verdict:')[0].strip()}")
    return "verdict: yes" in response.content.lower()

# --- Test Case ---
@pytest.mark.asyncio
async def test_ground_truth_accuracy():
    """Performs ground truth validation using an LLM as a judge."""
    print("\n--- Testing Ground Truth Validation with LLM Judge ---")
    correct_answers = 0
    total_questions = len(GROUND_TRUTH_QA)
    validation_results = []
    
    # Dynamically import the service functions to get the ground truth context
    from app.services.data_service import get_product_data, format_data_for_llm
    product_json = await get_product_data(TEST_PRODUCT_ID)
    assert product_json is not None, f"Could not fetch product data for ID {TEST_PRODUCT_ID}"
    ground_truth_context = format_data_for_llm(product_json)
    
    async with httpx.AsyncClient() as client:
        session_id = f"validation_test_{time.time()}"
        for question in GROUND_TRUTH_QA:
            print(f"\nValidating Q: {question}")
            agent_response = await call_chat_api(client, session_id, question)
            agent_answer = agent_response['response']
            print(f"Agent A: {agent_answer[:150]}...")
            
            is_correct = await validate_with_llm(question, ground_truth_context, agent_answer)
            print(f"LLM Judge Verdict: {'Correct' if is_correct else 'Incorrect'}")
            
            if is_correct:
                correct_answers += 1
            
            validation_results.append({"question": question, "answer": agent_answer, "is_correct": is_correct})

    accuracy = (correct_answers / total_questions) * 100
    print(f"\n--- Validation Summary ---")
    print(f"Total Questions: {total_questions}")
    print(f"Correct Answers: {correct_answers}")
    print(f"Accuracy: {accuracy:.1f}%")

    with open("validation_results.json", "w") as f:
        json.dump(validation_results, f, indent=2)
    print("Validation results saved to validation_results.json")
    
    assert accuracy >= 80.0, "Validation accuracy is below the 80% threshold."