from typing import Dict, List
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from .model import get_default_llm
from ..tools.web import web_search_and_scrape
from ..tools.pubmed import pubmed_search


def _history_to_text(history: List[Dict]) -> str:
	lines: List[str] = []
	for turn in history[-20:]:  # last 20 turns
		role = turn.get("role", "user")
		content = turn.get("content", "")
		lines.append(f"{role.upper()}: {content}")
	return "\n".join(lines)


def plan_node(state: Dict) -> Dict:
	llm = get_default_llm()
	history_text = _history_to_text(state.get("history", []))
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
	question = state.get("question", "")
	plan = state.get("plan", "")

	web_results = web_search_and_scrape(question, max_results=max_web)
	pm_results = pubmed_search(question, max_results=max_pubmed)

	sources: List[Dict] = []
	for r in web_results:
		sources.append({"type": "web", **r})
	for r in pm_results:
		sources.append({"type": "pubmed", **r})

	notes: List[str] = []
	for s in sources:
		if s.get("type") == "web":
			content = s.get("content", "")[:1200]
			notes.append(f"WEB | {s.get('title','')} | {content}")
		else:
			abs_text = (s.get("abstract") or "")[:1200]
			notes.append(f"PUBMED | {s.get('title','')} | {abs_text}")

	return {**state, "notes": notes, "sources": sources}


def write_node(state: Dict) -> Dict:
	llm = get_default_llm()
	history_text = _history_to_text(state.get("history", []))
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

	citations: List[Dict] = []
	for s in state.get("sources", [])[:20]:
		citations.append({
			"title": s.get("title") or s.get("journal") or "(không tiêu đề)",
			"url": s.get("url", "")
		})
	return {**state, "draft": draft, "final": draft, "citations": citations}
