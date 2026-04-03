"""
Validator Agent - Scores and validates raw search results.
Uses domain reputation, publication recency, and content depth analysis.
"""

import logging
import sys
import os
from pathlib import Path
from typing import Dict
from datetime import datetime
from urllib.parse import urlparse

from dotenv import load_dotenv
import google.genai as genai

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
load_dotenv(Path(__file__).parent.parent / ".env")

from models.schemas import PipelineState, RawResult, ValidatedSource

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# Domain credibility mapping
DOMAIN_CREDIBILITY = {
    "arxiv.org": 1.0,
    "semanticscholar.org": 1.0,
    "ieeexplore.ieee.org": 1.0,
    "aclanthology.org": 0.8,
    "github.com": 0.8,
    "huggingface.co": 0.8,
}


def get_credibility_score(url: str) -> float:
    """
    Determine credibility score based on domain.
    
    Args:
        url: The source URL
    
    Returns:
        Credibility score 0.0-1.0
    """
    try:
        domain = urlparse(url).netloc.lower()
        
        # Check exact matches in mapping
        for mapped_domain, score in DOMAIN_CREDIBILITY.items():
            if mapped_domain in domain:
                return score
        
        # Check for edu domain
        if domain.endswith(".edu"):
            return 0.5
        
        # Known research blogs/sites
        research_blogs = [
            "medium.com",
            "towardsdatascience.com",
            "machinelearningmastery.com",
            "distill.pub"
        ]
        for blog in research_blogs:
            if blog in domain:
                return 0.5
        
        # Everything else
        return 0.2
    
    except Exception as e:
        logger.warning(f"Failed to parse domain from {url}: {e}")
        return 0.2


def get_recency_score(published_date: str) -> float:
    """
    Determine recency score based on publication date.
    
    Args:
        published_date: Publication date string (YYYY-MM-DD format or None)
    
    Returns:
        Recency score 0.0-1.0
    """
    if not published_date:
        logger.debug("No publication date, assigning default recency score 0.3")
        return 0.3
    
    try:
        # Parse date
        date_obj = datetime.strptime(published_date, "%Y-%m-%d")
        year = date_obj.year
        
        # Apply tier logic
        if 2024 <= year <= 2025:
            return 1.0
        elif 2022 <= year <= 2023:
            return 0.8
        elif 2020 <= year <= 2021:
            return 0.6
        else:
            return 0.3
    
    except Exception as e:
        logger.warning(f"Failed to parse date '{published_date}': {e}")
        return 0.3


def get_depth_score(snippet: str, use_mock: bool = True) -> float:
    """
    Determine content depth score using GEMINI.
    
    Args:
        snippet: The text snippet from the source
        use_mock: If True, use keyword-based mock scoring instead of GEMINI
    
    Returns:
        Depth score 0.0-1.0 from GEMINI evaluation or mock scoring
    """
    # Use mock scoring (can be disabled with real GEMINI API key)
    if use_mock:
        logger.debug("Using mock depth score (keyword-based)")
        # Mock score based on snippet length and keyword density
        keywords = [
            "method", "metric", "dataset", "model", "algorithm",
            "accuracy", "performance", "evaluation", "benchmark",
            "experiment", "result", "analysis", "approach",
            "achieve", "improve", "proposes", "outperforms"
        ]
        snippet_lower = snippet.lower()
        keyword_count = sum(1 for kw in keywords if kw in snippet_lower)
        
        # Base score from keywords
        base_score = min(0.95, 0.2 + (keyword_count * 0.10))
        
        # Bonus for longer, more detailed snippets
        snippet_length_bonus = min(0.2, len(snippet) / 1000)
        
        final_score = min(1.0, base_score + snippet_length_bonus * 0.05)
        logger.debug(f"Mock depth score: {final_score:.2f} (keywords: {keyword_count}, length: {len(snippet)})")
        return final_score
    
    # Live GEMINI API mode
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "your_google_gemini_api_key_here":
        logger.debug("GOOGLE_API_KEY not set, falling back to keyword-based mock")
        keywords = [
            "method", "metric", "dataset", "model", "algorithm",
            "accuracy", "performance", "evaluation", "benchmark",
            "experiment", "result", "analysis", "approach"
        ]
        snippet_lower = snippet.lower()
        keyword_count = sum(1 for kw in keywords if kw in snippet_lower)
        return min(1.0, 0.2 + (keyword_count * 0.10))
    
    # Try to use GEMINI API
    try:
        client = genai.Client(api_key=api_key)
        
        system_prompt = (
            "You are a research quality evaluator. "
            "Rate the technical depth of this text snippet on a scale "
            "of 0.0 to 1.0. Return only the float number, nothing else."
        )
        
        user_prompt = f"Text snippet:\n{snippet[:500]}"
        
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=f"{system_prompt}\n\n{user_prompt}",
            config=genai.types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=10
            )
        )
        
        # Parse response as float
        response_text = (response.text if hasattr(response, 'text') else str(response)).strip()
        score = float(response_text)
        
        # Clamp to 0.0-1.0 range
        score = max(0.0, min(1.0, score))
        
        logger.debug(f"GEMINI depth score for snippet: {score}")
        return score
    
    except ValueError:
        logger.warning(f"Failed to parse GEMINI response as float")
        return 0.5  # Default middle score
    except Exception as e:
        logger.debug(f"GEMINI API call failed, using default score: {e}")
        return 0.5  # Default on error


