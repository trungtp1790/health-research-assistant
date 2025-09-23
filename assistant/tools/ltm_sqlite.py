"""
Lightweight SQLite-based Long-Term Memory (LTM) system for health research assistant.

Provides persistent storage for:
- User profiles and preferences
- Conversation history and dialogue
- Extracted medical facts and knowledge
- Research queries and summaries

Database structure:
- Table: ltm_items(ns TEXT, key TEXT, kind TEXT, ts INTEGER, data TEXT)
- Namespace (ns): Hierarchical path like "health/<profile_id>/facts"
- Key: Unique identifier, typically timestamp-based
- Data: JSON-serialized content
"""
import os, json, sqlite3, time
from typing import Dict, Any, Iterable, List, Optional

DB_PATH = os.getenv("MEMORY_DB", ".memory/graph_memory.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

def _conn():
    """Get database connection with proper table initialization."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS ltm_items(
        ns TEXT, key TEXT, kind TEXT, ts INTEGER, data TEXT
    )""")
    conn.execute("""CREATE INDEX IF NOT EXISTS idx_ltm_ns ON ltm_items(ns, ts)""")
    return conn


def ns_path(parts: Iterable[str]) -> str:
    """
    Convert iterable parts to hierarchical namespace path.
    
    Args:
        parts: Iterable of path components
        
    Returns:
        Forward-slash separated namespace path
    """
    return "/".join(str(p) for p in parts if p is not None)

def upsert_profile(profile_id: str, data: Dict[str, Any]) -> None:
    """
    Create or update user profile data.
    
    Args:
        profile_id: Unique user identifier
        data: Profile data dictionary to store
    """
    ns = ns_path(("profile",))
    key = str(profile_id)
    conn = _conn()
    try:
        # Simple upsert: delete old → insert new
        conn.execute("DELETE FROM ltm_items WHERE ns=? AND key=?", (ns, key))
        conn.execute("INSERT INTO ltm_items(ns,key,kind,ts,data) VALUES(?,?,?,?,?)",
                     (ns, key, "profile", int(time.time()), json.dumps(data)))
        conn.commit()
    finally:
        conn.close()


def read_profile(profile_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieve user profile data.
    
    Args:
        profile_id: Unique user identifier
        
    Returns:
        Profile data dictionary or None if not found
    """
    ns = ns_path(("profile",))
    key = str(profile_id)
    conn = _conn()
    try:
        cur = conn.execute("SELECT data FROM ltm_items WHERE ns=? AND key=? ORDER BY ts DESC LIMIT 1", (ns, key))
        row = cur.fetchone()
        return json.loads(row[0]) if row else None
    finally:
        conn.close()

def add_collection_note(path: Iterable[str], item: Dict[str, Any], kind: str = "note") -> None:
    """
    Add an item to a collection with timestamp-based key.
    
    Args:
        path: Collection path components (e.g., ("health", "user123", "facts"))
        item: Data dictionary to store
        kind: Item type identifier (default: "note")
    """
    ns = ns_path(path)
    key = str(int(time.time() * 1000))
    conn = _conn()
    try:
        conn.execute("INSERT INTO ltm_items(ns,key,kind,ts,data) VALUES(?,?,?,?,?)",
                     (ns, key, kind, int(time.time()), json.dumps(item)))
        conn.commit()
    finally:
        conn.close()


def fetch_collection(path: Iterable[str]) -> List[Dict[str, Any]]:
    """
    Retrieve all items from a collection, ordered by timestamp (newest first).
    
    Args:
        path: Collection path components
        
    Returns:
        List of item dictionaries with metadata (key, kind, ts)
    """
    ns = ns_path(path)
    conn = _conn()
    try:
        cur = conn.execute("SELECT key, kind, ts, data FROM ltm_items WHERE ns=? ORDER BY ts DESC LIMIT 500", (ns,))
        rows = cur.fetchall()
        result = []
        for row in rows:
            key, kind, ts, data = row
            try:
                obj = json.loads(data)
            except Exception:
                obj = {"raw": data}
            obj.setdefault("key", key)
            obj.setdefault("kind", kind)
            obj.setdefault("ts", ts)
            result.append(obj)
        return result
    finally:
        conn.close()


def delete_collection(path: Iterable[str]) -> int:
    """
    Delete all items in a collection.
    
    Args:
        path: Collection path components
        
    Returns:
        Number of rows deleted
    """
    ns = ns_path(path)
    conn = _conn()
    try:
        cur = conn.execute("DELETE FROM ltm_items WHERE ns=?", (ns,))
        affected = cur.rowcount
        conn.commit()
        return affected
    finally:
        conn.close()
