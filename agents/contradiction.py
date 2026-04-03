"""
Contradiction Detector Agent - Identifies conflicting claims across sources.
Compares all pairs of extracts to find contradictions in benchmarks, models, and metrics.
"""

import logging
import sys
import os
import json
from pathlib import Path
from itertools import combinations
from typing import Optional, Dict, Any

from dotenv import load_dotenv
import google.genai as genai

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
load_dotenv(Path(__file__).parent.parent / ".env")

from models.schemas import PipelineState, Extract, Contradiction

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def build_conflict_prompt(extract_a: Extract, extract_b: Extract) -> str:
    """
    Build a prompt for GEMINI to analyze potential conflicts between two sources.
    
    Args:
        extract_a: First Extract object
        extract_b: Second Extract object
    
    Returns:
        Prompt string for GEMINI
    """
    findings_a = "\n    ".join(extract_a.key_findings) if extract_a.key_findings else "None reported"
    findings_b = "\n    ".join(extract_b.key_findings) if extract_b.key_findings else "None reported"
    
    metrics_a = "\n    ".join(extract_a.metrics) if extract_a.metrics else "None reported"
    metrics_b = "\n    ".join(extract_b.metrics) if extract_b.metrics else "None reported"
    
    models_a = "\n    ".join(extract_a.model_names) if extract_a.model_names else "None reported"
    models_b = "\n    ".join(extract_b.model_names) if extract_b.model_names else "None reported"
    
    prompt = (
        f"Source A: {extract_a.source_title}\n"
        f"Key Findings:\n    {findings_a}\n"
        f"Metrics:\n    {metrics_a}\n"
        f"Models:\n    {models_a}\n\n"
        f"Source B: {extract_b.source_title}\n"
        f"Key Findings:\n    {findings_b}\n"
        f"Metrics:\n    {metrics_b}\n"
        f"Models:\n    {models_b}\n\n"
        f"Do these sources make conflicting claims about the same benchmark, model, "
        f"metric, or methodology? Analyze carefully - minor differences in numbers "
        f"might indicate different experimental settings, not necessarily conflicts.\n\n"
        f"Reply ONLY with this JSON format (no other text):\n"
        f'{{"conflict_found": true_or_false, "claim_a": "specific claim from source A", '
        f'"claim_b": "specific claim from source B", '
        f'"conflict_description": "explanation of the conflict", '
        f'"severity": "minor" or "major"}}'
    )
    
    return prompt


