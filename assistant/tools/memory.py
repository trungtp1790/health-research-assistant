"""
JSON-based memory store for conversation history.
"""
import json
import os
from typing import List, Dict


class JsonMemoryStore:
    """Simple JSON-based memory store for conversation history."""
    
    def __init__(self, base_path: str = ".memory") -> None:
        self.base_path = base_path
        os.makedirs(self.base_path, exist_ok=True)
    
    def _get_path(self, session: str) -> str:
        """Get the file path for a session."""
        return os.path.join(self.base_path, f"{session}.json")
    
    def load(self, session: str) -> List[Dict]:
        """
        Load conversation history for a session.
        
        Args:
            session: Session identifier
            
        Returns:
            List of conversation turns
        """
        path = self._get_path(session)
        if not os.path.exists(path):
            return []
        
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    
    def append(self, session: str, role: str, content: str) -> None:
        """
        Append a new message to the conversation history.
        
        Args:
            session: Session identifier
            role: Message role (user/assistant)
            content: Message content
        """
        history = self.load(session)
        history.append({"role": role, "content": content})
        
        try:
            with open(self._get_path(session), "w", encoding="utf-8") as f:
                json.dump(history, f, ensure_ascii=False, indent=2)
        except IOError as e:
            print(f"Warning: Failed to save memory: {e}")