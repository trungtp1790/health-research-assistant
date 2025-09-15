from typing import List, Dict
import httpx
from bs4 import BeautifulSoup
try:
	from ddgs import DDGS  # new package name
except Exception:  # fallback if not installed
	from duckduckgo_search import DDGS  # type: ignore


def web_search_and_scrape(query: str, max_results: int = 5, timeout_s: int = 10) -> List[Dict]:
	"""Search the web with DuckDuckGo and scrape basic content for each result.

	Returns a list of dicts: {title, url, snippet, content}
	"""
	results: List[Dict] = []
	with DDGS() as ddgs:
		for item in ddgs.text(query, max_results=max_results):
			url = item.get("href") or item.get("url") or ""
			title = item.get("title") or ""
			snippet = item.get("body") or item.get("snippet") or ""
			content = _fetch_page_text(url, timeout_s) if url else ""
			results.append({
				"title": title,
				"url": url,
				"snippet": snippet,
				"content": content,
			})
	return results


def _fetch_page_text(url: str, timeout_s: int) -> str:
	try:
		with httpx.Client(follow_redirects=True, timeout=timeout_s, headers={
			"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) LangGraph-Assistant"
		}) as client:
			resp = client.get(url)
			resp.raise_for_status()
			soup = BeautifulSoup(resp.text, "lxml")
			for tag in soup(["script", "style", "noscript"]):
				tag.decompose()
			text = " ".join(soup.get_text(" ").split())
			return text[:10000]
	except Exception:
		return ""
