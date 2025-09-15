from typing import Dict
from langgraph.graph import StateGraph, END

from .state import ResearchState
from .nodes import plan_node, research_node, write_node


def build_research_graph(max_web: int = 5, max_pubmed: int = 5):
	graph = StateGraph(ResearchState)

	def _plan(state: Dict) -> Dict:
		return plan_node(state)

	def _research(state: Dict) -> Dict:
		return research_node(state, max_web=max_web, max_pubmed=max_pubmed)

	def _write(state: Dict) -> Dict:
		return write_node(state)

	graph.add_node("plan", _plan)
	graph.add_node("research", _research)
	graph.add_node("write", _write)

	graph.set_entry_point("plan")
	graph.add_edge("plan", "research")
	graph.add_edge("research", "write")
	graph.add_edge("write", END)

	return graph.compile()
