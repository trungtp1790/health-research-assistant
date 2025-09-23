"""
State schema for the Health Research Assistant (LangGraph).

This module defines the ResearchState class that extends MessagesState to include
specialized fields for health research workflows. The state includes:
- Web and PubMed search results
- Citations and notes
- User profile information
- Query processing metadata

Reducers are designed to be associative functions for safe parallel execution.
"""

from typing import List, TypedDict, Optional, Dict, Any, Annotated
from langgraph.graph import MessagesState
from langgraph.graph.message import add_messages

# Reducers for the state
def add_notes(existing: List[str], new: List[str]) -> List[str]:
    """Add new notes to existing notes list."""
    return (existing or []) + (new or [])

def add_citations(existing: List[Dict[str, str]], new: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Add new citations to existing citations list."""
    return (existing or []) + (new or [])

def add_web_results(existing: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Add new web results to existing web results list."""
    return (existing or []) + (new or [])

def add_pubmed_results(existing: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Add new PubMed results to existing PubMed results list."""
    return (existing or []) + (new or [])

class ResearchState(MessagesState):
    """State schema for health research workflow.
    
    Extends MessagesState with specialized fields for health research:
    - Web search results with title, url, snippet, and content
    - PubMed search results with abstract, PMID, and metadata
    - Citations and research notes
    - User profile and collection information
    - Query processing metadata including sub-queries
    """
    user_query: str                       # Original user question
    web_results: Annotated[List[Dict[str, Any]], add_web_results]     # Scraped web pages (title, url, snippet, content)
    pubmed_results: Annotated[List[Dict[str, Any]], add_pubmed_results]  # PubMed records (title, url, abstract, pmid)
    notes: Annotated[List[str], add_notes]                      # Intermediate notes, debug/trace
    citations: Annotated[List[Dict[str, str]], add_citations]       # Normalized citations: {title, url, source}
    profile_id: Optional[str]             # User ID for LTM profile association
    collection: Optional[str]             # LTM collection name (e.g., "queries")
    sub_queries: List[str]                # List of sub-queries from plan_queries
    current_sub_query: str                # Current query being processed
    max_words: Optional[int]              # Maximum words for response length control

    def __init__(self, **kwargs):
        """
        Initialize ResearchState ensuring messages field exists.
        
        Args:
            **kwargs: State fields including messages, user_query, etc.
        """
        super().__init__(**kwargs)
        if "messages" not in kwargs:
            self["messages"] = []
