"""
Memory management utilities for Health Research Assistant.

This module provides:
- Checkpointer: Uses official langgraph-checkpoint-sqlite package for graph state persistence
- LTM (Long-Term Memory): Custom SQLite helper for user profiles and conversation history
"""
import os
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from .ltm_sqlite import upsert_profile, read_profile, add_collection_note, fetch_collection

DB_PATH = os.getenv("MEMORY_DB", ".memory/graph_memory.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def get_checkpointer(async_mode: bool = False):
    """
    Get appropriate checkpointer for LangGraph state persistence.
    
    Args:
        async_mode: Whether to return async checkpointer for async operations
        
    Returns:
        SqliteSaver or AsyncSqliteSaver instance for state persistence
    """
    if async_mode:
        # Return the async context manager for AsyncSqliteSaver
        # The graph will handle the async context properly
        return AsyncSqliteSaver.from_conn_string(DB_PATH)
    else:
        # Use regular SqliteSaver for sync operations
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        return SqliteSaver(conn)

# Re-export LTM APIs for use in processing nodes
__all__ = [
    "get_checkpointer",
    "upsert_profile", "read_profile", "add_collection_note", "fetch_collection"
]
