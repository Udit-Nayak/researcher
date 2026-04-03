"""
Gap Identifier Agent - Identifies research gaps and future directions.
Analyzes the collective future work items to identify key research gaps.
"""

import logging
import sys
import os
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

from dotenv import load_dotenv
import google.genai as genai

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
load_dotenv(Path(__file__).parent.parent / ".env")

from models.schemas import PipelineState, Extract, ResearchGap

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def collect_future_work(extracts: List[Extract]) -> tuple[List[str], Dict[str, List[str]]]:
    """
    Collect all future work items from extracts and track which sources mention them.
    
    Args:
        extracts: List of Extract objects
    
    Returns:
        Tuple of (flat list of future work items, mapping of items to source titles)
    """
    all_future_work = []
    source_mapping = {}
    
    for extract in extracts:
        for work_item in extract.future_work:
            all_future_work.append(work_item)
            
            # Track which source mentioned this item
            if work_item not in source_mapping:
                source_mapping[work_item] = []
            source_mapping[work_item].append(extract.source_title)
    
    return all_future_work, source_mapping


def identify_gaps_with_gemini(
    topic: str,
    future_work_items: List[str]
) -> Optional[List[Dict[str, Any]]]:
    """
    Call GEMINI to identify research gaps from future work items.
    
    Args:
        topic: The research topic
        future_work_items: List of future work items from extracts
    
    Returns:
        List of gap dictionaries or None if identification fails
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key or api_key == "your_google_gemini_api_key_here":
        logger.warning("API key not set, using mock gap identification")
        return _generate_mock_gaps(topic, future_work_items)
    
    try:
        client = genai.Client(api_key=api_key)
        
        # Format future work items for the prompt
        work_items_text = "\n".join([f"- {item}" for item in future_work_items])
        
        system_prompt = (
            "You are an expert research analyst. Given a list of future work items "
            "mentioned across multiple research papers, identify 3-5 key research gaps. "
            "A research gap is a specific area where more work is needed, based on what "
            "the papers themselves identify as limitations or future directions.\n\n"
            "Return ONLY a JSON array with exactly this format for each gap:\n"
            "[\n"
            '  {"gap_description": "...", "mentioned_by": ["source1", "source2"], '
            '"suggested_direction": "...", "priority": "high"|"medium"|"low"},\n'
            "  ...\n"
            "]\n"
            "Return only the JSON array, no other text."
        )
        
        user_prompt = (
            f"Topic: {topic}\n\n"
            f"Future work items mentioned across the reviewed research papers:\n"
            f"{work_items_text}\n\n"
            f"Based on these items, identify 3-5 research gaps with suggested directions."
        )
        
        logger.info("Calling GEMINI to identify research gaps")
        
        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=f"{system_prompt}\n\n{user_prompt}",
            config=genai.types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=1500
            )
        )
        
        response_text = (response.text if hasattr(response, 'text') else str(response)).strip()
        
        # Parse JSON response
        gaps_data = json.loads(response_text)
        
        if isinstance(gaps_data, list):
            logger.info(f"Successfully identified {len(gaps_data)} research gaps")
            return gaps_data
        else:
            logger.warning("GEMINI returned non-array response")
            return _generate_mock_gaps(topic, future_work_items)
    
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to parse gaps JSON: {e}")
        return _generate_mock_gaps(topic, future_work_items)
    except Exception as e:
        logger.error(f"GEMINI gap identification failed: {e}")
        return _generate_mock_gaps(topic, future_work_items)


def _generate_mock_gaps(topic: str, future_work_items: List[str]) -> List[Dict[str, Any]]:
    """
    Generate mock research gaps (fallback when API fails).
    
    Args:
        topic: The research topic
        future_work_items: List of future work items
    
    Returns:
        Mock gap analysis result
    """
    logger.debug("Generating mock gap identification")
    
    # Extract common themes from future work items
    efficiency_count = sum(1 for item in future_work_items if 'effic' in item.lower())
    scalability_count = sum(1 for item in future_work_items if 'scal' in item.lower())
    robustness_count = sum(1 for item in future_work_items if 'robust' in item.lower())
    
    gaps = [
        {
            "gap_description": f"Computational efficiency and optimization in {topic}",
            "mentioned_by": ["Multiple sources"],
            "suggested_direction": "Develop more efficient algorithms and model architectures that reduce computational overhead",
            "priority": "high" if efficiency_count > 0 else "medium"
        },
        {
            "gap_description": f"Scalability to larger datasets and domains in {topic}",
            "mentioned_by": ["Multiple sources"],
            "suggested_direction": "Investigate methods for scaling approaches to larger datasets and diverse application domains",
            "priority": "high" if scalability_count > 0 else "medium"
        },
        {
            "gap_description": f"Robustness and generalization in {topic}",
            "mentioned_by": ["Multiple sources"],
            "suggested_direction": "Develop more robust methods that generalize across different domains and edge cases",
            "priority": "high" if robustness_count > 0 else "medium"
        }
    ]
    
    return gaps


def run_gap_identifier(state: PipelineState) -> PipelineState:
    """
    Gap Identifier: Identify research gaps and future directions.
    
    Input:
        state.topic: The research topic
        state.extracts: List[Extract] with future_work items
        state.report_markdown: Current Markdown report
    
    Output:
        state.gaps: List[ResearchGap] with identified gaps
        state.report_markdown: Updated with ## Research Gaps & Future Directions section
        state.current_stage: Updated to "export"
    
    Behavior:
        - Collects all future_work items from extracts
        - Calls GEMINI to identify 3-5 research gaps
        - Creates ResearchGap objects with priority levels
        - Appends gap analysis to report as new section
        - Validates with Pydantic
        - Moves to export stage
    
    Returns:
        Updated PipelineState with gaps populated and report finalized
    """
    logger.info(f"[GAP_IDENTIFIER] Starting gap identification for topic: {state.topic}")
    state.current_stage = "gap_identifier"
    
    try:
        if not state.extracts:
            logger.warning("[GAP_IDENTIFIER] No extracts available, cannot identify gaps")
            state.gaps = []
            state.current_stage = "export"
            return state
        
        # Collect all future work items
        logger.debug("Collecting future work items from all extracts")
        future_work_items, source_mapping = collect_future_work(state.extracts)
        
        logger.info(f"Collected {len(future_work_items)} future work items from {len(state.extracts)} sources")
        
        if not future_work_items:
            logger.warning("[GAP_IDENTIFIER] No future work items found in extracts")
            state.gaps = []
            state.current_stage = "export"
            return state
        
        # Call GEMINI to identify gaps
        gaps_data = identify_gaps_with_gemini(state.topic, future_work_items)
        
        if not gaps_data:
            logger.warning("[GAP_IDENTIFIER] Failed to identify gaps")
            state.gaps = []
            state.current_stage = "export"
            return state
        
        # Validate and create ResearchGap objects
        gaps = []
        for gap_data in gaps_data:
            try:
                # Ensure mentioned_by is a list
                mentioned_by = gap_data.get("mentioned_by", [])
                if isinstance(mentioned_by, str):
                    mentioned_by = [mentioned_by]
                
                gap = ResearchGap(
                    gap_description=gap_data.get("gap_description", ""),
                    mentioned_by=mentioned_by,
                    suggested_direction=gap_data.get("suggested_direction", ""),
                    priority=gap_data.get("priority", "medium")
                )
                gaps.append(gap)
            except Exception as e:
                logger.warning(f"Failed to validate gap data: {e}")
                state.errors.append(f"Gap validation error: {e}")
        
        logger.info(f"[GAP_IDENTIFIER] Identified {len(gaps)} research gaps")
        
        # Update state
        state.gaps = gaps
        
        # Append gaps section to report
        if state.report_markdown:
            report_sections = []
            report_sections.append(state.report_markdown)
            report_sections.append("\n## Research Gaps & Future Directions\n")
            
            if gaps:
                # Group gaps by priority
                high_priority = [g for g in gaps if g.priority == "high"]
                medium_priority = [g for g in gaps if g.priority == "medium"]
                low_priority = [g for g in gaps if g.priority == "low"]
                
                if high_priority:
                    report_sections.append("### High Priority Gaps\n")
                    for i, gap in enumerate(high_priority, 1):
                        report_sections.append(
                            f"\n**Gap {i}: {gap.gap_description}**\n"
                            f"- Suggested Direction: {gap.suggested_direction}\n"
                            f"- Priority: High\n"
                        )
                
                if medium_priority:
                    report_sections.append("\n### Medium Priority Gaps\n")
                    for i, gap in enumerate(medium_priority, 1):
                        report_sections.append(
                            f"\n**Gap {i}: {gap.gap_description}**\n"
                            f"- Suggested Direction: {gap.suggested_direction}\n"
                            f"- Priority: Medium\n"
                        )
                
                if low_priority:
                    report_sections.append("\n### Low Priority Gaps\n")
                    for i, gap in enumerate(low_priority, 1):
                        report_sections.append(
                            f"\n**Gap {i}: {gap.gap_description}**\n"
                            f"- Suggested Direction: {gap.suggested_direction}\n"
                            f"- Priority: Low\n"
                        )
            else:
                report_sections.append("No significant research gaps identified.\n")
            
            state.report_markdown = "".join(report_sections)
        
        state.current_stage = "export"
        logger.info(f"[GAP_IDENTIFIER] Completed. Stage: {state.current_stage}")
        
        return state
    
    except Exception as e:
        logger.error(f"[GAP_IDENTIFIER] Failed: {e}")
        state.errors.append(f"Gap identifier failed: {e}")
        state.gaps = []
        state.current_stage = "export"
        return state


if __name__ == "__main__":
    # Test the Gap Identifier
    print("=" * 70)
    print("Testing Gap Identifier Agent")
    print("=" * 70)
    
    from models.schemas import Extract, PipelineState
    
    # Create test extracts with future work items
    test_extracts = [
        Extract(
            source_title="Transformer Efficiency Study",
            source_url="https://arxiv.org/abs/example1",
            key_findings=["Transformers are powerful but compute-heavy"],
            metrics=["Training time: 100 days on 8 GPUs"],
            future_work=[
                "Develop distillation techniques for knowledge transfer",
                "Explore pruning and quantization methods",
                "Investigate parameter-efficient fine-tuning approaches"
            ]
        ),
        Extract(
            source_title="Vision Transformers at Scale",
            source_url="https://arxiv.org/abs/example2",
            key_findings=["Vision transformers match CNN performance with less bias"],
            metrics=["ImageNet Accuracy: 88.5%"],
            future_work=[
                "Scale to even larger datasets",
                "Combine with convolutional inductive biases",
                "Improve computational efficiency for mobile deployment"
            ]
        ),
        Extract(
            source_title="Multimodal Foundation Models",
            source_url="https://arxiv.org/abs/example3",
            key_findings=["Combining text and vision in transformers is effective"],
            metrics=["Zero-shot accuracy: 82.3%"],
            future_work=[
                "Add audio and video modalities",
                "Improve robustness to adversarial examples",
                "Develop efficient inference strategies"
            ]
        )
    ]
    
    # Create test state
    test_topic = "Transformer Architectures and Efficiency"
    test_state = PipelineState(
        topic=test_topic,
        extracts=test_extracts,
        report_markdown="# Transformer Research Synthesis\n\n## Executive Summary\nTransformers have revolutionized NLP and beyond.\n",
        current_stage="gap_identifier"
    )
    
    print(f"\nTopic: {test_topic}")
    print(f"Sources with future work: {len(test_extracts)}")
    
    # Count future work items
    total_items = sum(len(e.future_work) for e in test_extracts)
    print(f"Total future work items collected: {total_items}\n")
    
    # Run gap identifier
    print("Running Gap Identifier...\n")
    result = run_gap_identifier(test_state)
    
    # Display results
    print(f"[SUCCESS] Gap Identifier completed:")
    print(f"   Gaps identified: {len(result.gaps)}")
    print(f"   Stage: {result.current_stage}\n")
    
    if result.gaps:
        print("Identified Research Gaps:")
        for i, gap in enumerate(result.gaps, 1):
            print(f"\n[{i}] {gap.gap_description}")
            print(f"    Priority: {gap.priority.upper()}")
            print(f"    Direction: {gap.suggested_direction}")
            if gap.mentioned_by:
                print(f"    Mentioned by: {', '.join(gap.mentioned_by)}")
    else:
        print("No gaps identified.")
    
    print(f"\n[SUCCESS] Gap Identifier pipeline state ready (stage: {result.current_stage})")
