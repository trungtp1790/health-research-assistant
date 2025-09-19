"""
Web search and scraping utilities with robust SSL handling.
"""
import os
import ssl
import warnings
from typing import List, Dict
from urllib3.util.ssl_ import create_urllib3_context
import requests
from requests.adapters import HTTPAdapter
from bs4 import BeautifulSoup

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS

# Configure SSL environment
os.environ.update({
    'PYTHONHTTPSVERIFY': '0',
    'CURL_CA_BUNDLE': ''
})

# Suppress SSL warnings
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configure SSL context
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False
ssl_context.verify_mode = ssl.CERT_NONE


class SSLAdapter(HTTPAdapter):
    """Custom HTTP adapter that disables SSL verification."""
    
    def init_poolmanager(self, *args, **kwargs):
        context = create_urllib3_context()
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        kwargs['ssl_context'] = context
        return super().init_poolmanager(*args, **kwargs)


def web_search_and_scrape(query: str, max_results: int = 5, timeout_s: int = 10) -> List[Dict]:
    """
    Search the web with DuckDuckGo and scrape content for each result.
    
    Args:
        query: Search query string
        max_results: Maximum number of results to return
        timeout_s: Request timeout in seconds
        
    Returns:
        List of dictionaries containing title, url, snippet, and content
    """
    results = []
    
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            
            with DDGS() as ddgs:
                for item in ddgs.text(query, max_results=max_results):
                    result = {
                        "title": item.get("title", ""),
                        "url": item.get("href") or item.get("url", ""),
                        "snippet": item.get("body") or item.get("snippet", ""),
                        "content": ""
                    }
                    
                    if result["url"]:
                        result["content"] = _fetch_page_text(result["url"], timeout_s)
                    
                    results.append(result)
                    
    except Exception as e:
        print(f"Warning: Search failed: {e}")
        return []
    
    return results


def _fetch_page_text(url: str, timeout_s: int) -> str:
    """
    Fetch and extract text content from a web page.
    
    Args:
        url: URL to fetch
        timeout_s: Request timeout in seconds
        
    Returns:
        Extracted text content (max 10000 characters)
    """
    try:
        session = requests.Session()
        session.mount('https://', SSLAdapter())
        session.mount('http://', SSLAdapter())
        session.verify = False
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        response = session.get(
            url, 
            headers=headers, 
            timeout=timeout_s, 
            allow_redirects=True
        )
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "lxml")
        
        # Remove unwanted tags
        for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
            tag.decompose()
        
        # Extract and clean text
        text = soup.get_text(separator=" ", strip=True)
        text = " ".join(text.split())
        
        return text[:10000]
        
    except Exception:
        return ""