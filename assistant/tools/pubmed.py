"""
PubMed search utilities for health research.
"""
import os
from typing import List, Dict
from pymed import PubMed


def pubmed_search(query: str, max_results: int = 5) -> List[Dict]:
    """
    Search PubMed and return structured results.
    
    Args:
        query: Search query string
        max_results: Maximum number of results to return
        
    Returns:
        List of dictionaries containing article information
    """
    email = os.getenv("NCBI_EMAIL", "")
    pubmed = PubMed(tool="langgraph-assistant", email=email)
    results = pubmed.query(query, max_results=max_results)
    
    articles = []
    for article in results:
        record = article.toDict()
        pubmed_id = record.get("pubmed_id", "")
        
        articles.append({
            "title": record.get("title", ""),
            "journal": record.get("journal", ""),
            "date": str(record.get("publication_date", "")),
            "abstract": record.get("abstract", ""),
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pubmed_id.split('\n')[0]}" if pubmed_id else ""
        })
    
    return articles