"""
LLM model configuration for the health research assistant.
"""
import os
from langchain_google_genai import ChatGoogleGenerativeAI


def get_default_llm() -> ChatGoogleGenerativeAI:
    """
    Get the default LLM instance with proper configuration.
    
    Returns:
        Configured ChatGoogleGenerativeAI instance
        
    Raises:
        ValueError: If API key is not found
    """
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    api_key = os.getenv("GOOGLE_GENERATIVE_AI_API_KEY") or os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        raise ValueError(
            "API key not found. Please set GOOGLE_GENERATIVE_AI_API_KEY or GEMINI_API_KEY environment variable."
        )
    
    return ChatGoogleGenerativeAI(
        model=model, 
        api_key=api_key, 
        temperature=0.2
    )