from typing import List, Dict
import os
from pymed import PubMed


def pubmed_search(query: str, max_results: int = 5) -> List[Dict]:
	"""Search PubMed and return structured results with url and abstract."""
	email = os.getenv("NCBI_EMAIL") or ""

	pubmed = PubMed(tool="langgraph-assistant", email=email)
	results = pubmed.query(query, max_results=max_results)

	output: List[Dict] = []
	for article in results:
		rec = article.toDict()
		title = rec.get("title") or ""
		pub_date = (rec.get("publication_date") or "")
		journal = (rec.get("journal") or "")
		abstract = (rec.get("abstract") or "")
		id_ = rec.get("pubmed_id") or ""
		url = f"https://pubmed.ncbi.nlm.nih.gov/{id_.split('\n')[0]}" if id_ else ""
		output.append({
			"title": title,
			"journal": journal,
			"date": str(pub_date),
			"abstract": abstract,
			"url": url,
		})
	return output
