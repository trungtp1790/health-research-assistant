from typing import TypedDict, List, Dict


class ResearchState(TypedDict, total=False):
    question: str
    plan: str
    notes: List[str]
    sources: List[Dict]
    draft: str
    final: str
    citations: List[Dict]
    history: List[Dict]
