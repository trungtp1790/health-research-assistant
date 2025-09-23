"""
LangGraph workflow construction for health research assistant.
"""
from typing import Dict, Any, List
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from .state import ResearchState
from .nodes import plan_queries, do_web, do_pubmed, synthesize, extract_facts
from .model import get_default_llm
from ..tools.memory import get_checkpointer


def build_research_graph(max_web: int = 5, max_pubmed: int = 5, async_mode: bool = False) -> StateGraph:
    """
    Build the LangGraph workflow for health research.
    
    Args:
        max_web: Maximum web search results
        max_pubmed: Maximum PubMed search results  
        async_mode: Whether to use async mode
        
    Returns:
        Compiled StateGraph ready for execution
    """
    # Create the graph
    workflow = StateGraph(ResearchState)
    
    # Add nodes
    workflow.add_node("plan", plan_queries)
    workflow.add_node("web", do_web)
    workflow.add_node("pubmed", do_pubmed)
    workflow.add_node("synthesize", synthesize)
    workflow.add_node("extract_facts", extract_facts)
    
    # Set entry point
    workflow.set_entry_point("plan")
    
    # Add edges - both web and pubmed run in parallel after planning
    workflow.add_edge("plan", "web")
    workflow.add_edge("plan", "pubmed")
    # Both web and pubmed feed into synthesize
    workflow.add_edge("web", "synthesize")
    workflow.add_edge("pubmed", "synthesize")
    workflow.add_edge("synthesize", "extract_facts")
    workflow.add_edge("extract_facts", END)
    
    # Compile with checkpointer
    if async_mode:
        # For async mode, don't use checkpointer for now to avoid the async context issue
        # TODO: Implement proper async checkpointer handling
        return workflow.compile()
    else:
        checkpointer = get_checkpointer(async_mode=False)
        return workflow.compile(checkpointer=checkpointer)


def build_research_graph_sync(max_web: int = 5, max_pubmed: int = 5) -> StateGraph:
    """Build synchronous version of the research graph."""
    return build_research_graph(max_web=max_web, max_pubmed=max_pubmed, async_mode=False)


def build_research_graph_async(max_web: int = 5, max_pubmed: int = 5) -> StateGraph:
    """Build asynchronous version of the research graph."""
    return build_research_graph(max_web=max_web, max_pubmed=max_pubmed, async_mode=True)
