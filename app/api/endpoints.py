import os
import pickle
import redis
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import asyncio

from app.services.data_service import get_product_data, format_data_for_llm
from app.services.agent_service import create_chat_agent, prime_agent_memory, run_agent

from dotenv import load_dotenv
load_dotenv()

router = APIRouter()

# Initialize Redis client from environment variables
redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", 6379)),
    db=0
)

class ChatRequest(BaseModel):
    product_id: int
    user_message: str
    session_id: str

class ChatResponse(BaseModel):
    response: str
    session_id: str

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    """
    Main chat endpoint that handles conversations with the product agent.
    
    Args:
        request (ChatRequest): Contains product_id, user_message, and session_id
        
    Returns:
        ChatResponse: The agent's response with session information
    """
    session_key = f"chat_session:{request.session_id}"
    
    try:
        # Check if a session exists in Redis
        stored_chat_history = redis_client.get(session_key)
        product_data = None
        product_context = ""
        
        # Always get product data (needed for both new and existing sessions)
        product_data = await get_product_data(request.product_id)
        if not product_data:
            raise HTTPException(status_code=404, detail=f"Product with ID {request.product_id} not found")
        
        product_context = format_data_for_llm(product_data)
        
        # Create a fresh agent instance each time
        agent = create_chat_agent(product_context)
        
        if not stored_chat_history:
            # --- New Session ---
            # Prime the agent with product context
            await prime_agent_memory(agent, product_context)
        else:
            # --- Existing Session ---
            # Load the chat history into the new agent
            chat_history = pickle.loads(stored_chat_history)
            # Restore the chat history to the new agent
            for message in chat_history:
                if message["type"] == "human":
                    agent.memory.chat_memory.add_user_message(message["content"])
                elif message["type"] == "ai":
                    agent.memory.chat_memory.add_ai_message(message["content"])

        # Run the agent asynchronously with the new message
        response_text = await run_agent(agent, request.user_message)
        
        # Extract chat history from agent and store that instead of the whole agent
        messages = []
        for message in agent.memory.chat_memory.messages:
            if hasattr(message, "type") and hasattr(message, "content"):
                messages.append({"type": message.type, "content": message.content})
        
        # Store only the chat history in Redis
        redis_client.set(session_key, pickle.dumps(messages), ex=3600)
        
        return ChatResponse(response=response_text, session_id=request.session_id)
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Unexpected error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/chat/{session_id}")
async def clear_session(session_id: str):
    """
    Clear a specific chat session.
    
    Args:
        session_id (str): The session ID to clear
        
    Returns:
        dict: Success message
    """
    session_key = f"chat_session:{session_id}"
    deleted_count = redis_client.delete(session_key)
    if deleted_count > 0:
        return {"message": f"Session {session_id} cleared successfully"}
    else:
        raise HTTPException(status_code=404, detail="Session not found")

@router.get("/chat/sessions")
async def list_sessions():
    """
    List all active chat sessions (for debugging/monitoring).
    
    Returns:
        dict: List of active session IDs
    """
    session_keys = [key.decode('utf-8') for key in redis_client.keys("chat_session:*")]
    return {
        "active_sessions": session_keys,
        "total_sessions": len(session_keys)
    }