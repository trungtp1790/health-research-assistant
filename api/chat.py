import os
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict, Optional
from dotenv import load_dotenv

from assistant.graph.build import build_research_graph
from assistant.graph.state import ResearchState
from assistant.tools.memory import JsonMemoryStore

load_dotenv()
app = FastAPI()


class ChatRequest(BaseModel):
	session: str
	message: str
	history: Optional[List[Dict]] = None
	max_web: int = 5
	max_pubmed: int = 5


class ChatResponse(BaseModel):
	answer: str
	history: List[Dict]
	citations: List[Dict]


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
	graph = build_research_graph(max_web=req.max_web, max_pubmed=req.max_pubmed)
	store = JsonMemoryStore()

	# Merge provided history with stored history (stored first)
	stored = store.load(req.session)
	history = stored
	if req.history:
		history = stored + req.history

	state: ResearchState = {
		"question": req.message,
		"plan": "",
		"notes": [],
		"sources": [],
		"draft": "",
		"final": "",
		"citations": [],
		"history": history,
	}

	out = graph.invoke(state)
	answer = out.get("final") or out.get("draft") or "(Không có nội dung)"
	store.append(req.session, "user", req.message)
	store.append(req.session, "assistant", answer)

	return ChatResponse(
		answer=answer,
		history=store.load(req.session),
		citations=out.get("citations", []),
	)
