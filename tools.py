"""
tools.py — LangChain tools for JARVIS research pipeline.
Upgraded: WebBaseLoader replaces manual BeautifulSoup scraping.
"""

from langchain.tools import tool
from langchain_community.document_loaders import WebBaseLoader
from tavily import TavilyClient
import os, re
from dotenv import load_dotenv

load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


# ── 1. Web Search ─────────────────────────────────────────────────────────────

@tool
def web_search(query: str) -> str:
    """Search the web for recent, reliable information. Returns titles, URLs and snippets."""
    results = tavily.search(query=query, max_results=5)
    out = []
    for r in results["results"]:
        out.append(
            f"Title: {r['title']}\nURL: {r['url']}\nSnippet: {r['content'][:300]}\n"
        )
    return "\n----\n".join(out)


# ── 2. Multi-URL WebBaseLoader ─────────────────────────────────────────────────

@tool
def load_urls(urls_str: str) -> str:
    """
    Load and extract clean content from one or more URLs (comma-separated).
    Uses LangChain WebBaseLoader — much cleaner than raw scraping.
    Returns combined text from all URLs (up to 4000 chars each).
    """
    urls = [u.strip() for u in urls_str.split(",") if u.strip()]
    if not urls:
        return "No valid URLs provided."

    combined = []
    for url in urls[:5]:           # cap at 5 URLs
        try:
            loader = WebBaseLoader(url)
            loader.requests_kwargs = {"timeout": 10, "headers": {"User-Agent": "Mozilla/5.0"}}
            docs = loader.load()
            if docs:
                text = docs[0].page_content[:1500]
                combined.append(f"=== SOURCE: {url} ===\n{text}")
        except Exception as e:
            combined.append(f"=== SOURCE: {url} ===\nCould not load: {e}")

    return "\n\n".join(combined) if combined else "No content loaded."


# ── 3. URL Extractor helper (not a tool, used by pipeline) ───────────────────

def extract_urls_from_text(text: str, max_urls: int = 5) -> list[str]:
    """Pull raw URLs out of any text blob (search results, agent output, etc.)."""
    pattern = r"https?://[^\s\)\]\,\"\'<>]+"
    found = re.findall(pattern, text)
    # deduplicate while preserving order
    seen, unique = set(), []
    for u in found:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique[:max_urls]