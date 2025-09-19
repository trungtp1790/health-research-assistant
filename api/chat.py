"""
FastAPI backend for the Health Research Assistant.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from dotenv import load_dotenv
import logging

from assistant.graph.build import build_research_graph
from assistant.graph.state import ResearchState
from assistant.tools.memory import JsonMemoryStore

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(
    title="Health Research Assistant API",
    description="AI-powered health information research and consultation",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Pydantic models
class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    session: str = Field(..., description="Session identifier")
    message: str = Field(..., description="User message")
    history: Optional[List[Dict]] = Field(None, description="Optional conversation history")
    max_web: int = Field(5, ge=1, le=20, description="Maximum web search results")
    max_pubmed: int = Field(5, ge=1, le=20, description="Maximum PubMed search results")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    answer: str = Field(..., description="Assistant's response")
    history: List[Dict] = Field(..., description="Updated conversation history")
    citations: List[Dict] = Field(..., description="Source citations")


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")


# API endpoints
@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", version="1.0.0")


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Process a chat message and return AI response with research.
    
    Args:
        request: Chat request containing message and parameters
        
    Returns:
        Chat response with AI answer, history, and citations
        
    Raises:
        HTTPException: If processing fails
    """
    try:
        # Initialize components
        graph = build_research_graph(max_web=request.max_web, max_pubmed=request.max_pubmed)
        memory_store = JsonMemoryStore()
        
        # Load and merge conversation history
        stored_history = memory_store.load(request.session)
        conversation_history = stored_history
        if request.history:
            conversation_history = stored_history + request.history
        
        # Create research state
        state: ResearchState = {
            "question": request.message,
            "plan": "",
            "notes": [],
            "sources": [],
            "draft": "",
            "final": "",
            "citations": [],
            "history": conversation_history,
        }
        
        # Process with research graph
        logger.info(f"Processing message for session: {request.session}")
        result = graph.invoke(state)
        
        # Extract response
        answer = result.get("final") or result.get("draft") or "I apologize, but I couldn't generate a response."
        
        # Save conversation
        memory_store.append(request.session, "user", request.message)
        memory_store.append(request.session, "assistant", answer)
        
        # Return response
        return ChatResponse(
            answer=answer,
            history=memory_store.load(request.session),
            citations=result.get("citations", []),
        )
        
    except Exception as e:
        logger.error(f"Error processing chat request: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


# Serve static files for web UI
app.mount("/", StaticFiles(directory="public", html=True), name="static")

# Vercel handler
handler = app