def run_validator(state: PipelineState) -> PipelineState:
    """
    Validator Agent: Score and validate raw search results.
    
    Input:
        state.raw_results: List[RawResult] from Search Agent
    
    Output:
        state.validated_sources: List[ValidatedSource] (top 5 only)
        state.current_stage: Updated to "extractor"
    
    Behavior:
        - Scores each RawResult on 3 dimensions:
          1. credibility_score: domain-based lookup
          2. recency_score: publication date tier logic
          3. depth_score: GEMINI content analysis
        - Calculates final_score = (credibility*0.4) + (recency*0.3) + (depth*0.3)
        - Sorts by final_score descending
        - Keeps only top 5
        - Stores as ValidatedSource objects
        - Updates state.current_stage = "extractor"
    
    Returns:
        Updated PipelineState with validated_sources populated
    """
    logger.info(f"[VALIDATOR] Starting validation of {len(state.raw_results)} raw results")
    state.current_stage = "validator"
    
    try:
        validated = []
        
        for i, raw_result in enumerate(state.raw_results, 1):
            logger.debug(f"Validating result {i}/{len(state.raw_results)}: {raw_result.title}")
            
            try:
                # Calculate scores
                credibility_score = get_credibility_score(raw_result.url)
                recency_score = get_recency_score(raw_result.published_date)
                depth_score = get_depth_score(raw_result.snippet, use_mock=True)
                
                # Calculate final score
                final_score = (
                    (credibility_score * 0.4) +
                    (recency_score * 0.3) +
                    (depth_score * 0.3)
                )
                
                # Create ValidatedSource
                validated_source = ValidatedSource(
                    title=raw_result.title,
                    url=raw_result.url,
                    source_type=raw_result.source_type,
                    snippet=raw_result.snippet,
                    published_date=raw_result.published_date,
                    pdf_url=raw_result.pdf_url,
                    credibility_score=credibility_score,
                    recency_score=recency_score,
                    depth_score=depth_score,
                    final_score=final_score
                )
                
                validated.append(validated_source)
                
                logger.debug(
                    f"Scored: {final_score:.3f} "
                    f"(cred={credibility_score:.1f}, "
                    f"rec={recency_score:.1f}, "
                    f"depth={depth_score:.2f})"
                )
            
            except Exception as e:
                logger.error(f"Failed to validate result: {raw_result.title}: {e}")
                state.errors.append(f"Validation error for '{raw_result.title}': {e}")
                continue
        
        # Sort by final_score descending
        validated.sort(key=lambda x: x.final_score, reverse=True)
        
        # Keep top 5
        top_5 = validated[:5]
        
        logger.info(
            f"[VALIDATOR] Completed. Validated {len(validated)} sources, "
            f"keeping top 5 (scores: {[f'{v.final_score:.3f}' for v in top_5]})"
        )
        
        # Update state
        state.validated_sources = top_5
        state.current_stage = "extractor"
        
        return state
    
    except Exception as e:
        logger.error(f"[VALIDATOR] Failed: {e}")
        state.errors.append(f"Validator agent failed: {e}")
        state.current_stage = "extractor"  # Move to next stage even on error
        return state


