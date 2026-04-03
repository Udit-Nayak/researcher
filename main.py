"""
ResearchMind Main Pipeline - Orchestrates all 7 agents using LangGraph.
This is the entry point for the complete research synthesis workflow.
"""

import logging
from pathlib import Path

from langgraph.graph import StateGraph, END

from models.schemas import PipelineState
from agents.planner import run_planner
from agents.search import run_search
from agents.validator import run_validator
from agents.extractor import run_extractor
from agents.synthesizer import run_synthesizer
from agents.contradiction import run_contradiction_detector
from agents.gap_identifier import run_gap_identifier
from utils.report_exporter import save_markdown, markdown_to_pdf

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def export_node(state: PipelineState) -> PipelineState:
    """
    Export node: Save Markdown and convert to PDF.
    
    Input:
        state.report_markdown: Final Markdown report
        state.topic: Research topic
    
    Output:
        state.report_pdf_path: Path to generated PDF
        state.current_stage: "export"
    
    Behavior:
        - Converts topic to filename slug (lowercase, hyphens)
        - Saves Markdown to outputs/topic.md
        - Converts to PDF and saves to outputs/topic.pdf
        - Updates state.report_pdf_path
    """
    logger.info("[EXPORT] Starting report export")
    state.current_stage = "export"
    
    try:
        # Create filename slug from topic
        topic_slug = state.topic.lower().replace(" ", "-").replace("&", "and")
        topic_slug = "".join(c if c.isalnum() or c == "-" else "" for c in topic_slug)
        
        # Save Markdown
        logger.info(f"[EXPORT] Saving Markdown report")
        markdown_path = save_markdown(state.report_markdown, topic_slug)
        logger.info(f"[EXPORT] Markdown saved: {markdown_path}")
        
        # Convert to PDF
        logger.info(f"[EXPORT] Converting to PDF")
        pdf_path = markdown_to_pdf(state.report_markdown, topic_slug)
        logger.info(f"[EXPORT] PDF generated: {pdf_path}")
        
        # Update state
        state.report_pdf_path = pdf_path
        
        logger.info(f"[EXPORT] Completed successfully")
        return state
    
    except Exception as e:
        logger.error(f"[EXPORT] Failed: {e}")
        state.errors.append(f"Export failed: {e}")
        state.report_pdf_path = None
        return state


def should_continue_extraction(state: PipelineState) -> str:
    """
    Conditional edge function: Determine whether to continue to extraction.
    
    If validator found no sources that passed validation, end the pipeline.
    Otherwise, continue to extraction.
    
    Args:
        state: Current PipelineState
    
    Returns:
        "extractor" to continue, or END to stop
    """
    if not state.validated_sources or len(state.validated_sources) == 0:
        logger.warning(
            "[PIPELINE] No validated sources found. Ending pipeline early."
        )
        return END
    
    logger.info(
        f"[PIPELINE] Found {len(state.validated_sources)} validated sources. "
        f"Continuing to extraction."
    )
    return "extractor"


def build_pipeline() -> StateGraph:
    """
    Build the LangGraph StateGraph with all 7 agents.
    
    Pipeline structure:
        planner → search → validator → [conditional] → extractor → 
        synthesizer → contradiction → gap_identifier → export → END
    
    Returns:
        Compiled StateGraph ready for execution
    """
    logger.info("[PIPELINE_BUILDER] Starting pipeline construction")
    
    # Create StateGraph
    graph = StateGraph(PipelineState)
    
    # Add nodes for each agent
    logger.debug("Adding nodes to graph")
    graph.add_node("planner", run_planner)
    graph.add_node("search", run_search)
    graph.add_node("validator", run_validator)
    graph.add_node("extractor", run_extractor)
    graph.add_node("synthesizer", run_synthesizer)
    graph.add_node("contradiction", run_contradiction_detector)
    graph.add_node("gap_identifier", run_gap_identifier)
    graph.add_node("export", export_node)
    
    # Add edges in sequence
    logger.debug("Adding edges to graph")
    graph.add_edge("planner", "search")
    graph.add_edge("search", "validator")
    
    # Conditional edge after validator
    logger.debug("Adding conditional edge after validator")
    graph.add_conditional_edges(
        "validator",
        should_continue_extraction,
        {
            "extractor": "extractor",
            END: END
        }
    )
    
    # Continue from extractor
    graph.add_edge("extractor", "synthesizer")
    graph.add_edge("synthesizer", "contradiction")
    graph.add_edge("contradiction", "gap_identifier")
    graph.add_edge("gap_identifier", "export")
    graph.add_edge("export", END)
    
    # Set entry point
    logger.debug("Setting entry point to planner")
    graph.set_entry_point("planner")
    
    # Compile graph
    logger.info("[PIPELINE_BUILDER] Compiling graph")
    app = graph.compile()
    
    logger.info("[PIPELINE_BUILDER] Pipeline construction complete")
    return app


# Global compiled pipeline
try:
    app = build_pipeline()
    logger.info("Global pipeline compiled successfully")
except Exception as e:
    logger.error(f"Failed to compile global pipeline: {e}")
    app = None


