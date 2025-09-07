import os
from typing import List
from langchain.agents import create_react_agent, AgentExecutor
from langchain.memory import ConversationBufferMemory
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.tools import WikipediaQueryRun
from langchain.prompts import PromptTemplate
from langchain.tools import Tool

# Import the new prompt template
from app.services.prompt_template import PROMPT_TEMPLATE

from dotenv import load_dotenv
load_dotenv()
# Initialize tools at module level


# This LLM's only job is to clean up messy web search results.
summarizer_llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash",
    google_api_key=os.getenv("GOOGLE_API_KEY"),
    temperature=0.0
)

def run_and_summarize_web_search(query: str) -> str:
    """
    Runs a web search and then uses an LLM to summarize the results.
    This provides a clean, concise output for the main agent.
    """
    search = TavilySearchResults(max_results=3)
    search_results = search.invoke(query)
    
    if not search_results:
        return "No information found."
        
    summary_prompt = f"""
    Based on the following web search results, please write a concise, one-paragraph summary that directly answers the user's original query: "{query}"

    Search Results:
    {search_results}
    """
    
    summary = summarizer_llm.invoke(summary_prompt)
    return summary.content


# --- Tool Initialization ---
def _initialize_tools() -> List[Tool]:
    """Initializes the tools with improved descriptions."""
    
    wikipedia_tool = Tool(
        name="wikipedia_search",
        func=WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper()).run,
        description="**Use this tool first.** It is best for finding factual, encyclopedic information about companies, brands, people, or technologies."
    )
    
    web_search_tool = Tool(
        name="web_search",
        func=run_and_summarize_web_search,
        description="**Use this tool only if Wikipedia does not have the answer.** It is best for finding very recent news, product reviews, or opinions."
    )
    
    return [wikipedia_tool, web_search_tool]

tools = _initialize_tools()

def create_chat_agent() -> AgentExecutor:
    """
    Creates and configures a conversational agent with product context.
    
    Args:
        product_context (str): Formatted product information to provide as context
        
    Returns:
        AgentExecutor: Configured LangChain agent ready for conversation
    """
    # Initialize the language model
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.0-flash",
        google_api_key=os.getenv("GOOGLE_API_KEY"),
        temperature=0.5,
        convert_system_message_to_human=True
    )
    
    # Get the React prompt from the imported template
    prompt = PromptTemplate.from_template(PROMPT_TEMPLATE)
    
    # Initialize memory for conversation history
    memory = ConversationBufferMemory(
        memory_key="chat_history",
        return_messages=True,
        input_key="input"
    )
    
    # Create the React agent
    agent = create_react_agent(llm, tools, prompt)
    
    # Create and return the agent executor
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        memory=memory,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=5
    )
    
    return agent_executor

# async def prime_agent_memory(agent: AgentExecutor, product_context: str):
#     """
#     Primes the agent's memory with the initial product context.
#     """
#     if product_context:
#         # Removed await as these methods are likely not async
#         agent.memory.chat_memory.add_user_message(f"Here is the product context: {product_context}")
#         agent.memory.chat_memory.add_ai_message("I have the product information and I'm ready to help you with any questions about this product!")

async def run_agent(agent: AgentExecutor, user_message: str, product_context: str) -> str:
    """
    Run the agent with a user message and return the response.
    
    Args:
        agent (AgentExecutor): The configured agent
        user_message (str): The user's input message
        product_context (str): The formatted product info for this turn.
        
    Returns:
        str: The agent's response
    """
    try:
        response = await agent.ainvoke({
            "input": user_message,
            "product_context": product_context
        })
        return response.get("output", "I'm sorry, I couldn't generate a response.")
    except Exception as e:
        print(f"Error running agent: {e}")
        return "I apologize, but I encountered an error. Please try again."
