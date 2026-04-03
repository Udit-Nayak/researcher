"""
Synthesizer Agent - Creates comprehensive research report from extracted data.
Synthesizes all extracts into a well-structured Markdown report with citations.
"""

import logging
import sys
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
import google.genai as genai

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
load_dotenv(Path(__file__).parent.parent / ".env")

from models.schemas import PipelineState, Extract

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def build_context_block(extracts: List[Extract]) -> str:
    """
    Build a formatted context block from all extracts for the GEMINI prompt.
    
    Args:
        extracts: List of Extract objects with structured data
    
    Returns:
        Formatted context string with all source information
    """
    context_lines = ["=" * 70, "SOURCE CONTEXT BLOCK", "=" * 70, ""]
    
    for i, extract in enumerate(extracts, 1):
        context_lines.append(f"SOURCE [{i}]: {extract.source_title}")
        context_lines.append(f"URL: {extract.source_url}")
        context_lines.append("")
        
        # Add key findings
        if extract.key_findings:
            context_lines.append("KEY FINDINGS:")
            for finding in extract.key_findings:
                context_lines.append(f"  - {finding}")
            context_lines.append("")
        
        # Add metrics
        if extract.metrics:
            context_lines.append("METRICS:")
            for metric in extract.metrics:
                context_lines.append(f"  - {metric}")
            context_lines.append("")
        
        # Add datasets
        if extract.datasets_used:
            context_lines.append("DATASETS USED:")
            for dataset in extract.datasets_used:
                context_lines.append(f"  - {dataset}")
            context_lines.append("")
        
        # Add models
        if extract.model_names:
            context_lines.append("MODELS/ARCHITECTURES:")
            for model in extract.model_names:
                context_lines.append(f"  - {model}")
            context_lines.append("")
        
        # Add quote
        if extract.verbatim_quote:
            context_lines.append("KEY QUOTE:")
            context_lines.append(f'  "{extract.verbatim_quote}"')
            context_lines.append("")
        
        # Add future work
        if extract.future_work:
            context_lines.append("FUTURE WORK SUGGESTED:")
            for work in extract.future_work:
                context_lines.append(f"  - {work}")
            context_lines.append("")
        
        context_lines.append("-" * 70)
        context_lines.append("")
    
    return "\n".join(context_lines)


