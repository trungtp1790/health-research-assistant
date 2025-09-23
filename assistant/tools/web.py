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


def _is_medical_result(title: str, snippet: str, url: str) -> bool:
    """Heuristic filter to keep medically relevant sources.
    - Prefer trusted medical domains
    - Otherwise require medical keywords in title/snippet
    """
    title_l = (title or "").lower()
    snippet_l = (snippet or "").lower()
    url_l = (url or "").lower()

    trusted_domains = [
        "who.int", "nih.gov", "ncbi.nlm.nih.gov", "pubmed.ncbi.nlm.nih.gov", "cdc.gov",
        "nejm.org", "thelancet.com", "jamanetwork.com", "bmj.com", "nature.com",
        "sciencedirect.com", "cochranelibrary.com", "cochrane.org", "ema.europa.eu",
        "fda.gov", "mayoclinic.org", "oxfordacademic.com", "nature.com"
    ]
    if any(d in url_l for d in trusted_domains):
        return True

    medical_keywords = [
        "randomized", "systematic review", "meta-analysis", "cohort", "trial",
        "guideline", "recommendation", "clinical", "risk", "symptom", "treatment",
        "therapy", "disease", "patient", "prevalence", "incidence", "medicine",
        "y khoa", "hướng dẫn", "khuyến cáo", "điều trị", "bệnh", "triệu chứng"
    ]
    text = f"{title_l} {snippet_l}"
    return any(k in text for k in medical_keywords)


def web_search_and_scrape(query: str, max_results: int = 5, timeout_s: int = 10) -> List[Dict]:
    """
    Search the web with DuckDuckGo and scrape content for each result.
    
    Performs medical-focused web search and content extraction with robust
    error handling and SSL configuration for reliable operation.
    
    Args:
        query: Search query string
        max_results: Maximum number of results to return
        timeout_s: Request timeout in seconds
        
    Returns:
        List of dictionaries containing title, url, snippet, and content
    """
    results = []
    
    if not query or not query.strip():
        return results
    
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            
            with DDGS() as ddgs:
                search_results = ddgs.text(query, max_results=max_results * 3)  # Get more to filter
                
                for item in search_results:
                    if len(results) >= max_results:
                        break
                        
                    result = {
                        "title": item.get("title", "").strip(),
                        "url": (item.get("href") or item.get("url", "")).strip(),
                        "snippet": (item.get("body") or item.get("snippet", "")).strip(),
                        "content": ""
                    }
                    
                    # Skip empty or invalid results
                    if not result["title"] or not result["url"]:
                        continue
                    
                    # Filter for medical relevance
                    if not _is_medical_result(result["title"], result["snippet"], result["url"]):
                        continue
                    
                    # Fetch page content
                    try:
                        result["content"] = _fetch_page_text(result["url"], timeout_s)
                    except Exception as e:
                        # Continue with snippet-only result if scraping fails
                        result["content"] = result["snippet"]
                    
                    results.append(result)
                    
    except Exception as e:
        # Return empty list on search failure rather than crashing
        print(f"Warning: Web search failed for query '{query}': {e}")
        return []
    
    return results


def _fetch_page_text(url: str, timeout_s: int) -> str:
    """
    Fetch and extract text content from a web page with robust error handling.
    
    Uses custom SSL configuration and content filtering to extract relevant
    text content while handling various web page structures and errors.
    
    Args:
        url: URL to fetch
        timeout_s: Request timeout in seconds
        
    Returns:
        Extracted text content (max 10000 characters)
    """
    if not url or not url.strip():
        return ""
    
    try:
        session = requests.Session()
        session.mount('https://', SSLAdapter())
        session.mount('http://', SSLAdapter())
        session.verify = False
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
        
        response = session.get(
            url, 
            headers=headers, 
            timeout=timeout_s, 
            allow_redirects=True
        )
        response.raise_for_status()
        
        # Check content type
        content_type = response.headers.get('content-type', '').lower()
        if 'text/html' not in content_type:
            return ""
        
        soup = BeautifulSoup(response.text, "lxml")
        
        # Remove unwanted tags and elements
        unwanted_tags = ["script", "style", "noscript", "nav", "footer", "header", 
                        "aside", "form", "button", "input", "select", "textarea"]
        for tag in soup(unwanted_tags):
            tag.decompose()
        
        # Remove elements with common ad/analytics classes
        unwanted_classes = ["ad", "ads", "advertisement", "analytics", "tracking", 
                           "cookie", "popup", "modal", "overlay"]
        for class_name in unwanted_classes:
            for element in soup.find_all(class_=lambda x: x and class_name in x.lower()):
                element.decompose()
        
        # Extract and clean text
        text = soup.get_text(separator=" ", strip=True)
        text = " ".join(text.split())
        
        # Limit content length and return
        return text[:10000]
        
    except requests.exceptions.Timeout:
        print(f"Timeout fetching {url}")
        return ""
    except requests.exceptions.RequestException as e:
        print(f"Request error fetching {url}: {e}")
        return ""
    except Exception as e:
        print(f"Unexpected error fetching {url}: {e}")
        return ""