import os
import pickle
import redis
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import asyncio

from app.services.data_service import get_product_data, format_data_for_llm
from app.services.agent_service import create_chat_agent, prime_agent_memory, run_agent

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
        stored_agent_data = redis_client.get(session_key)
        
        if not stored_agent_data:
            # --- New Session ---
            product_data = await get_product_data(request.product_id)
            if not product_data:
                raise HTTPException(status_code=404, detail=f"Product with ID {request.product_id} not found")
            
            product_context = format_data_for_llm(product_data)
            
            # Create a fresh agent instance
            agent = create_chat_agent()
            
            # Prime its memory with the context
            await prime_agent_memory(agent, product_context)
            
        else:
            # --- Existing Session ---
            # Deserialize the agent from Redis
            agent = pickle.loads(stored_agent_data)

        # Run the agent asynchronously with the new message
        response_text = await run_agent(agent, request.user_message)
        
        # Save the updated agent (with new memory) back to Redis
        # Set an expiration time for the session (e.g., 1 hour)
        redis_client.set(session_key, pickle.dumps(agent), ex=3600)
        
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