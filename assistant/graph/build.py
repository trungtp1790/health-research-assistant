"""
LangGraph construction for the health research assistant.
"""
from langgraph.graph import StateGraph, END

from .state import ResearchState
from .nodes import plan_node, research_node, write_node


def build_research_graph(max_web: int = 5, max_pubmed: int = 5):
    """
    Build the research graph with configurable search limits.
    
    Args:
        max_web: Maximum number of web search results
        max_pubmed: Maximum number of PubMed search results
        
    Returns:
        Compiled LangGraph instance
    """
    graph = StateGraph(ResearchState)
    
    # Add nodes
    graph.add_node("plan", plan_node)
    graph.add_node("research", lambda state: research_node(state, max_web, max_pubmed))
    graph.add_node("write", write_node)
    
    # Define workflow
    graph.set_entry_point("plan")
    graph.add_edge("plan", "research")
    graph.add_edge("research", "write")
    graph.add_edge("write", END)
    
    return graph.compile()