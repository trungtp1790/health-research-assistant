"""
LangGraph processing nodes for health research workflow.

This module contains the core processing nodes:
- plan_queries: Decompose user question into 2-4 focused sub-queries
- do_web / do_pubmed: Execute parallel searches for each sub-query (fan-out)
- synthesize: Combine evidence using LLM to generate response + save to LTM (reduce)
- extract_facts: Extract key medical facts for LTM storage
"""

from typing import Dict, Any, List
from assistant.tools.web import web_search_and_scrape
from assistant.tools.pubmed import pubmed_search
from assistant.tools.ltm_sqlite import add_collection_note, fetch_collection, read_profile, upsert_profile
from .model import get_default_llm
import os

# LLM will be initialized when needed


def _detect_language(text: str) -> str:
    """
    Lightweight language detection for health research queries.
    
    Returns 'vi' if Vietnamese diacritics or common Vietnamese medical terms
    are detected; otherwise returns 'en'. This enables appropriate language
    responses without external dependencies.
    
    Args:
        text: Input text to analyze
        
    Returns:
        Language code ('vi' for Vietnamese, 'en' for English)
    """
    if not text:
        return "en"
    
    # Vietnamese diacritics
    vi_markers = "áàảãạăắằẳẵặâấầẩẫậéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵđÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴĐ"
    if any(ch in text for ch in vi_markers):
        return "vi"
    
    # Common Vietnamese medical terms
    common_vi_words = [
        "và", "là", "của", "không", "điều", "bệnh", "người", "khuyến", 
        "cập nhật", "nghiên cứu", "điều trị", "triệu chứng", "y khoa", 
        "bác sĩ", "thuốc", "phương pháp"
    ]
    lowered = text.lower()
    if any(w in lowered for w in common_vi_words):
        return "vi"
    
    return "en"


