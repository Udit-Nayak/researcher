"""
Search Agent - Retrieves academic sources using Tavily and ArXiv.
Runs searches in parallel and deduplicates results by URL.
"""

import logging
import sys
from pathlib import Path
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import os

from dotenv import load_dotenv
from tavily import TavilyClient

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
load_dotenv(Path(__file__).parent.parent / ".env")

from models.schemas import PipelineState, SearchQuery, RawResult
from utils.arxiv_client import search_arxiv
from utils.resilience import query_cache

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Tavily search configuration
TAVILY_INCLUDE_DOMAINS = [
    "arxiv.org",
    "semanticscholar.org",
    "aclanthology.org",
    "ieeexplore.ieee.org",
    "github.com",
    "huggingface.co"
]


def search_tavily(query: str) -> List[RawResult]:
    """
    Search using Tavily API with academic focus.
    Uses in-memory cache to avoid duplicate API calls.
    
    Args:
        query: The search query string
    
    Returns:
        List of RawResult objects from Tavily
        Returns empty list if search fails
    """
    # Check cache first
    cache_key = f"tavily:{query.lower()}"
    cached_results = query_cache.get(cache_key)
    if cached_results is not None:
        logger.debug(f"Cache hit for Tavily query: {query}")
        return cached_results
    
    logger.debug(f"Searching Tavily for: {query}")
    
    try:
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key or api_key == "your_tavily_api_key_here":
            logger.debug("Tavily API key not set, skipping Tavily search")
            return []
        
        client = TavilyClient(api_key=api_key)
        
        response = client.search(
            query=query,
            search_depth="advanced",
            max_results=5,
            include_domains=TAVILY_INCLUDE_DOMAINS
        )
        
        results = []
        for result in response.get("results", []):
            try:
                raw_result = RawResult(
                    title=result.get("title", "Unknown"),
                    url=result.get("url", ""),
                    source_type="web",
                    snippet=result.get("content", ""),
                    published_date=None,
                    pdf_url=None
                )
                results.append(raw_result)
            except Exception as e:
                logger.warning(f"Failed to parse Tavily result: {e}")
                continue
        
        # Cache results
        query_cache.set(cache_key, results)
        logger.debug(f"Retrieved {len(results)} results from Tavily (cached)")
        return results
    
    except Exception as e:
        logger.warning(f"Tavily search failed for query '{query}': {e}")
        return []


def run_search(state: PipelineState) -> PipelineState:
    """
    Search Agent: Execute searches for all queries in parallel.
    
    Input:
        state.queries: List[SearchQuery] from Planner Agent
    
    Output:
        state.raw_results: List[RawResult] merged from Tavily + ArXiv
        state.current_stage: Updated to "validator"
    
    Behavior:
        - For each query, runs Tavily and arxiv searches in parallel
        - Uses ThreadPoolExecutor for concurrent execution
        - Merges results and deduplicates by URL
        - Target: 15-25 raw results total before validation
        - Updates state.current_stage = "validator"
        - Logs all steps, adds errors to state if needed
    
    Returns:
        Updated PipelineState with raw_results populated
    """
    logger.info(f"[SEARCH] Starting search phase with {len(state.queries)} queries")
    state.current_stage = "search"
    
    try:
        # Dictionary to track URLs we've seen (for deduplication)
        seen_urls: Dict[str, RawResult] = {}
        all_results: List[RawResult] = []
        
        # Use ThreadPoolExecutor for parallel searches
        with ThreadPoolExecutor(max_workers=10) as executor:
            # Submit all search tasks
            future_to_query = {}
            
            for query in state.queries:
                # Submit Tavily search
                tavily_future = executor.submit(search_tavily, query.query_text)
                future_to_query[tavily_future] = f"tavily:{query.query_text}"
                
                # Submit ArXiv search
                arxiv_future = executor.submit(search_arxiv, query.query_text)
                future_to_query[arxiv_future] = f"arxiv:{query.query_text}"
            
            # Process results as they complete
            for future in as_completed(future_to_query):
                source_info = future_to_query[future]
                try:
                    results = future.result()
                    logger.debug(f"Got {len(results)} results from {source_info}")
                    
                    for result in results:
                        # Deduplicate by URL
                        if result.url not in seen_urls:
                            seen_urls[result.url] = result
                            all_results.append(result)
                        else:
                            logger.debug(f"Skipping duplicate URL: {result.url}")
                
                except Exception as e:
                    logger.error(f"Error processing results from {source_info}: {e}")
                    state.errors.append(f"Search error in {source_info}: {e}")
                    continue
        
        logger.info(f"[SEARCH] Completed. Retrieved {len(all_results)} unique results from all sources")
        
        # Update state
        state.raw_results = all_results
        state.current_stage = "validator"
        
        # Log summary
        if all_results:
            logger.debug(f"Result types: {set(r.source_type for r in all_results)}")
        
        return state
    
    except Exception as e:
        logger.error(f"[SEARCH] Failed: {e}")
        state.errors.append(f"Search agent failed: {e}")
        state.current_stage = "validator"  # Move to next stage even on error
        return state


if __name__ == "__main__":
    # Test the Search Agent with planner output
    print("=" * 70)
    print("Testing Search Agent")
    print("=" * 70)
    
    # Create test queries (same as planner would produce)
    test_queries = [
        SearchQuery(
            query_text="retrieval augmented generation architecture",
            angle="foundational_concepts",
            expected_source_type="arxiv"
        ),
        SearchQuery(
            query_text="RAG implementation methods retrieval",
            angle="methods",
            expected_source_type="arxiv"
        ),
        SearchQuery(
            query_text="RAG benchmark datasets evaluation metrics",
            angle="benchmarks",
            expected_source_type="arxiv"
        ),
        SearchQuery(
            query_text="retrieval augmented generation applications",
            angle="applications",
            expected_source_type="web"
        ),
        SearchQuery(
            query_text="RAG limitations challenges open problems",
            angle="open_problems",
            expected_source_type="arxiv"
        )
    ]
    
    # Create state with queries
    state = PipelineState(
        topic="Retrieval Augmented Generation",
        queries=test_queries,
        current_stage="search"
    )
    
    print(f"\nTopic: {state.topic}")
    print(f"Queries to search: {len(state.queries)}")
    print("\nRunning Search Agent (searching ArXiv, skipping Tavily if API key not set)...\n")
    
    # Run search
    result = run_search(state)
    
    if result.raw_results:
        print(f"[SUCCESS] Search Agent succeeded! Retrieved {len(result.raw_results)} unique results:\n")
        
        # Group by source type
        by_source = {}
        for res in result.raw_results:
            if res.source_type not in by_source:
                by_source[res.source_type] = []
            by_source[res.source_type].append(res)
        
        print(f"Results by source type:")
        for source_type, results in by_source.items():
            print(f"  {source_type}: {len(results)} results")
        
        print(f"\nFirst 3 results:")
        for i, item in enumerate(result.raw_results[:3], 1):
            print(f"\n[{i}] {item.title}")
            print(f"    URL: {item.url}")
            print(f"    Source: {item.source_type}")
            print(f"    Date: {item.published_date}")
    else:
        print(f"[SUCCESS] Search Agent completed but no results found")
        if result.errors:
            print(f"   Errors: {result.errors}")
    
    print(f"\n[SUCCESS] Search Agent pipeline state ready for Validator (stage: {result.current_stage})")
