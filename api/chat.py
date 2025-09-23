"""
FastAPI endpoints for Health Research Assistant.

Endpoints:
- GET  /                    : Serve web interface
- GET  /api/health          : Health check
- GET  /api/conversations/{session_id} : Get conversation history
- DELETE /api/conversations/{session_id} : Clear conversation history
- POST /api/chat            : Send message and get AI response
- POST /api/chat-stream     : Stream real-time AI response
"""
import os
import time
from typing import Optional, AsyncGenerator, Dict, Any, List
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from assistant.graph.build import build_research_graph
from assistant.graph.state import ResearchState
from assistant.tools.ltm_sqlite import fetch_collection, delete_collection
from assistant.config import get_settings, validate_environment
from assistant.logging_config import setup_logging, get_logger

# Set up logging
setup_logging()
logger = get_logger("api")

# Validate environment on startup
if not validate_environment():
    logger.error("Missing required environment variables. Please check your .env file.")
    raise RuntimeError("Missing required environment variables. Please check your .env file.")

settings = get_settings()
logger.info("Health Research Assistant API starting up...")

app = FastAPI(
    title="Health Research Assistant API",
    description="AI-powered health research assistant with web search and PubMed integration",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for local development
app.mount("/public", StaticFiles(directory="public"), name="public")

# Initialize graph
graph = build_research_graph(async_mode=True)


class ChatRequest(BaseModel):
    """Request model for chat endpoints."""
    session: str = Field(default="default", description="Session/thread ID for conversation history")
    message: str = Field(..., description="User message/query")
    profile_id: Optional[str] = Field(None, description="User profile ID for personalization")
    collection: Optional[str] = Field("queries", description="LTM collection name")
    max_words: Optional[int] = Field(160, ge=50, le=500, description="Maximum words in response")
    model: Optional[str] = Field(None, description="Override LLM model (e.g., gemini-2.5-flash)")


class ChatResponse(BaseModel):
    """Response model for chat endpoints."""
    messages: List[List[str]] = Field(..., description="Conversation messages")
    citations: List[Dict[str, str]] = Field(default=[], description="Source citations")


class ConversationResponse(BaseModel):
    """Response model for conversation history."""
    conversations: List[Dict[str, Any]] = Field(..., description="Grouped conversation history")
    error: Optional[str] = Field(None, description="Error message if any")


@app.get("/", response_class=FileResponse)
async def root() -> FileResponse:
    """Serve the main HTML page for local development."""
    return FileResponse("public/index.html")


@app.get("/api/health")
def health() -> Dict[str, str]:
    """Health check endpoint."""
    logger.debug("Health check requested")
    return {"status": "healthy", "service": "health-research-assistant"}


@app.get("/api/conversations/{session_id}", response_model=ConversationResponse)
async def get_conversations(session_id: str) -> ConversationResponse:
    """
    Get conversation history for a session.
    
    Args:
        session_id: Session/thread ID
        
    Returns:
        Grouped conversation history by date
    """
    logger.info(f"Getting conversations for session: {session_id}")
    try:
        conversations = fetch_collection(("health", session_id, "dialogue"))
        
        # Group by date
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for conv in conversations:
            ts = conv.get("ts", 0)
            date_key = time.strftime("%Y-%m-%d", time.localtime(ts))
            if date_key not in grouped:
                grouped[date_key] = []
            
            query = conv.get("q", "")
            answer = conv.get("a", "")
            
            grouped[date_key].append({
                "id": conv.get("key", ""),
                "query": query[:100] + "..." if len(query) > 100 else query,
                "answer": answer[:150] + "..." if len(answer) > 150 else answer,
                "timestamp": ts
            })
        
        # Sort by date (newest first)
        result = []
        for date in sorted(grouped.keys(), reverse=True):
            result.append({
                "date": date,
                "conversations": sorted(grouped[date], key=lambda x: x["timestamp"], reverse=True)
            })
        
        return ConversationResponse(conversations=result)
        
    except Exception as e:
        return ConversationResponse(conversations=[], error=str(e))


@app.delete("/api/conversations/{session_id}")
async def delete_conversations(session_id: str) -> Dict[str, Any]:
    """
    Clear all conversation history for a session.
    
    Args:
        session_id: Session/thread ID
        
    Returns:
        Deletion result with count of deleted items
    """
    try:
        deleted_count = delete_collection(("health", session_id, "dialogue"))
        return {"ok": True, "deleted": deleted_count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete conversations: {str(e)}")


@app.post("/api/chat", response_model=ChatResponse)
async def chat(body: ChatRequest) -> ChatResponse:
    """
    Send a message and get AI response with research.
    
    Processes user queries through the LangGraph workflow to generate
    evidence-based responses with citations from web and PubMed sources.
    
    Args:
        body: Chat request with message and parameters
        
    Returns:
        AI response with citations and conversation history
        
    Raises:
        HTTPException: If processing fails or request is invalid
    """
    if not body.message or not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    
    try:
        logger.info(f"Processing chat request for session: {body.session}")
        
        # Override model if specified
        if body.model:
            os.environ["GEMINI_MODEL"] = body.model

        # Create research state with proper validation
        state = ResearchState(
            user_query=body.message.strip(),
            messages=[("user", body.message.strip())],
            web_results=[], 
            pubmed_results=[], 
            notes=[], 
            citations=[],
            profile_id=body.profile_id or body.session, 
            collection=body.collection or "queries",
            sub_queries=[],
            current_sub_query=body.message.strip(),
            max_words=body.max_words or 160
        )
        
        # Process with graph
        result = await graph.ainvoke(
            state, 
            config={"configurable": {"thread_id": body.session}}
        )

        # Convert messages to pairs with improved error handling
        def _to_pairs(msgs) -> List[List[str]]:
            pairs = []
            for m in msgs or []:
                try:
                    if isinstance(m, (list, tuple)) and len(m) >= 2:
                        role, content = m[0], m[1]
                    elif isinstance(m, dict):
                        role = m.get("type") or m.get("role") or "assistant"
                        content = m.get("content", "")
                    else:
                        # LangChain BaseMessage
                        role = getattr(m, "type", None) or getattr(m, "role", None) or "assistant"
                        content = getattr(m, "content", "")
                    pairs.append([role, content])
                except Exception as e:
                    logger.warning(f"Error converting message: {e}")
                    continue
            return pairs

        messages_pairs = _to_pairs(result.get("messages", []))
        
        # Validate response
        if not messages_pairs:
            raise HTTPException(status_code=500, detail="No response generated")
        
        logger.info(f"Successfully processed chat request for session: {body.session}")
        
        return ChatResponse(
            messages=messages_pairs, 
            citations=result.get("citations", [])
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing chat request: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process chat: {str(e)}")


@app.post("/api/chat-stream")
async def chat_stream(request: Request, body: ChatRequest) -> StreamingResponse:
    """
    Stream real-time AI response with research progress.
    
    Args:
        request: FastAPI request object
        body: Chat request with message and parameters
        
    Returns:
        Streaming response with JSON lines format
    """
    try:
        # Override model if specified
        if body.model:
            os.environ["GEMINI_MODEL"] = body.model

        # Create research state
        state = ResearchState(
            user_query=body.message,
            messages=[("user", body.message)],
            web_results=[], 
            pubmed_results=[], 
            notes=[], 
            citations=[],
            profile_id=body.profile_id or body.session, 
            collection=body.collection or "queries",
            sub_queries=[],
            current_sub_query=body.message,
            max_words=body.max_words or 160
        )

        async def generate_stream() -> AsyncGenerator[bytes, None]:
            """Generate streaming response."""
            # Send start event
            yield b'{"event":"start"}\n'
            
            try:
                async for event in graph.astream_events(
                    state,
                    config={"configurable": {"thread_id": body.session}},
                    version="v2"
                ):
                    # Check if client disconnected
                    if await request.is_disconnected():
                        break
                    
                    # Send event as JSON line
                    if isinstance(event, (bytes, bytearray)):
                        yield event + b"\n"
                    else:
                        yield str(event).encode("utf-8") + b"\n"
                        
            except Exception as e:
                # Send error event
                error_event = {"event": "error", "data": {"error": str(e)}}
                yield str(error_event).encode("utf-8") + b"\n"
            
            # Send end event
            yield b'{"event":"end"}\n'

        return StreamingResponse(
            generate_stream(), 
            media_type="application/x-ndjson",
            headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
        )
        
    except Exception as e:
        # Return error as streaming response
        async def error_stream():
            error_event = {"event": "error", "data": {"error": str(e)}}
            yield str(error_event).encode("utf-8") + b"\n"
        
        return StreamingResponse(
            error_stream(),
            media_type="application/x-ndjson",
            status_code=500
        )