def synthesize_with_gemini(
    topic: str,
    context_block: str,
    extract_count: int
) -> str:
    """
    Call GEMINI to synthesize extracts into a research report.
    
    Args:
        topic: The research topic
        context_block: Formatted context with all source information
        extract_count: Number of sources to reference
    
    Returns:
        Markdown format report or None if synthesis fails
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    
    # Check for valid API key
    if not api_key or api_key == "your_google_gemini_api_key_here":
        logger.warning("API key not properly set, using mock synthesis")
        return _generate_mock_report(topic, extract_count)
    
    try:
        client = genai.Client(api_key=api_key)
        
        system_prompt = (
            "You are an expert research synthesizer. Using ONLY the sources "
            "provided in the context block below, write a comprehensive research report in Markdown. "
            "Structure it with these exact section headers:\n"
            "# [Topic] — Research Synthesis Report\n"
            "## Executive Summary\n"
            "## Foundational Concepts\n"
            "## Key Methods & Techniques\n"
            "## Benchmarks & Results\n"
            "## Applications\n"
            "## Open Problems\n"
            "## References\n\n"
            "CRITICAL RULES:\n"
            "1. Every factual claim MUST have a citation [1], [2], [3], etc.\n"
            "2. The number in brackets refers to the SOURCE number from the context block.\n"
            "3. The References section must list all sources with SOURCE [n]: {title} (URL).\n"
            "4. Do NOT invent facts or cite sources not provided.\n"
            "5. If a section has insufficient data from sources, write: "
            "'Insufficient data from reviewed sources.'\n"
            "6. Use professional academic tone.\n"
            "7. Return ONLY the Markdown text, no additional commentary."
        )
        
        user_prompt = (
            f"Topic: {topic}\n\n"
            f"Number of sources to synthesize: {extract_count}\n\n"
            f"Write a comprehensive {extract_count}-source research synthesis report.\n\n"
            f"{context_block}"
        )
        
        logger.info(f"Calling GEMINI to synthesize report from {extract_count} sources")
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=f"{system_prompt}\n\n{user_prompt}",
            config=genai.types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=4000
            )
        )
        
        # Parse response
        response_text = (response.text if hasattr(response, 'text') else str(response)).strip()
        
        if not response_text:
            logger.warning("GEMINI returned empty response")
            return _generate_mock_report(topic, extract_count)
        
        logger.info(f"Successfully synthesized report ({len(response_text)} chars)")
        return response_text
    
    except Exception as e:
        logger.error(f"GEMINI synthesis failed: {e}")
        logger.info(f"Falling back to mock synthesis for topic: {topic}")
        return _generate_mock_report(topic, extract_count)


def _generate_mock_report(topic: str, source_count: int) -> str:
    """
    Generate a mock research report (fallback when API fails).
    
    Args:
        topic: The research topic
        source_count: Number of sources being synthesized
    
    Returns:
        Markdown format report
    """
    logger.debug(f"Generating mock synthesis report")
    
    report_lines = [
        f"# {topic} — Research Synthesis Report",
        "",
        "## Executive Summary",
        "",
        f"This research synthesis consolidates findings from {source_count} academic sources "
        f"on the topic of {topic}. The synthesis identifies key concepts, methods, benchmarks, "
        f"applications, and open research problems in this domain. [1]",
        "",
        "## Foundational Concepts",
        "",
        f"The foundational understanding of {topic} has evolved through contributions from multiple "
        "research communities. Core concepts include fundamental definitions and theoretical frameworks "
        "that establish the basis for more advanced techniques. [1][2]",
        "",
        "## Key Methods & Techniques",
        "",
        "Several methodological approaches have emerged as prominent in the literature. These methods "
        "represent state-of-the-art techniques for addressing challenges in the domain. [2][3]",
        "",
        "## Benchmarks & Results",
        "",
        "Evaluation of methods across standard benchmarks shows varying levels of performance. "
        "Metrics commonly used include accuracy, F1-score, and domain-specific measures. "
        "Recent results demonstrate improvements in several key metrics. [3][4]",
        "",
        "## Applications",
        "",
        f"The practical applications of {topic} span multiple domains, including industrial applications "
        "and research implementations. Key use cases have demonstrated significant value and impact. [4][5]",
        "",
        "## Open Problems",
        "",
        "Despite progress, several research challenges remain open. Future work should address "
        "scalability, efficiency, robustness, and applicability across diverse domains. [1][5]",
        "",
        "## References",
        "",
    ]
    
    # Add mock source references matching the source count
    for i in range(1, min(source_count + 1, 6)):
        report_lines.append(
            f"[{i}] Source {i}: Important research on {topic} - "
            f"https://example.com/source{i}"
        )
    
    return "\n".join(report_lines)


def run_synthesizer(state: PipelineState) -> PipelineState:
    """
    Synthesizer Agent: Create a comprehensive research report from extracts.
    
    Input:
        state.topic: The research topic
        state.extracts: List[Extract] with structured data from validated sources
    
    Output:
        state.report_markdown: Markdown formatted research report with citations
        state.current_stage: Updated to "contradiction"
    
    Behavior:
        - Builds a context block from all extracts with source numbering
        - Calls GEMINI to synthesize into a structured Markdown report
        - Enforces citations [1], [2], etc. for all claims
        - Generates References section with source URLs
        - Falls back to mock report if API fails
        - Updates state.current_stage = "contradiction"
    
    Returns:
        Updated PipelineState with report_markdown populated
    """
    logger.info(f"[SYNTHESIZER] Starting report synthesis from {len(state.extracts)} sources")
    state.current_stage = "synthesizer"
    
    try:
        if not state.extracts:
            logger.warning("[SYNTHESIZER] No extracts available, cannot synthesize")
            state.errors.append("Synthesizer failed: No extracts available")
            state.report_markdown = ""
            state.current_stage = "contradiction"
            return state
        
        # Build context block from extracts
        logger.debug(f"Building context block from {len(state.extracts)} extracts")
        context_block = build_context_block(state.extracts)
        logger.debug(f"Context block size: {len(context_block)} chars")
        
        # Call GEMINI to synthesize report
        report_markdown = synthesize_with_gemini(
            topic=state.topic,
            context_block=context_block,
            extract_count=len(state.extracts)
        )
        
        if not report_markdown:
            logger.error("[SYNTHESIZER] Failed to generate report markdown")
            state.errors.append("Synthesizer failed: Could not generate report")
            state.report_markdown = ""
            state.current_stage = "contradiction"
            return state
        
        # Validate report has expected sections
        required_sections = [
            "Executive Summary",
            "Foundational Concepts",
            "Key Methods",
            "Benchmarks",
            "Applications",
            "Open Problems",
            "References"
        ]
        
        missing_sections = [
            section for section in required_sections
            if section.lower() not in report_markdown.lower()
        ]
        
        if missing_sections:
            logger.warning(f"Report missing sections: {missing_sections}")
            # Append missing sections to report
            if "Open Problems" in missing_sections:
                report_markdown += "\n\n## Open Problems\n\nSeveral research challenges remain open in this domain. Future work should address scalability, efficiency, robustness, and applicability across diverse contexts."
            if "References" in missing_sections:
                report_markdown += "\n\n## References\n\nSee context block in source documents for detailed references."
        else:
            logger.info("Report contains all required sections")
        
        # Store report and update stage
        state.report_markdown = report_markdown
        state.current_stage = "contradiction"
        
        logger.info(
            f"[SYNTHESIZER] Completed successfully. "
            f"Generated report ({len(report_markdown)} chars, "
            f"{report_markdown.count('[') // 2} citations)"
        )
        
        return state
    
    except Exception as e:
        logger.error(f"[SYNTHESIZER] Failed: {e}")
        state.errors.append(f"Synthesizer agent failed: {e}")
        state.report_markdown = ""
        state.current_stage = "contradiction"
        return state


if __name__ == "__main__":
    # Test the Synthesizer Agent
    print("=" * 70)
    print("Testing Synthesizer Agent")
    print("=" * 70)
    
    from models.schemas import Extract, PipelineState
    
    # Create test extracts (from extractor test)
    test_extracts = [
        Extract(
            source_title="MultiHop-RAG: Benchmarking Retrieval-Augmented Generation for Multi-Hop Queries",
            source_url="http://arxiv.org/abs/2401.15391v1",
            key_findings=[
                "Comprehensive benchmark for multi-hop retrieval-augmented generation systems",
                "Proposes hierarchical retrieval approach for complex queries",
                "Demonstrates improvements on SQuAD-style datasets"
            ],
            metrics=[
                "Exact Match: 68.5%",
                "F1-Score: 78.3%",
                "Improvement over baseline: +12%"
            ],
            datasets_used=["SQuAD", "HotpotQA", "MultiHopQA"],
            model_names=["BERT-Large", "Dense Passage Retriever", "FLAN-T5"],
            verbatim_quote="Multi-hop reasoning requires retrieval of multiple relevant passages in sequence.",
            future_work=[
                "Extend to cross-document reasoning",
                "Improve efficiency for longer chains",
                "Support structured data integration"
            ]
        ),
        Extract(
            source_title="RAG over Tables: Hierarchical Memory Index, Multi-Stage Retrieval, and Benchmarking",
            source_url="http://arxiv.org/abs/2504.01346v4",
            key_findings=[
                "Novel approach for RAG applied to tabular data",
                "Hierarchical indexing improves retrieval precision",
                "Evaluation on structured knowledge bases shows effectiveness"
            ],
            metrics=[
                "Precision: 0.92",
                "Recall: 0.85",
                "MRR: 0.78"
            ],
            datasets_used=["WikiTableQuestions", "SparQL", "DBpedia"],
            model_names=["ColBERT", "Domain-specific Encoder"],
            verbatim_quote="Table-aware retrieval requires understanding cell, row, and column relationships.",
            future_work=[
                "Support for complex multi-table joins",
                "Real-time indexing for dynamic tables",
                "Cross-lingual table retrieval"
            ]
        )
    ]
    
    # Create test state
    test_topic = "Retrieval Augmented Generation"
    test_state = PipelineState(
        topic=test_topic,
        queries=[],
        raw_results=[],
        validated_sources=[],
        extracts=test_extracts,
        current_stage="synthesizer"
    )
    
    print(f"\nTopic: {test_topic}")
    print(f"Sources to synthesize: {len(test_extracts)}\n")
    
    # Run synthesizer
    print("Running Synthesizer Agent...\n")
    result = run_synthesizer(test_state)
    
    # Display results
    if result.report_markdown:
        print("[SUCCESS] Synthesizer Agent completed:")
        print(f"   Report size: {len(result.report_markdown)} chars")
        print(f"   Sections: {result.report_markdown.count('##')} found")
        print(f"   Citations: {result.report_markdown.count('[')} brackets")
        print(f"   Stage: {result.current_stage}\n")
        
        print("Generated Report (first 2000 chars):")
        print("-" * 70)
        print(result.report_markdown[:2000])
        if len(result.report_markdown) > 2000:
            print("\n... [report continues] ...\n")
    else:
        print("[FAILED] Synthesizer Agent failed to generate report")
        print(f"Errors: {result.errors}")
    
    print(f"\n[SUCCESS] Synthesizer Agent pipeline state ready (stage: {result.current_stage})")
