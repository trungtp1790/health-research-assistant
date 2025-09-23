"""
PubMed search utilities for health research.
"""
import os
from typing import List, Dict
from pymed import PubMed


def pubmed_search(query: str, max_results: int = 5) -> List[Dict]:
    """
    Search PubMed and return structured results with robust error handling.
    
    Performs medical literature search on PubMed database with proper
    error handling and result validation for reliable operation.
    
    Args:
        query: Search query string
        max_results: Maximum number of results to return
        
    Returns:
        List of dictionaries containing article information (title, journal, date, abstract, url)
    """
    if not query or not query.strip():
        return []
    
    email = os.getenv("NCBI_EMAIL", "")
    if not email:
        print("Warning: NCBI_EMAIL not set, PubMed search may fail")
        return []
    
    try:
        pubmed = PubMed(tool="langgraph-assistant", email=email)
        results = pubmed.query(query, max_results=max_results)
        
        articles = []
        for article in results:
            try:
                record = article.toDict()
                pubmed_id = record.get("pubmed_id", "")
                
                # Extract clean PMID (handle multi-line IDs)
                clean_pmid = ""
                if pubmed_id:
                    clean_pmid = pubmed_id.split('\n')[0].split('\r')[0].strip()
                
                article_data = {
                    "title": record.get("title", "").strip(),
                    "journal": record.get("journal", "").strip(),
                    "date": str(record.get("publication_date", "")).strip(),
                    "abstract": record.get("abstract", "").strip(),
                    "url": f"https://pubmed.ncbi.nlm.nih.gov/{clean_pmid}" if clean_pmid else "",
                    "pmid": clean_pmid
                }
                
                # Only include articles with valid title and abstract
                if article_data["title"] and article_data["abstract"]:
                    articles.append(article_data)
                    
            except Exception as e:
                print(f"Warning: Error processing PubMed article: {e}")
                continue
        
        return articles
        
    except Exception as e:
        print(f"Warning: PubMed search failed for query '{query}': {e}")
        return []