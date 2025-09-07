# Documentation: Data Retrieval and Agent Implementation

This document details the core logic of the chat agent, which resides in the `app/services/` directory. This logic is responsible for fetching product context and executing the conversational AI.

## Data Service (`data_service.py`)

This service acts as the bridge between the chat agent and the main backend's product database.

### Data Fetching

The `get_product_data(product_id)` function makes an asynchronous HTTP request to the main application's `/api/v1/products/{product_id}` endpoint. It retrieves the complete product details as a JSON object.

### Data Formatting

The `format_data_for_llm(product_json)` function takes the raw JSON and transforms it into a clean, human-readable string. This formatted string is optimized for the LLM, clearly labeling the product name, brand, description, and variants. This string becomes the `product_context` for the agent.

---

## Agent Service (`agent_service.py`)

This service is the heart of the AI, responsible for creating, configuring, and running the LangChain agent.

### Prompt Template (`prompt_template.py`)

The agent's behavior is strictly controlled by a custom prompt template. This template instructs the agent on its role, personality (PricePulse AI), and the rules it must follow, such as:

1.  Prioritize answering from the `product_context`.
2.  Use tools only when necessary.
3.  Prioritize Wikipedia over a general web search.
4.  Cite its sources after using a tool.

### Tool Definition

The agent is equipped with two tools:

1.  **`wikipedia_search`**: For finding factual, encyclopedic information.
2.  **`web_search`**: A custom tool that uses Tavily Search and then a separate LLM call to summarize the results. This provides the agent with clean, concise information, preventing errors caused by messy web content.

### Agent Creation and Execution

- **`create_chat_agent()`**: This function acts as a factory. It assembles a new, stateless agent instance using the Gemini Pro LLM, the custom prompt, the defined tools, and an empty conversation memory.
- **`run_agent(agent, user_message, product_context)`**: This function executes the agent. It takes the agent instance, the user's question, and the formatted `product_context` and invokes the agent's reasoning chain to get a final answer.
