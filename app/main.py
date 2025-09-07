import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.api.endpoints import router

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="Product Chat Agent API",
    description="A conversational AI agent for e-commerce product inquiries",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure this properly for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the chat router
app.include_router(router, prefix="/api/v1", tags=["chat"])

@app.get("/")
async def root():
    """Root endpoint for health check."""
    return {"message": "Product Chat Agent API is running"}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "chat-agent"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)