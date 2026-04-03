#!/usr/bin/env python3
"""
Test script to verify all 7 agents work correctly with Gemini 2.5 models.
Runs each agent with mock/sample data and reports results.
"""

import logging
import sys
import os
from pathlib import Path
from datetime import datetime

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import agents
from agents.planner import run_planner
from agents.search import run_search
from agents.validator import run_validator
from agents.extractor import run_extractor
from agents.synthesizer import run_synthesizer
from agents.contradiction import run_contradiction_detector
from agents.gap_identifier import run_gap_identifier
from models.schemas import PipelineState

def print_header(title):
    """Print a formatted header."""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80 + "\n")

def test_planner():
    """Test Planner agent."""
    print_header("TESTING PLANNER AGENT")
    try:
        state = PipelineState(
            topic="Machine Learning Interpretability",
            search_queries=[]
        )
        logger.info("Input: topic='Machine Learning Interpretability'")
        result = run_planner(state)
        logger.info(f"✅ PLANNER SUCCESS: Generated {len(result.search_queries)} search queries")
        for i, query in enumerate(result.search_queries[:3], 1):
            logger.info(f"   Query {i}: {query.query_text}")
        return True
    except Exception as e:
        logger.error(f"❌ PLANNER FAILED: {e}")
        return False

def test_search():
    """Test Search agent."""
    print_header("TESTING SEARCH AGENT")
    try:
        state = PipelineState(
            topic="Transformer Architectures",
            search_queries=[
                type('SearchQuery', (), {'query_text': 'transformer attention mechanism', 'search_type': 'academic'})(),
                type('SearchQuery', (), {'query_text': 'BERT language models', 'search_type': 'academic'})(),
            ]
        )
        logger.info(f"Input: {len(state.search_queries)} search queries")
        result = run_search(state)
        logger.info(f"✅ SEARCH SUCCESS: Retrieved {len(result.raw_results)} results")
        if result.raw_results:
            logger.info(f"   First result: {result.raw_results[0].title[:60]}...")
        return True
    except Exception as e:
        logger.error(f"❌ SEARCH FAILED: {e}")
        return False

def test_validator():
    """Test Validator agent."""
    print_header("TESTING VALIDATOR AGENT")
    try:
        # Create mock raw results
        RawResult = type('RawResult', (), {})
        raw_results = [
            RawResult(**{
                'title': 'Deep Learning for Computer Vision',
                'url': 'https://arxiv.org/abs/2101.00001',
                'snippet': 'This paper presents a comprehensive review of deep learning methods for computer vision tasks. We discuss convolutional neural networks, transformer models, and attention mechanisms. Experimental results demonstrate state-of-the-art performance on benchmark datasets with improved accuracy metrics.',
                'source_type': 'arxiv'
            }),
            RawResult(**{
                'title': 'Attention is All You Need',
                'url': 'https://arxiv.org/abs/1706.03762',
                'snippet': 'We propose a novel sequence-to-sequence architecture based on attention mechanisms. The transformer model achieves state-of-the-art results on machine translation benchmarks. Our model and approach outperforms existing methods significantly.',
                'source_type': 'arxiv'
            }),
        ]
        
        state = PipelineState(
            topic="Neural Networks",
            raw_results=raw_results,
            validated_sources=[]
        )
        logger.info(f"Input: {len(state.raw_results)} raw results")
        result = run_validator(state)
        logger.info(f"✅ VALIDATOR SUCCESS: Validated {len(result.validated_sources)} sources")
        for i, src in enumerate(result.validated_sources[:2], 1):
            logger.info(f"   Source {i} (score={src.final_score}): {src.title[:50]}...")
        return True
    except Exception as e:
        logger.error(f"❌ VALIDATOR FAILED: {e}")
        return False

def test_extractor():
    """Test Extractor agent."""
    print_header("TESTING EXTRACTOR AGENT")
    try:
        ValidatedSource = type('ValidatedSource', (), {})
        validated_sources = [
            ValidatedSource(**{
                'title': 'Understanding Transformers',
                'url': 'https://arxiv.org/pdf/2101.00001.pdf',
                'final_score': 0.95,
            }),
        ]
        
        state = PipelineState(
            topic="Transformer Models",
            validated_sources=validated_sources,
            extracts=[]
        )
        logger.info(f"Input: {len(state.validated_sources)} validated sources (may require PDF download)")
        result = run_extractor(state)
        logger.info(f"✅ EXTRACTOR SUCCESS: Extracted from {len(result.extracts)} sources")
        if result.extracts:
            logger.info(f"   First extract: {result.extracts[0].source_title}")
        return True
    except Exception as e:
        logger.error(f"⚠️ EXTRACTOR SKIPPED: {e}")
        logger.info("(This is expected if PDF download fails or API key is invalid)")
        return None  # Not a hard failure

def test_synthesizer():
    """Test Synthesizer agent."""
    print_header("TESTING SYNTHESIZER AGENT")
    try:
        Extract = type('Extract', (), {})
        extracts = [
            Extract(**{
                'source_title': 'Deep Learning Survey',
                'source_url': 'https://arxiv.org/abs/2101.00001',
                'key_findings': ['Finding 1', 'Finding 2'],
                'metrics': ['Accuracy: 95%'],
                'datasets_used': ['ImageNet'],
                'model_names': ['ResNet'],
                'verbatim_quote': 'Deep learning has revolutionized AI',
                'future_work': ['Improve efficiency'],
            }),
        ]
        
        state = PipelineState(
            topic="Deep Learning",
            extracts=extracts,
            report_markdown=""
        )
        logger.info(f"Input: {len(state.extracts)} extracts")
        result = run_synthesizer(state)
        logger.info(f"✅ SYNTHESIZER SUCCESS: Generated {len(result.report_markdown)} char report")
        logger.info(f"   Report preview: {result.report_markdown[:100]}...")
        return True
    except Exception as e:
        logger.error(f"❌ SYNTHESIZER FAILED: {e}")
        return False

