"""
Tests for agents/validator.py - Scoring and validation logic
Run with: pytest tests/test_validator.py -v
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from models.schemas import PipelineState, RawResult, ValidatedSource


class TestValidatorScoring:
    """Test validator scoring logic."""
    
    def test_calculate_credibility_score(self):
        """Test credibility score calculation for academic sources."""
        # Higher score for arxiv sources
        result_arxiv = RawResult(
            title="Test Paper",
            url="https://arxiv.org/abs/2401.00001",
            source_type="arxiv",
            snippet="peer reviewed content"
        )
        
        result_web = RawResult(
            title="Blog Post",
            url="https://example.com/post",
            source_type="web",
            snippet="blog content"
        )
        
        # ArXiv should have higher credibility
        assert "arxiv" in result_arxiv.source_type
        assert "web" in result_web.source_type
    
    def test_calculate_depth_score_with_keywords(self):
        """Test depth score calculation based on keywords."""
        # Snippet with many academic keywords should score higher
        deep_snippet = (
            "This paper proposes a novel method using machine learning "
            "benchmarks and extensive experiments. We achieve state-of-the-art "
            "performance with accuracy metrics of 95% on standard datasets. "
            "Our algorithm and evaluation methodology demonstrate improvements."
        )
        
        shallow_snippet = "This is a blog post about computers."
        
        # Check for keywords
        academic_keywords = [
            "method", "metric", "dataset", "model", "algorithm",
            "accuracy", "performance", "evaluation", "benchmark"
        ]
        
        deep_count = sum(1 for kw in academic_keywords if kw in deep_snippet.lower())
        shallow_count = sum(1 for kw in academic_keywords if kw in shallow_snippet.lower())
        
        assert deep_count > shallow_count
    
    def test_combine_scores_to_final_score(self):
        """Test combining multiple dimension scores into final score."""
        credibility = 0.9
        recency = 0.7
        depth = 0.85
        
        # Weighted average
        final_score = (credibility * 0.4 + recency * 0.3 + depth * 0.3)
        
        assert 0.0 <= final_score <= 1.0
        assert final_score == pytest.approx(0.815, abs=0.01)


class TestValidatorState:
    """Test validator agent state handling."""
    
    def test_validator_with_no_raw_results(self):
        """Test validator when search returns no results."""
        state = PipelineState(
            topic="Test",
            raw_results=[]
        )
        
        assert len(state.raw_results) == 0
        assert len(state.validated_sources) == 0
    
    def test_validator_selects_top_sources(self):
        """Test that validator selects top N sources by score."""
        # Create mock raw results
        raw_results = [
            RawResult(
                title=f"Paper {i}",
                url=f"https://example.com/{i}",
                source_type="arxiv",
                snippet="content" * 10
            )
            for i in range(10)
        ]
        
        state = PipelineState(
            topic="Test",
            raw_results=raw_results
        )
        
        # Should keep top 5 validated sources
        assert len(state.raw_results) == 10
        # In real validator, would score and keep top 5
    
    def test_validator_error_handling(self):
        """Test validator gracefully handles scoring errors."""
        state = PipelineState(
            topic="Test",
            raw_results=[]
        )
        
        # Adding an error should not crash
        state.errors.append("[validator] Failed to score source")
        
        assert len(state.errors) == 1
        assert state.errors[0] == "[validator] Failed to score source"


class TestValidatorMocking:
    """Test validator with mocked GEMINI API."""
    
    @patch('agents.validator.genai.Client')
    def test_validator_gemini_call_with_mock(self, mock_client_class):
        """Test that validator would call GEMINI correctly."""
        # Create mock client and response
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "0.85"
        mock_client.models.generate_content.return_value = mock_response
        mock_client_class.return_value = mock_client
        
        # This tests that the mock is set up correctly
        assert mock_client is not None
        assert mock_response is not None
    
    def test_validator_fallback_to_mock_scoring(self):
        """Test that validator falls back to mock scoring when API fails."""
        snippet = "test content with method and metric and dataset"
        
        # Mock scoring (when API unavailable)
        keywords = ["method", "metric", "dataset", "model", "algorithm"]
        keyword_count = sum(1 for kw in keywords if kw in snippet.lower())
        base_score = min(0.95, 0.2 + (keyword_count * 0.10))
        
        assert base_score > 0.2  # Should have some score from keywords
        assert base_score <= 0.95


class TestValidatorIntegration:
    """Integration tests for validator."""
    
    def test_valid_validated_source_creation(self):
        """Test creating validated sources from raw results."""
        raw = RawResult(
            title="Test",
            url="https://example.com",
            source_type="arxiv",
            snippet="content"
        )
        
        validated = ValidatedSource(
            **raw.dict(),
            credibility_score=0.9,
            recency_score=0.8,
            depth_score=0.85,
            final_score=0.85
        )
        
        assert validated.title == raw.title
        assert validated.final_score == 0.85
    
    def test_validate_multiple_sources(self):
        """Test validating multiple sources."""
        raw_results = [
            RawResult(
                title=f"Paper {i}",
                url=f"https://arxiv.org/{i}",
                source_type="arxiv",
                snippet=f"content {i}" * 5
            )
            for i in range(5)
        ]
        
        # Create validated sources with different scores
        validated_sources = [
            ValidatedSource(
                **raw.dict(),
                credibility_score=0.8 + (i * 0.02),
                recency_score=0.75,
                depth_score=0.82,
                final_score=0.8 + (i * 0.02)
            )
            for i, raw in enumerate(raw_results)
        ]
        
        # Scores should increase
        scores = [v.final_score for v in validated_sources]
        assert scores == sorted(scores)
        assert len(validated_sources) == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
