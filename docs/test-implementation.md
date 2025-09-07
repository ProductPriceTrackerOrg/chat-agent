# Documentation: Testing and Validation

Our testing strategy is divided into three key areas, each with its own dedicated file in the `tests/` directory. This ensures we validate all aspects of the agent's performance, from its basic mechanics to its accuracy and speed.

Tests are run using **Pytest**.

---

### 1. Functional Tests (`test_functional.py`)

**Purpose:** To verify the core mechanics of the agent are working correctly.

- **`test_conversation_flow_and_memory`**: This test checks if the agent can handle a multi-turn conversation. It asks an initial question and then a follow-up question that relies on the agent remembering the first response.
- **`test_tool_usage`**: This test ensures the agent can correctly identify when it needs external information and successfully trigger one of its tools. It verifies this by checking the `sources` field in the API response.

---

### 2. Validation Tests (`test_validation.py`)

**Purpose:** To validate the factual accuracy and reliability of the agent's answers.

- **Ground Truth Dataset:** The test uses a predefined list of questions (`GROUND_TRUTH_QA`) that are guaranteed to be answerable from the initial product context.
- **LLM-as-a-Judge:** Instead of simple keyword matching, we use a more advanced technique. A separate Gemini LLM is used as an impartial "judge." It is given the product context, the user's question, and the agent's answer, and it determines if the answer is factually correct.
- **Accuracy Score:** The test calculates a final accuracy score and fails if it drops below a set threshold (e.g., 80%). The detailed results are saved to a `validation_results.json` file for review.

---

### 3. Benchmark Tests (`test_benchmarks.py`)

**Purpose:** To measure the performance and latency of the agent.

- **Latency Measurement:** This test measures the end-to-end response time for different types of questions.
- **Two Scenarios:** It benchmarks two distinct cases:
  1.  **Context-Based Questions:** Simple questions that should be answered quickly from the initial context.
  2.  **Tool-Requiring Questions:** Complex questions that require the agent to call an external API, which will be slower.
- **Reporting:** The script reports the average response time for both scenarios, providing clear insight into the performance impact of tool usage.