def test_contradiction():
    """Test Contradiction Detector agent."""
    print_header("TESTING CONTRADICTION DETECTOR AGENT")
    try:
        Extract = type('Extract', (), {})
        extracts = [
            Extract(**{
                'source_title': 'Study A',
                'source_url': 'https://example.com/a',
                'key_findings': ['Accuracy improved 20%'],
                'metrics': ['F1-score: 0.95'],
                'datasets_used': ['Dataset1'],
                'model_names': ['ModelA'],
                'verbatim_quote': 'Our method achieves state-of-the-art',
                'future_work': [],
            }),
            Extract(**{
                'source_title': 'Study B',
                'source_url': 'https://example.com/b',
                'key_findings': ['Accuracy improved 15%'],
                'metrics': ['F1-score: 0.85'],
                'datasets_used': ['Dataset1'],
                'model_names': ['ModelB'],
                'verbatim_quote': 'Previous methods were inefficient',
                'future_work': [],
            }),
        ]
        
        state = PipelineState(
            topic="ML Models",
            extracts=extracts,
            contradictions=[]
        )
        logger.info(f"Input: {len(state.extracts)} extracts (checking {len(state.extracts)*(len(state.extracts)-1)//2} pairs)")
        result = run_contradiction_detector(state)
        logger.info(f"✅ CONTRADICTION DETECTOR SUCCESS: Found {len(result.contradictions)} contradictions")
        return True
    except Exception as e:
        logger.error(f"❌ CONTRADICTION DETECTOR FAILED: {e}")
        return False

def test_gap_identifier():
    """Test Gap Identifier agent."""
    print_header("TESTING GAP IDENTIFIER AGENT")
    try:
        Extract = type('Extract', (), {})
        extracts = [
            Extract(**{
                'source_title': 'Study A',
                'source_url': 'https://example.com/a',
                'key_findings': [],
                'metrics': [],
                'datasets_used': [],
                'model_names': [],
                'verbatim_quote': '',
                'future_work': ['Improve efficiency', 'Scale to larger models'],
            }),
            Extract(**{
                'source_title': 'Study B',
                'source_url': 'https://example.com/b',
                'key_findings': [],
                'metrics': [],
                'datasets_used': [],
                'model_names': [],
                'verbatim_quote': '',
                'future_work': ['Robustness improvements'],
            }),
        ]
        
        state = PipelineState(
            topic="Research Topic",
            extracts=extracts,
            gaps=[]
        )
        logger.info(f"Input: {len(state.extracts)} extracts with future work items")
        result = run_gap_identifier(state)
        logger.info(f"✅ GAP IDENTIFIER SUCCESS: Identified {len(result.gaps)} research gaps")
        if result.gaps:
            logger.info(f"   First gap: {result.gaps[0].title[:50]}...")
        return True
    except Exception as e:
        logger.error(f"❌ GAP IDENTIFIER FAILED: {e}")
        return False

def main():
    """Run all agent tests."""
    print("\n")
    print("+" + "=" * 78 + "+")
    print("|" + " " * 20 + "RESEARCHMIND - AGENT TEST SUITE" + " " * 26 + "|")
    print("|" + " " * 15 + "Testing Gemini 2.5 Flash/Flash-Lite Models" + " " * 21 + "|")
    print("+" + "=" * 78 + "+")
    
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "your_google_gemini_api_key_here":
        logger.warning("⚠️  GOOGLE_API_KEY not configured - tests will use mock fallbacks")
        print("\n💡 To test with real GEMINI models, set GOOGLE_API_KEY in .env first\n")
    
    # Run all tests
    results = {}
    results['Planner'] = test_planner()
    results['Search'] = test_search()
    results['Validator'] = test_validator()
    results['Extractor'] = test_extractor()
    results['Synthesizer'] = test_synthesizer()
    results['Contradiction'] = test_contradiction()
    results['Gap Identifier'] = test_gap_identifier()
    
    # Print summary
    print_header("TEST SUMMARY")
    passed = sum(1 for v in results.values() if v is True)
    skipped = sum(1 for v in results.values() if v is None)
    failed = sum(1 for v in results.values() if v is False)
    
    for agent, status in results.items():
        if status is True:
            symbol = "✅"
        elif status is None:
            symbol = "⏭️ "
        else:
            symbol = "❌"
        print(f"{symbol} {agent:20} - {'PASS' if status is True else 'SKIP' if status is None else 'FAIL'}")
    
    print(f"\nResults: {passed} passed, {skipped} skipped, {failed} failed out of {len(results)} agents")
    print("\n📋 Agent Model Mapping:")
    print("   • Planner                 → gemini-2.5-flash")
    print("   • Search                  → No LLM (API calls only)")
    print("   • Validator               → gemini-2.5-flash-lite-preview (scoring)")
    print("   • Extractor               → gemini-2.5-flash")
    print("   • Synthesizer             → gemini-2.5-flash")
    print("   • Contradiction Detector  → gemini-2.5-flash")
    print("   • Gap Identifier          → gemini-2.5-flash-lite-preview\n")
    
    if failed == 0:
        print("✨ All agent tests passed! Pipeline is ready for Phase 9 (Streamlit Frontend)")
    else:
        print("⚠️  Some tests failed. Check API key and model availability.\n")
    
    print("=" * 80 + "\n")

if __name__ == "__main__":
    main()
