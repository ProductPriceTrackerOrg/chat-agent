# PricePulse AI Chat Agent

This service provides a conversational AI agent for the PricePulse e-commerce platform. It allows users to ask questions about specific products in natural language. The agent is context-aware, remembers conversation history, and can use external tools like Wikipedia and web search to find information not present in the product details.

This service is built as a separate microservice to ensure scalability and resource isolation from the main backend.

## Core Technologies

- **Backend Framework:** FastAPI
- **AI Orchestration:** LangChain
- **Language Model:** Google Gemini Pro
- **Session Management:** Redis
- **External Tools:** Wikipedia, Tavily Web Search
- **Testing:** Pytest

## Setup and Running

1.  **Install Dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

2.  **Configure Environment:**
    Create a `.env` file in the root directory and populate it with your API keys and service URLs:

    ```
    GOOGLE_API_KEY="your-google-api-key"
    TAVILY_API_KEY="your-tavily-api-key"
    REDIS_HOST="localhost"
    REDIS_PORT=6379
    MAIN_API_BASE_URL="http://localhost:8000"
    ```

3.  **Run the Service:**
    `bash

    docker-compose up -d redis
    docker-compose up -d
    uvicorn app.main:app --port 8001

    `The agent will be available at`http://localhost:8001`.

## API Endpoint

The primary endpoint for interacting with the agent is:

- `POST /api/v1/chat`

See the documentation in the `docs/` folder for more details.
