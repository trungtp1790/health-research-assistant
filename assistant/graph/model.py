import os
from langchain_google_genai import ChatGoogleGenerativeAI


def get_default_llm() -> ChatGoogleGenerativeAI:
	model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
	api_key = os.getenv("GOOGLE_GENERATIVE_AI_API_KEY") or os.getenv("GEMINI_API_KEY")
	return ChatGoogleGenerativeAI(model=model, api_key=api_key, temperature=0.2)
