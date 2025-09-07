import os
from typing import List
from langchain.agents import create_react_agent, AgentExecutor
from langchain.memory import ConversationBufferMemory
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_community.tools import WikipediaQueryRun
from langchain import hub
from langchain.tools import Tool

from dotenv import load_dotenv
load_dotenv()

# Initialize tools at module level
def _initialize_tools() -> List[Tool]:
    """
    Initialize and return the list of tools available to the agent.
    
    Returns:
        List[Tool]: List of LangChain tools for the agent
    """
    # Wikipedia tool
    wikipedia = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper())
    
    # Tavily search tool
    search = TavilySearchResults(max_results=3)
    
    return [wikipedia, search]

# Global tools list
tools = _initialize_tools()

def create_chat_agent(product_context: str) -> AgentExecutor:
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
        temperature=0.7,
        convert_system_message_to_human=True
    )
    
    # Get the React prompt from LangChain Hub
    prompt = hub.pull("hwchase17/react-chat")
    
    # Initialize memory for conversation history
    memory = ConversationBufferMemory(
        memory_key="chat_history",
        return_messages=True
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
        max_iterations=3
    )
    
    return agent_executor

async def prime_agent_memory(agent: AgentExecutor, product_context: str):
    """
    Primes the agent's memory with the initial product context.
    """
    if product_context:
        # Removed await as these methods are likely not async
        agent.memory.chat_memory.add_user_message(f"Here is the product context: {product_context}")
        agent.memory.chat_memory.add_ai_message("I have the product information and I'm ready to help you with any questions about this product!")

async def run_agent(agent: AgentExecutor, user_message: str) -> str:
    """
    Run the agent with a user message and return the response.
    
    Args:
        agent (AgentExecutor): The configured agent
        user_message (str): The user's input message
        
    Returns:
        str: The agent's response
    """
    try:
        # Use ainvoke for non-blocking, asynchronous execution
        response = await agent.ainvoke({"input": user_message})
        return response.get("output", "I'm sorry, I couldn't generate a response.")
    except Exception as e:
        print(f"Error running agent: {e}")
        return "I apologize, but I encountered an error. Please try again."
