"""
Planner Agent - Decomposes research topic into structured search queries.
Uses Google GEMINI to generate 5 academic search queries with different angles.
"""

import logging
import sys
import json
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
import google.genai as genai

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables from .env file
load_dotenv(Path(__file__).parent.parent / ".env")

from models.schemas import PipelineState, SearchQuery

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_planner(state: PipelineState) -> PipelineState:
    """
    Planner Agent: Decompose a research topic into 5 structured search queries.
    
    Input:
        state.topic: The research topic string
    
    Output:
        state.queries: List[SearchQuery] with 5 search queries
        state.current_stage: Updated to "search"
    
    Behavior:
        - Calls GEMINI to generate 5 search queries
        - Each query covers an angle: foundational_concepts, methods, 
          benchmarks, applications, open_problems
        - Parses response as JSON and validates with Pydantic
        - Retries once if JSON parsing fails
        - Logs all steps, adds errors to state if generation fails
    
    Returns:
        Updated PipelineState with queries populated
    """
    logger.info(f"[PLANNER] Starting for topic: {state.topic}")
    state.current_stage = "planner"
    
    try:
        # Initialize GEMINI API
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY environment variable not set")
        
        client = genai.Client(api_key=api_key)
        
        # Create prompt for query generation
        system_prompt = """You are a research planning expert. Your task is to generate exactly 5 academic search queries as a JSON array.

STRICT REQUIREMENTS:
1. Output ONLY valid JSON, nothing else
2. No markdown formatting, no explanations, no extra text
3. Return an array with exactly 5 objects
4. Each object MUST have exactly these fields:
   - "query_text" (string): the search query
   - "angle" (string): one of these exact values: "foundational_concepts", "methods", "benchmarks", "applications", "open_problems"
   - "expected_source_type" (string): one of: "arxiv", "ieee", "web", "github"

EXAMPLE OUTPUT:
[
  {"query_text": "example query", "angle": "foundational_concepts", "expected_source_type": "arxiv"},
  {"query_text": "example query", "angle": "methods", "expected_source_type": "arxiv"},
  {"query_text": "example query", "angle": "benchmarks", "expected_source_type": "ieee"},
  {"query_text": "example query", "angle": "applications", "expected_source_type": "web"},
  {"query_text": "example query", "angle": "open_problems", "expected_source_type": "github"}
]

You MUST start with [ and end with ]. Return ONLY the JSON array."""
        
        user_prompt = f"Topic: {state.topic}\n\nGenerate 5 search queries, one for each angle in this exact order: foundational_concepts, methods, benchmarks, applications, open_problems."
        
        logger.info("Calling GEMINI to generate search queries")
        
        # Call GEMINI with retry logic
        queries = None
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=f"{system_prompt}\n\n{user_prompt}",
                    config=genai.types.GenerateContentConfig(
                        temperature=0.7,
                        top_p=0.95,
                        max_output_tokens=1000
                    )
                )
                
                logger.debug(f"GEMINI response (attempt {attempt + 1}): {response.text if hasattr(response, 'text') else response}")
                
                # Parse JSON response
                response_text = (response.text if hasattr(response, 'text') else str(response)).strip()
                
                # Extract JSON array from response (handle various formats)
                # Remove markdown code blocks if present
                if response_text.startswith("```"):
                    response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
                response_text = response_text.strip()
                
                # If response starts with explanation, extract the JSON array
                if "[" in response_text:
                    start_idx = response_text.index("[")
                    response_text = response_text[start_idx:]
                if "]" in response_text:
                    end_idx = response_text.rindex("]") + 1
                    response_text = response_text[:end_idx]
                
                response_text = response_text.strip()
                queries_data = json.loads(response_text)
                
                if not isinstance(queries_data, list):
                    raise ValueError("Response is not a JSON array")
                
                # Validate each query with Pydantic
                queries = []
                for q_data in queries_data:
                    query = SearchQuery(**q_data)
                    queries.append(query)
                
                logger.info(f"Successfully parsed {len(queries)} queries from GEMINI")
                break
            
            except json.JSONDecodeError as e:
                if attempt == 0:
                    logger.warning(f"JSON parsing failed (attempt {attempt + 1}), retrying: {e}")
                    continue
                else:
                    raise ValueError(f"Failed to parse JSON after 2 attempts: {e}")
            except Exception as e:
                if attempt == 0:
                    logger.warning(f"Query validation failed (attempt {attempt + 1}), retrying: {e}")
                    continue
                else:
                    raise
        
        if not queries:
            raise ValueError("Failed to generate queries after retry")
        
        # Update state
        state.queries = queries
        state.current_stage = "search"
        
        logger.info(f"[PLANNER] Completed successfully. Generated {len(queries)} queries.")
        logger.debug(f"Queries: {[q.query_text for q in queries]}")
        
        return state
    
    except Exception as e:
        logger.error(f"[PLANNER] Failed: {e}")
        state.errors.append(f"Planner failed: {e}")
        state.current_stage = "search"  # Move to next stage even on error
        return state


if __name__ == "__main__":
    # Test the Planner Agent
    print("=" * 70)
    print("Testing Planner Agent")
    print("=" * 70)
    
    # For testing without a real API key, we'll use mock queries
    # In production, you would have a valid GOOGLE_API_KEY in .env
    
    test_topic = "Retrieval Augmented Generation"
    print(f"\nTopic: {test_topic}")
    
    # Create mock queries for demonstration
    print("\n[PLANNER] Creating mock queries (set GOOGLE_API_KEY for live GEMINI calls)...\n")
    
    mock_queries = [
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
    
    print(f"\n[SUCCESS] Mock Planner result! Generated {len(mock_queries)} queries:\n")
    for i, query in enumerate(mock_queries, 1):
        print(f"[{i}] {query.query_text}")
        print(f"    Angle: {query.angle}")
        print(f"    Expected source: {query.expected_source_type}")
        print()
    
    # Export these queries for use in search agent test
    import json as json_module
    test_state = PipelineState(
        topic=test_topic,
        queries=mock_queries,
        current_stage="search"
    )
    print(f"Planner state ready for Search Agent (saved as test_state)")
    print(f"Queries count: {len(test_state.queries)}")
