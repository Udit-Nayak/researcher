"""
ArXiv API client for searching and retrieving academic papers.
Uses the arxiv Python library to fetch papers from ArXiv.
"""

import logging
import sys
from pathlib import Path
from typing import List
import arxiv

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from models.schemas import RawResult
from utils.resilience import query_cache

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def search_arxiv(query: str, max_results: int = 3) -> List[RawResult]:
    """
    Search ArXiv for papers matching the query.
    Uses in-memory cache to avoid duplicate API calls.
    
    Args:
        query: Search query string (e.g., "transformer attention mechanism")
        max_results: Maximum number of results to return (default: 3)
    
    Returns:
        List of RawResult objects with ArXiv paper metadata
    
    Raises:
        Exception: If the search fails, logs error and returns empty list
    """
    # Check cache first
    cache_key = f"arxiv:{query.lower()}"
    cached_results = query_cache.get(cache_key)
    if cached_results is not None:
        logger.info(f"Cache hit for ArXiv query: {query}")
        return cached_results
    
    logger.info(f"Searching ArXiv for: {query}")
    
    results = []
    
    try:
        # Create a client and search
        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.Relevance,
            sort_order=arxiv.SortOrder.Descending
        )
        
        for entry in client.results(search):
            try:
                # Extract paper information
                raw_result = RawResult(
                    title=entry.title,
                    url=entry.entry_id,
                    source_type="arxiv",
                    snippet=entry.summary,
                    published_date=entry.published.strftime("%Y-%m-%d") if entry.published else None,
                    pdf_url=entry.pdf_url
                )
                results.append(raw_result)
                logger.debug(f"Added result: {entry.title}")
            except Exception as e:
                logger.warning(f"Failed to parse ArXiv result: {e}")
                continue
        
        # Cache results
        query_cache.set(cache_key, results)
        logger.info(f"Successfully retrieved {len(results)} results from ArXiv (cached)")
        return results
    
    except Exception as e:
        logger.error(f"ArXiv search failed for query '{query}': {e}")
        return []


if __name__ == "__main__":
    # Test the ArXiv search
    print("=" * 70)
    print("Testing ArXiv Client")
    print("=" * 70)
    
    test_query = "transformer attention mechanism"
    print(f"\nSearching for: {test_query}")
    
    results = search_arxiv(test_query, max_results=3)
    
    if results:
        print(f"\n✅ Successfully retrieved {len(results)} results:")
        for i, result in enumerate(results, 1):
            print(f"\n[{i}] {result.title}")
            print(f"    URL: {result.url}")
            print(f"    PDF: {result.pdf_url}")
            print(f"    Published: {result.published_date}")
            print(f"    Snippet: {result.snippet[:150]}...")
    else:
        print("\n❌ No results found or search failed")