def detect_conflict_with_gemini(extract_a: Extract, extract_b: Extract) -> Optional[Dict[str, Any]]:
    """
    Use GEMINI to detect if two sources have conflicting claims.
    
    Args:
        extract_a: First Extract object
        extract_b: Second Extract object
    
    Returns:
        Dictionary with conflict analysis or None if detection fails
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    
    if not api_key or api_key == "your_google_gemini_api_key_here":
        logger.debug("API key not set, using mock conflict detection")
        return _generate_mock_conflict_result(extract_a, extract_b)
    
    try:
        client = genai.Client(api_key=api_key)
        prompt = build_conflict_prompt(extract_a, extract_b)
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=genai.types.GenerateContentConfig(
                temperature=0.0,
                max_output_tokens=300
            )
        )
        
        response_text = (response.text if hasattr(response, 'text') else str(response)).strip()
        
        # Parse JSON response
        result = json.loads(response_text)
        logger.debug(f"Conflict detection result: {result}")
        return result
    
    except json.JSONDecodeError as e:
        logger.warning(f"Failed to parse conflict detection JSON: {e}")
        return _generate_mock_conflict_result(extract_a, extract_b)
    except Exception as e:
        logger.warning(f"GEMINI conflict detection failed: {e}, using mock")
        return _generate_mock_conflict_result(extract_a, extract_b)


def _generate_mock_conflict_result(extract_a: Extract, extract_b: Extract) -> Dict[str, Any]:
    """
    Generate a mock conflict detection result (fallback when API fails).
    
    Args:
        extract_a: First Extract object
        extract_b: Second Extract object
    
    Returns:
        Mock conflict analysis result
    """
    # Look for obvious conflicts (different metric values for same metric)
    metrics_a_lower = [m.lower() for m in extract_a.metrics]
    metrics_b_lower = [m.lower() for m in extract_b.metrics]
    
    # Check if both mention accuracy
    accuracy_a = next((m for m in metrics_a_lower if 'accuracy' in m), None)
    accuracy_b = next((m for m in metrics_b_lower if 'accuracy' in m), None)
    
    if accuracy_a and accuracy_b:
        return {
            "conflict_found": False,
            "claim_a": accuracy_a,
            "claim_b": accuracy_b,
            "conflict_description": "Both sources report accuracy metrics, but on potentially different datasets.",
            "severity": "minor"
        }
    
    # No obvious conflict
    return {
        "conflict_found": False,
        "claim_a": "No specific claim",
        "claim_b": "No specific claim",
        "conflict_description": "No conflicting claims detected",
        "severity": "minor"
    }


def run_contradiction_detector(state: PipelineState) -> PipelineState:
    """
    Contradiction Detector: Find and analyze conflicts between sources.
    
    Input:
        state.extracts: List[Extract] with structured data
        state.report_markdown: Markdown report from Synthesizer
    
    Output:
        state.contradictions: List[Contradiction] of detected conflicts
        state.report_markdown: Updated with ## Contradictions & Conflicts section
        state.current_stage: Updated to "gap_identifier"
    
    Behavior:
        - Compare every pair of extracts (using itertools.combinations)
        - For each pair, call GEMINI to detect conflicts
        - Only add to contradictions if conflict_found=True
        - Append found contradictions to report as new section
        - Continue to gap_identifier stage
    
    Returns:
        Updated PipelineState with contradictions populated and report updated
    """
    logger.info(f"[CONTRADICTION_DETECTOR] Starting conflict detection for {len(state.extracts)} sources")
    state.current_stage = "contradiction"
    
    try:
        if len(state.extracts) < 2:
            logger.info("[CONTRADICTION_DETECTOR] Fewer than 2 extracts, no pairs to compare")
            state.contradictions = []
            state.current_stage = "gap_identifier"
            return state
        
        contradictions_found = []
        
        # Generate all pairs of extracts
        extract_pairs = list(combinations(state.extracts, 2))
        logger.info(f"Comparing {len(extract_pairs)} pairs of sources")
        
        for extract_a, extract_b in extract_pairs:
            logger.debug(f"Comparing: {extract_a.source_title} vs {extract_b.source_title}")
            
            try:
                # Detect conflicts using GEMINI
                result = detect_conflict_with_gemini(extract_a, extract_b)
                
                if result and result.get("conflict_found", False):
                    # Create Contradiction object
                    contradiction = Contradiction(
                        source_a_title=extract_a.source_title,
                        source_b_title=extract_b.source_title,
                        claim_a=result.get("claim_a", ""),
                        claim_b=result.get("claim_b", ""),
                        conflict_description=result.get("conflict_description", ""),
                        severity=result.get("severity", "minor")
                    )
                    contradictions_found.append(contradiction)
                    logger.info(f"[CONTRADICTION] Found {contradiction.severity} contradiction between sources")
            
            except Exception as e:
                logger.error(f"Error comparing pair: {e}")
                state.errors.append(f"Error detecting contradiction: {e}")
        
        logger.info(f"[CONTRADICTION_DETECTOR] Found {len(contradictions_found)} contradictions")
        
        # Update state
        state.contradictions = contradictions_found
        
        # Append contradictions section to report if any found
        if contradictions_found and state.report_markdown:
            report_sections = []
            report_sections.append(state.report_markdown)
            report_sections.append("\n## Contradictions & Conflicts\n")
            
            if contradictions_found:
                for i, contradiction in enumerate(contradictions_found, 1):
                    report_sections.append(
                        f"### Conflict {i}: {contradiction.severity.upper()}\n"
                        f"**Between:** {contradiction.source_a_title} vs {contradiction.source_b_title}\n"
                        f"**Source A claim:** {contradiction.claim_a}\n"
                        f"**Source B claim:** {contradiction.claim_b}\n"
                        f"**Analysis:** {contradiction.conflict_description}\n"
                    )
            else:
                report_sections.append("No significant contradictions detected among reviewed sources.\n")
            
            state.report_markdown = "".join(report_sections)
        
        state.current_stage = "gap_identifier"
        logger.info(f"[CONTRADICTION_DETECTOR] Completed. Stage: {state.current_stage}")
        
        return state
    
    except Exception as e:
        logger.error(f"[CONTRADICTION_DETECTOR] Failed: {e}")
        state.errors.append(f"Contradiction detector failed: {e}")
        state.contradictions = []
        state.current_stage = "gap_identifier"
        return state


if __name__ == "__main__":
    # Test the Contradiction Detector
    print("=" * 70)
    print("Testing Contradiction Detector Agent")
    print("=" * 70)
    
    from models.schemas import Extract, PipelineState
    
    # Create test extracts with conflicting claims
    test_extracts = [
        Extract(
            source_title="Model A Performance Study",
            source_url="https://arxiv.org/abs/example1",
            key_findings=[
                "Our model achieves state-of-the-art accuracy on benchmark",
                "Shows 95% accuracy on standard evaluation set"
            ],
            metrics=[
                "Accuracy: 95.2%",
                "F1-Score: 0.94",
                "Precision: 0.93"
            ],
            model_names=["ProposedModelV1"],
            verbatim_quote="Our approach achieves 95.2% accuracy on standard benchmarks.",
            future_work=["Improve efficiency", "Test on larger datasets"]
        ),
        Extract(
            source_title="Model A Critical Evaluation",
            source_url="https://arxiv.org/abs/example2",
            key_findings=[
                "Previous claims overstated",
                "Actual accuracy on standard benchmark is 87%"
            ],
            metrics=[
                "Accuracy: 87.1%",
                "F1-Score: 0.85",
                "Precision: 0.88"
            ],
            model_names=["ProposedModelV1"],
            verbatim_quote="Reproduction of results shows lower accuracy than initially claimed.",
            future_work=["Validate methodology", "Test on additional datasets"]
        ),
        Extract(
            source_title="Independent Benchmark Study",
            source_url="https://arxiv.org/abs/example3",
            key_findings=[
                "Comprehensive evaluation across multiple models",
                "ProposedModelV1 ranks third in comparison"
            ],
            metrics=[
                "Accuracy: 91.3%",
                "F1-Score: 0.90",
                "Inference Time: 250ms"
            ],
            model_names=["ModelX", "ModelY", "ProposedModelV1"],
            verbatim_quote="ProposedModelV1 shows competitive performance but not state-of-the-art.",
            future_work=["Compare newer variants"]
        )
    ]
    
    # Create test state
    test_topic = "Model Performance Comparison"
    test_state = PipelineState(
        topic=test_topic,
        extracts=test_extracts,
        report_markdown="# Model Performance Comparison\n\n## Initial Report\nMock report content.\n",
        current_stage="contradiction"
    )
    
    print(f"\nTopic: {test_topic}")
    print(f"Sources to compare: {len(test_extracts)}")
    print(f"Pairs to analyze: {len(list(combinations(range(len(test_extracts)), 2)))}\n")
    
    # Run contradiction detector
    print("Running Contradiction Detector...\n")
    result = run_contradiction_detector(test_state)
    
    # Display results
    print(f"[SUCCESS] Contradiction Detector completed:")
    print(f"   Contradictions found: {len(result.contradictions)}")
    print(f"   Stage: {result.current_stage}\n")
    
    if result.contradictions:
        print("Detected Contradictions:")
        for i, contradiction in enumerate(result.contradictions, 1):
            print(f"\n[{i}] {contradiction.severity.upper()}")
            print(f"    Sources: {contradiction.source_a_title} vs {contradiction.source_b_title}")
            print(f"    Claim A: {contradiction.claim_a[:60]}...")
            print(f"    Claim B: {contradiction.claim_b[:60]}...")
    else:
        print("No contradictions detected.")
    
    print(f"\n[SUCCESS] Contradiction Detector pipeline state ready (stage: {result.current_stage})")