async def plan_queries(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Decompose user query into focused sub-queries for parallel research.
    
    Takes the original user question and breaks it down into 2-4 specific,
    searchable sub-queries that can be processed in parallel for comprehensive
    research coverage.
    
    Args:
        state: Research state containing user_query
        
    Returns:
        Dict with sub_queries list, notes, and empty result lists for initialization
    """
    llm = get_default_llm()
    prompt = (
        "Break the medical research question into 2-4 focused search queries. "
        "Be specific about condition, population, comparator, outcome if applicable.\n\n"
        f"Question: {state['user_query']}\n"
        "Return one query per line."
    )
    try:
        resp = await llm.ainvoke(prompt)
        lines = [ln.strip("- ").strip() for ln in resp.content.split("\n") if ln.strip()]
        sub_qs = lines[:4] if len(lines) > 4 else lines
        
        # Ensure we have at least 2 queries to avoid dead-end scenarios
        if len(sub_qs) < 2:
            sub_qs.append(state["user_query"])

        return {
            "web_results": [], 
            "pubmed_results": [], 
            "sub_queries": sub_qs,
            "current_sub_query": sub_qs[0] if sub_qs else state["user_query"]
        }
    except Exception as e:
        # Fallback to original query if planning fails
        return {
            "web_results": [], 
            "pubmed_results": [], 
            "sub_queries": [state["user_query"]],
            "current_sub_query": state["user_query"]
        }


async def do_web(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute web search and content scraping for a sub-query.
    
    Performs DuckDuckGo search and scrapes content from medical sources.
    Runs the synchronous web_search_and_scrape function in a thread pool
    to avoid blocking the async event loop.
    
    Args:
        state: Research state containing current_sub_query
        
    Returns:
        Dict with web_results containing scraped content
    """
    import asyncio
    
    try:
        query = state.get("current_sub_query", state.get("user_query", ""))
        if not query:
            return {"web_results": []}
        
        # Run synchronous function in thread pool to avoid blocking
        pages = await asyncio.get_event_loop().run_in_executor(
            None, web_search_and_scrape, query, 5
        )
        
        return {
            "web_results": pages
        }
    except Exception as e:
        return {
            "web_results": []
        }


async def do_pubmed(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute PubMed search for medical literature.
    
    Searches PubMed database for relevant medical literature including
    abstracts, PMIDs, and URLs. Can be filtered for specific study types
    like RCTs or meta-analyses using PubMed query syntax.
    
    Args:
        state: Research state containing current_sub_query
        
    Returns:
        Dict with pubmed_results containing medical literature
    """
    import asyncio
    
    try:
        query = state.get("current_sub_query", state.get("user_query", ""))
        if not query:
            return {"pubmed_results": []}
        
        # Run synchronous function in thread pool to avoid blocking
        results = await asyncio.get_event_loop().run_in_executor(
            None, pubmed_search, query, 5
        )
        
        return {
            "pubmed_results": results
        }
    except Exception as e:
        return {
            "pubmed_results": []
        }

def _truncate_words(text: str, max_words: int) -> str:
    """
    Truncate text to specified word count with ellipsis.
    
    Args:
        text: Input text to truncate
        max_words: Maximum number of words
        
    Returns:
        Truncated text with ellipsis if needed
    """
    words = text.split()
    return " ".join(words[:max_words]) + ("…" if len(words) > max_words else "")


def _soft_trim_to_boundary(text: str, max_words: int, tolerance_ratio: float = 0.25) -> str:
    """
    Intelligently trim text to approximate word count while preserving sentence boundaries.
    
    Allows text to exceed the target by a tolerance ratio (default 25%). If trimming
    is necessary, attempts to cut at sentence boundaries (., !, ?) to maintain
    readability. Falls back to word-based truncation if no sentence boundary is found.
    
    Args:
        text: Input text to trim
        max_words: Target word count
        tolerance_ratio: Allowable overage ratio (0.25 = 25% over target)
        
    Returns:
        Trimmed text maintaining sentence boundaries when possible
    """
    words = text.split()
    if not words:
        return text
    
    allowed = int(max_words * (1 + max(0.0, tolerance_ratio)))
    if len(words) <= allowed:
        return text
    
    # Try to find sentence boundary
    joined = " ".join(words[:allowed])
    cut_idx = max(joined.rfind(". "), joined.rfind("! "), joined.rfind("? "))
    
    if cut_idx == -1:
        return _truncate_words(text, max_words)
    
    return joined[:cut_idx + 1].strip()

async def synthesize(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Synthesize research evidence into comprehensive response using LLM.
    
    Combines web and PubMed search results to generate an evidence-based response
    with proper citations. Includes caveats about population and study limitations.
    Saves the summary and citations to LTM for future reference if profile_id
    and collection are provided.
    
    Args:
        state: Research state containing web_results, pubmed_results, user_query, etc.
        
    Returns:
        Dict with messages containing the synthesized response and citations
    """
    llm = get_default_llm()
    max_words = state.get("max_words") or 160
    evidence = state.get("web_results", []) + state.get("pubmed_results", [])

    # Recall lightweight LTM for personalization/context
    profile_id = state.get("profile_id")
    memory_brief = ""
    if profile_id:
        try:
            prof = read_profile(profile_id) or {}
            prof_bits = []
            if prof.get("name"): prof_bits.append(f"name={prof.get('name')}")
            if prof.get("persona"): prof_bits.append(f"persona={prof.get('persona')}")
            if prof_bits:
                memory_brief += "Profile: " + ", ".join(prof_bits) + "\n"
        except Exception:
            pass
        try:
            facts = fetch_collection(("health", profile_id, "facts"))[:5]
            if facts:
                joined = "; ".join([(f.get("facts") or f.get("text") or "").strip()[:200] for f in facts if f])
                if joined:
                    memory_brief += f"Facts: {joined}\n"
        except Exception:
            pass
        try:
            turns = fetch_collection(("health", profile_id, "dialogue"))[:3]
            if turns:
                brief_turns = []
                for t in turns:
                    q = (t.get("q") or "").strip()[:120]
                    a = (t.get("a") or "").strip()[:160]
                    if q or a:
                        brief_turns.append(f"Q:{q} A:{a}")
                if brief_turns:
                    memory_brief += "Recent turns: " + " | ".join(brief_turns) + "\n"
        except Exception:
            pass
    # Rút ngắn để prompt không bùng nổ
    brief = "\n".join([
        f"- {e.get('title','')}: {e.get('snippet','') or (e.get('abstract','')[:200] + '...')}"
        for e in evidence[:10]
    ])

    # Assemble citations from both sources
    refs = []
    for p in state.get("web_results", [])[:10]:
        refs.append({"title": p.get("title", ""), "url": p.get("url", ""), "source": "web"})
    for r in state.get("pubmed_results", [])[:10 - len(refs)]:
        refs.append({"title": r.get("title", ""), "url": r.get("url", ""), "source": "pubmed"})
    ref_map = {i + 1: c for i, c in enumerate(refs)}

    lang = _detect_language(state['user_query'])
    if lang == "vi":
        lang_instr = (
            f"Trả lời bằng tiếng Việt, ngắn gọn (≤ {max_words} từ), dựa trên bằng chứng, "
            "chèn số tham chiếu dạng [1], [2]. Nêu rõ giới hạn (quần thể, thiết kế nghiên cứu). "
            "Tránh ngôn ngữ mang tính tư vấn điều trị."
        )
    else:
        lang_instr = (
            f"Answer in English, concise (≤ {max_words} words), evidence-based, "
            "with inline reference numbers like [1], [2]. List caveats (population, study design). "
            "Avoid clinical advice language."
        )

    prompt = (
        f"You are a medical research assistant. {lang_instr}\n\n"
        + (f"Known user context (from LTM):\n{memory_brief}\n" if memory_brief else "")
        + f"Evidence snippets:\n{brief}\n\n"
        + f"User question: {state['user_query']}\n\n"
        + f"Answer:\n"
    )
    out = await llm.ainvoke(prompt)
    raw_answer = out.content.strip()
    # Allow expanded answers to be complete; otherwise trim softly to keep coherence
    if int(max_words) >= 300:
        answer = raw_answer
    else:
        answer = _soft_trim_to_boundary(raw_answer, int(max_words))

    # Lưu LTM (summary)
    if state.get("profile_id") and state.get("collection"):
        add_collection_note(
            ("health", state["profile_id"], state["collection"]),
            {
                "query": state["user_query"],
                "summary": answer,
                "citations": refs,  # chỉ lưu tối đa 10 refs gần nhất
            },
        )
        # Also store a concise dialogue turn for future recall
        try:
            add_collection_note(("health", state["profile_id"], "dialogue"), {"q": state["user_query"], "a": answer})
        except Exception:
            pass

    # Đưa answer + chú thích vào messages
    return {"messages": [("assistant", answer)], "citations": refs}

async def extract_facts(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract key medical facts and user information from the query.
    
    Uses LLM to identify relevant medical facts (conditions, medications, allergies)
    from the user query. Also performs heuristic extraction of user names for
    profile building. Stores extracted information in LTM for future reference.
    
    Args:
        state: Research state containing user_query and profile_id
        
    Returns:
        Dict with notes containing extracted facts
    """
    try:
        llm = get_default_llm()
        text = state.get('user_query', '')
        
        if not text:
            # Always write to at least one key to satisfy LangGraph policy
            return {"notes": ["No user query provided for fact extraction."]}
        
        # Extract medical facts using LLM
        prompt = (
            "Extract key medical facts from this text as a short bullet list. "
            "Include conditions, medications, allergies, symptoms, or treatments mentioned. "
            f"Text: {text}"
        )
        
        facts_response = await llm.ainvoke(prompt)
        facts = facts_response.content if facts_response else "No facts extracted"
        
        # Heuristic extraction of user name
        name_val = _extract_user_name(text)
        
        # Store in LTM if profile_id is available
        if state.get("profile_id"):
            try:
                add_collection_note(
                    ("health", state["profile_id"], "facts"), 
                    {"facts": facts, "source": "utterance", "timestamp": text[:100]}
                )
                
                if name_val:
                    existing = read_profile(state["profile_id"]) or {}
                    existing["name"] = name_val
                    upsert_profile(state["profile_id"], existing)
                    
            except Exception as e:
                pass  # Silently continue if fact storage fails
        
        # Surface extracted facts into the state as a note to ensure a write
        note = f"Extracted facts: {facts}" if facts else "No facts extracted"
        return {"notes": [note]}
        
    except Exception as e:
        # Ensure we still write to the state to avoid LangGraph write errors
        return {"notes": ["Fact extraction failed; continuing without facts."]}


def _extract_user_name(text: str) -> str:
    """
    Extract user name from query using heuristic patterns.
    
    Args:
        text: Input text to analyze
        
    Returns:
        Extracted name or None if not found
    """
    try:
        lower = text.lower()
        
        # Vietnamese patterns
        if "tên tôi là" in lower:
            idx = lower.find("tên tôi là") + len("tên tôi là")
            name_parts = text[idx:].strip().split(" ")[:3]
            return " ".join(name_parts).strip(" .,!?:;\n")
        
        # English patterns
        elif "my name is" in lower:
            idx = lower.find("my name is") + len("my name is")
            name_parts = text[idx:].strip().split(" ")[:3]
            return " ".join(name_parts).strip(" .,!?:;\n")
            
    except Exception:
        pass
    
    return None
