"""
LangGraph nodes for the health research assistant.
"""
from typing import Dict, List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from .model import get_default_llm
from assistant.tools.web import web_search_and_scrape
from assistant.tools.pubmed import pubmed_search


def _format_history(history: List[Dict]) -> str:
    """Convert conversation history to formatted text."""
    lines = []
    for turn in history[-20:]:  # Last 20 turns
        role = turn.get("role", "user")
        content = turn.get("content", "")
        lines.append(f"{role.upper()}: {content}")
    return "\n".join(lines)


def plan_node(state: Dict) -> Dict:
    """Generate a research plan based on the question and history."""
    llm = get_default_llm()
    history_text = _format_history(state.get("history", []))
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Bạn là trợ lý nghiên cứu y khoa cẩn trọng. Hãy lập kế hoạch ngắn gọn (3–6 bước) để trả lời câu hỏi, có xét đến ngữ cảnh trước đó nếu liên quan."),
        ("human", "Ngữ cảnh trước đó (có thể trống):\n{history}\n\nCâu hỏi: {question}\nVui lòng xuất kế hoạch theo dạng gạch đầu dòng."),
    ])
    
    chain = prompt | llm | StrOutputParser()
    plan = chain.invoke({
        "question": state.get("question", ""),
        "history": history_text,
    })
    
    return {**state, "plan": plan}


def research_node(state: Dict, max_web: int, max_pubmed: int) -> Dict:
    """Conduct web and PubMed research based on the question."""
    question = state.get("question", "")
    
    # Search web and PubMed
    web_results = web_search_and_scrape(question, max_results=max_web)
    pubmed_results = pubmed_search(question, max_results=max_pubmed)
    
    # Combine and format sources
    sources = []
    for result in web_results:
        sources.append({"type": "web", **result})
    for result in pubmed_results:
        sources.append({"type": "pubmed", **result})
    
    # Create research notes
    notes = []
    for source in sources:
        if source.get("type") == "web":
            content = source.get("content", "")[:1200]
            notes.append(f"WEB | {source.get('title', '')} | {content}")
        else:
            abstract = source.get("abstract", "")[:1200]
            notes.append(f"PUBMED | {source.get('title', '')} | {abstract}")
    
    return {**state, "notes": notes, "sources": sources}


def write_node(state: Dict) -> Dict:
    """Generate the final response based on research findings."""
    llm = get_default_llm()
    history_text = _format_history(state.get("history", []))
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Bạn là bác sĩ lâm sàng kiêm nhà nghiên cứu. Hãy viết câu trả lời mạch lạc, thận trọng; tôn trọng ngữ cảnh hội thoại trước đó."),
        ("human", "Ngữ cảnh trước đó (có thể trống):\n{history}\n\nCâu hỏi: {question}\nKế hoạch: {plan}\nGhi chú: {notes}\nHãy viết bản thảo gồm 6–10 đoạn ngắn và liệt kê nguồn tham khảo ở cuối."),
    ])
    
    chain = prompt | llm | StrOutputParser()
    draft = chain.invoke({
        "history": history_text,
        "question": state.get("question", ""),
        "plan": state.get("plan", ""),
        "notes": "\n".join(state.get("notes", []))[:4000],
    })
    
    # Generate citations
    citations = []
    for source in state.get("sources", [])[:20]:
        citations.append({
            "title": source.get("title") or source.get("journal") or "(không tiêu đề)",
            "url": source.get("url", "")
        })
    
    return {
        **state, 
        "draft": draft, 
        "final": draft, 
        "citations": citations
    }