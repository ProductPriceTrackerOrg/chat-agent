# Documentation: API Endpoint Implementation

This document explains the API endpoints that expose the chat agent's functionality. The logic resides in `app/api/endpoints.py`.

## Core Design: Stateless Agent with Redis

To ensure scalability, the API is designed to be **stateless**. A fresh agent instance is created for every incoming request. The conversational memory (chat history) is not stored in the application itself but is persisted externally in a **Redis** database.

The workflow for a request is as follows:

1.  Receive request with `session_id`.
2.  Create a new, "blank" agent.
3.  Fetch the chat history for the `session_id` from Redis.
4.  Load the history into the new agent's memory.
5.  Execute the agent.
6.  Save the updated chat history back to Redis.

This pattern ensures that user conversations are consistent even when requests are handled by different server processes (workers).

---

## Endpoints

### `POST /api/v1/chat`

This is the main endpoint for all chat interactions.

- **Request Body:**

  - `product_id` (int): The ID of the product being discussed.
  - `user_message` (str): The user's new message.
  - `session_id` (str): The unique ID for the conversation.

- **Response Body:**
  - `response` (str): The agent's final answer.
  - `sources` (list[str]): A list of tools the agent used (e.g., `["wikipedia_search"]`).
  - `session_id` (str): The same session ID from the request.

### Helper Endpoints

These endpoints are for debugging and management.

- **`DELETE /api/v1/chat/{session_id}`**: Deletes a conversation history from Redis.
- **`GET /api/v1/chat/sessions`**: Lists all active session keys currently stored in Redis.