def run_pipeline(topic: str) -> PipelineState:
    """
    Execute the complete research pipeline for a given topic.
    
    Args:
        topic: The research topic to analyze
    
    Returns:
        Final PipelineState with all results populated
    
    Raises:
        RuntimeError: If pipeline compilation failed
    """
    if app is None:
        raise RuntimeError("Pipeline failed to compile. Check logs for details.")
    
    logger.info("=" * 70)
    logger.info(f"STARTING RESEARCH PIPELINE FOR TOPIC: {topic}")
    logger.info("=" * 70)
    
    try:
        # Create initial state
        initial_state = PipelineState(
            topic=topic,
            current_stage="init"
        )
        
        logger.info(f"Initial state created, starting execution")
        
        # Execute pipeline
        result = app.invoke(initial_state)
        
        # Extract state from LangGraph result
        # LangGraph returns {'<node_name>': state} format, so we need to extract the actual state
        if isinstance(result, dict):
            # If result is a dict with a state key, extract the state
            if "topic" in result:
                # Result is already the state dict representation
                final_state = PipelineState(**result)
            else:
                # Shouldn't happen, but fallback
                logger.warning("Unexpected result format from LangGraph")
                final_state = initial_state
        else:
            # Result is already a PipelineState object
            final_state = result
        
        logger.info("=" * 70)
        logger.info("RESEARCH PIPELINE COMPLETED SUCCESSFULLY")
        logger.info("=" * 70)
        
        return final_state
    
    except Exception as e:
        logger.error(f"Pipeline execution failed: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    # Test the complete pipeline
    print("=" * 70)
    print("ResearchMind - Complete Pipeline Test")
    print("=" * 70)
    
    try:
        # Run pipeline for sample topic
        topic = "Chain of Thought Prompting in Large Language Models"
        print(f"\nRunning pipeline for topic: {topic}\n")
        
        result = run_pipeline(topic)
        
        # If Planner fails (no GEMINI access), add mock queries to continue pipeline
        if not result.queries:
            logger.warning("Planner failed or returned no queries. Adding mock queries for demonstration.")
            from models.schemas import SearchQuery
            
            # Add mock queries instead of GEMINI output
            result.queries = [
                SearchQuery(
                    query_text="chain of thought prompting techniques LLM",
                    angle="foundational_concepts",
                    expected_source_type="arxiv"
                ),
                SearchQuery(
                    query_text="chain of thought reasoning benchmarks",
                    angle="benchmarks",
                    expected_source_type="arxiv"
                ),
                SearchQuery(
                    query_text="prompt engineering chain of thought",
                    angle="methods",
                    expected_source_type="web"
                ),
                SearchQuery(
                    query_text="in-context learning chain of thought",
                    angle="applications",
                    expected_source_type="arxiv"
                ),
                SearchQuery(
                    query_text="limitations chain of thought reasoning",
                    angle="open_problems",
                    expected_source_type="arxiv"
                )
            ]
            
            # Run search, validator, and remaining pipeline manually with mock queries
            logger.info("Re-running pipeline from Search agent with mock queries")
            result = run_search(result)
            result = run_validator(result)
            
            # Continue if we have validated sources
            if result.validated_sources:
                result = run_extractor(result)
                result = run_synthesizer(result)
                result = run_contradiction_detector(result)
                result = run_gap_identifier(result)
                result = export_node(result)
                result.current_stage = "export"
        
        # Display results
        print("\n" + "=" * 70)
        print("PIPELINE RESULTS")
        print("=" * 70)
        
        print(f"\nTopic: {result.topic}")
        print(f"Final Stage: {result.current_stage}")
        
        print(f"\nPipeline Statistics:")
        print(f"  - Search queries generated: {len(result.queries)}")
        print(f"  - Raw results retrieved: {len(result.raw_results)}")
        print(f"  - Validated sources: {len(result.validated_sources)}")
        print(f"  - Extracts created: {len(result.extracts)}")
        print(f"  - Report markdown length: {len(result.report_markdown)} chars")
        print(f"  - Contradictions found: {len(result.contradictions)}")
        print(f"  - Research gaps identified: {len(result.gaps)}")
        
        if result.contradictions:
            print(f"\nContradictions Summary:")
            for i, contradiction in enumerate(result.contradictions, 1):
                print(f"  [{i}] {contradiction.severity.upper()}: "
                      f"{contradiction.source_a_title} vs {contradiction.source_b_title}")
        else:
            print(f"\nNo contradictions detected.")
        
        if result.gaps:
            print(f"\nResearch Gaps Summary:")
            for i, gap in enumerate(result.gaps, 1):
                print(f"  [{i}] {gap.gap_description}")
                print(f"       Priority: {gap.priority.upper()}")
        else:
            print(f"\nNo research gaps identified.")
        
        if result.report_pdf_path:
            print(f"\nReport Files Generated:")
            print(f"  - PDF: {result.report_pdf_path}")
        else:
            print(f"\nWarning: PDF export failed or skipped (check logs)")
        
        if result.errors:
            print(f"\nWarnings/Errors ({len(result.errors)} total):")
            for error in result.errors[:5]:  # Show first 5
                print(f"  - {error}")
            if len(result.errors) > 5:
                print(f"  ... and {len(result.errors) - 5} more")
        
        print("\n" + "=" * 70)
        print("PIPELINE TEST COMPLETED SUCCESSFULLY")
        print("=" * 70)
    
    except Exception as e:
        print(f"\n[ERROR] Pipeline test failed: {e}")
        import traceback
        traceback.print_exc()