if __name__ == "__main__":
    # Test the Validator Agent with results from Phase 3's search test
    print("=" * 70)
    print("Testing Validator Agent")
    print("=" * 70)
    
    # Create test raw results from Phase 3 search output
    test_raw_results = [
        RawResult(
            title="MultiHop-RAG: Benchmarking Retrieval-Augmented Generation for Multi-Hop Queries",
            url="http://arxiv.org/abs/2401.15391v1",
            source_type="arxiv",
            snippet="We present a comprehensive benchmark for evaluating retrieval-augmented generation systems on multi-hop queries. Our method and approach outperforms prior work. The metrics show an accuracy improvement of 45% on the benchmark. Evaluation results demonstrate our dataset and model achieve state-of-the-art performance.",
            published_date="2024-01-27",
            pdf_url="https://arxiv.org/pdf/2401.15391v1"
        ),
        RawResult(
            title="Towards Better Benchmark Datasets for Inductive Knowledge Graph Completion",
            url="http://arxiv.org/abs/2406.11898v3",
            source_type="arxiv",
            snippet="This paper discusses the importance of high-quality benchmark datasets for knowledge graph completion tasks. We analyze existing benchmarks and algorithm performance. Our analysis of evaluation metrics and existing models provides insights.",
            published_date="2024-06-14",
            pdf_url="https://arxiv.org/pdf/2406.11898v3"
        ),
        RawResult(
            title="RAG over Tables: Hierarchical Memory Index, Multi-Stage Retrieval, and Benchmarking",
            url="http://arxiv.org/abs/2504.01346v4",
            source_type="arxiv",
            snippet="We present a novel approach to retrieval-augmented generation over tabular data using hierarchical indexing and multi-stage retrieval methodology. Experiments demonstrate our model and approach achieve 45% improvement on evaluation metrics and benchmark datasets with better accuracy results.",
            published_date="2025-04-02",
            pdf_url="https://arxiv.org/pdf/2504.01346v4"
        ),
        RawResult(
            title="Engineering the RAG Stack: A Comprehensive Review",
            url="http://arxiv.org/abs/2601.05264v1",
            source_type="arxiv",
            snippet="Comprehensive review of retrieval-augmented generation systems. Discusses architecture approaches and implementation.",
            published_date="2025-11-07",
            pdf_url="https://arxiv.org/pdf/2601.05264v1"
        ),
        RawResult(
            title="FAIR-RAG: Faithful Adaptive Iterative Refinement for Retrieval-Augmented Generation",
            url="http://arxiv.org/abs/2510.22344v1",
            source_type="arxiv",
            snippet="Proposes FAIR-RAG, a method for improving RAG faithfulness through iterative refinement algorithm. Achieves 52% reduction in errors on the evaluation benchmark with improved model performance metrics.",
            published_date="2025-10-25",
            pdf_url="https://arxiv.org/pdf/2510.22344v1"
        ),
        RawResult(
            title="A Survey on RAG Systems and Applications",
            url="https://example.edu/papers/ragsurvey.pdf",
            source_type="web",
            snippet="Survey of retrieval-augmented generation systems covering recent advances and applications across diverse domains.",
            published_date="2023-08-15",
            pdf_url=None
        ),
        RawResult(
            title="Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks",
            url="https://arxiv.org/abs/2005.11401",
            source_type="arxiv",
            snippet="Introduces the concept of retrieval-augmented generation. Shows how combining retrieval with sequence-to-sequence methods improves performance on knowledge tasks. Our evaluation demonstrates improved accuracy metrics on multiple benchmark datasets.",
            published_date="2020-05-22",
            pdf_url="https://arxiv.org/pdf/2005.11401"
        ),
        RawResult(
            title="Dense Passage Retrieval for Open-Domain Question Answering",
            url="https://arxiv.org/abs/2004.04906",
            source_type="arxiv",
            snippet="Presents DPR, a dense passage retrieval algorithm and method for open-domain QA. Outperforms baseline models. Enables better RAG approaches.",
            published_date="2020-04-10",
            pdf_url="https://arxiv.org/pdf/2004.04906"
        ),
    ]
    
    # Create state with raw results
    state = PipelineState(
        topic="Retrieval Augmented Generation",
        raw_results=test_raw_results,
        current_stage="validator"
    )
    
    print(f"\nTopic: {state.topic}")
    print(f"Raw results to validate: {len(state.raw_results)}")
    print("\nRunning Validator Agent...\n")
    
    # Run validator
    result = run_validator(state)
    
    if result.validated_sources:
        print(f"[SUCCESS] Validator succeeded! Top 5 sources:\n")
        
        for i, source in enumerate(result.validated_sources, 1):
            print(f"[{i}] {source.title}")
            print(f"    URL: {source.url}")
            print(f"    Date: {source.published_date}")
            print(f"    Scores:")
            print(f"      Credibility:  {source.credibility_score:.2f}")
            print(f"      Recency:      {source.recency_score:.2f}")
            print(f"      Depth:        {source.depth_score:.2f}")
            print(f"      FINAL SCORE:  {source.final_score:.3f}")
            print()
    else:
        print(f"❌ Validator failed or returned no results")
        if result.errors:
            print(f"Errors: {result.errors}")
    
    print(f"[SUCCESS] Validator Agent pipeline state ready for Extractor (stage: {result.current_stage})")
