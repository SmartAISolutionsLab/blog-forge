import os
from typing import Tuple
from tavily import TavilyClient
from dotenv import load_dotenv
from utils.logger import get_logger

load_dotenv()

logger = get_logger("search")


def web_search_with_refs(query: str, max_chars: int = 15000) -> Tuple[str, list]:
    """
    Executes an advanced web search using Tavily.
    Returns a tuple of (content_string, references_list) where references_list
    contains dicts with 'title' and 'url' keys.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return "Error: TAVILY_API_KEY not found. Please check your .env file.", []

    client = TavilyClient(api_key=api_key)

    logger.info("Searching for '%s...'", query[:50])

    try:
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=5,
            include_raw_content=True
        )

        context = []
        references = []

        for result in response.get("results", []):
            title = result.get("title", "No Title")
            url = result.get("url", "#")
            raw_text = result.get("raw_content") or result.get("content", "")
            clean_text = " ".join(raw_text.split())

            context.append(f"SOURCE: {title} ({url})\nCONTENT: {clean_text}\n")
            references.append({"title": title, "url": url})

        full_results = "\n---\n".join(context)

        if len(full_results) > max_chars:
            logger.warning("Truncating search results from %d to %d chars.", len(full_results), max_chars)
            full_results = full_results[:max_chars] + "... [Results Truncated for Context Safety]"

        return full_results, references

    except Exception as e:
        return f"Search failed: {str(e)}", []


def web_search(query: str, max_chars: int = 40000) -> str:
    """Backwards-compatible wrapper that returns only the content string."""
    content, _ = web_search_with_refs(query, max_chars)
    return content
