"""
Tests for models/schemas.py - Pydantic model validation
Run with: pytest tests/test_schemas.py -v
"""

import pytest
from datetime import datetime
from models.schemas import (
    SearchQuery, RawResult, ValidatedSource, Extract, 
    Contradiction, ResearchGap, PipelineState
)


class TestSearchQuery:
    """Test SearchQuery schema."""
    
    def test_valid_search_query(self):
        """Test creating a valid search query."""
        query = SearchQuery(
            query_text="attention mechanisms",
            angle="methods",
            expected_source_type="arxiv"
        )
        assert query.query_text == "attention mechanisms"
        assert query.angle == "methods"
        assert query.expected_source_type == "arxiv"
    
    def test_invalid_search_query_missing_field(self):
        """Test that missing required field raises validation error."""
        with pytest.raises(Exception):  # Pydantic ValidationError
            SearchQuery(
                query_text="attention mechanisms",
                # Missing angle and expected_source_type
            )
    
    def test_invalid_source_type(self):
        """Test that invalid source_type is rejected."""
        with pytest.raises(Exception):  # Pydantic ValidationError
            SearchQuery(
                query_text="test",
                angle="foundational_concepts",
                expected_source_type="invalid_type"
            )


class TestRawResult:
    """Test RawResult schema."""
    
    def test_valid_raw_result(self):
        """Test creating a valid raw result."""
        result = RawResult(
            title="Test Paper",
            url="https://example.com/paper",
            source_type="arxiv",
            snippet="This is a test snippet",
            published_date="2024-01-15",
            pdf_url="https://example.com/paper.pdf"
        )
        assert result.title == "Test Paper"
        assert result.source_type == "arxiv"
        assert result.published_date == "2024-01-15"
    
    def test_raw_result_optional_fields(self):
        """Test that optional fields can be None."""
        result = RawResult(
            title="Test",
            url="https://example.com",
            source_type="web",
            snippet="snippet"
        )
        assert result.published_date is None
        assert result.pdf_url is None


class TestValidatedSource:
    """Test ValidatedSource schema."""
    
    def test_validated_source_with_scores(self):
        """Test creating a validated source with all scores."""
        source = ValidatedSource(
            title="Validated Paper",
            url="https://example.com/paper",
            source_type="arxiv",
            snippet="Good paper",
            credibility_score=0.9,
            recency_score=0.8,
            depth_score=0.85,
            final_score=0.85
        )
        assert source.final_score == 0.85
        assert 0.0 <= source.credibility_score <= 1.0
        assert 0.0 <= source.final_score <= 1.0
    
    def test_validated_source_invalid_score(self):
        """Test that scores outside 0-1 range are rejected."""
        with pytest.raises(Exception):  # Pydantic ValidationError
            ValidatedSource(
                title="Test",
                url="https://example.com",
                source_type="web",
                snippet="test",
                credibility_score=1.5,  # Invalid: > 1.0
                recency_score=0.8,
                depth_score=0.8,
                final_score=0.8
            )


class TestExtract:
    """Test Extract schema."""
    
    def test_valid_extract(self):
        """Test creating a valid extract with all fields."""
        extract = Extract(
            source_title="Test Paper",
            source_url="https://example.com",
            key_findings=["Finding 1", "Finding 2"],
            metrics=["Accuracy: 92%"],
            datasets_used=["Dataset1"],
            model_names=["BERT"],
            verbatim_quote="Important quote",
            future_work=["Improve efficiency"]
        )
        assert len(extract.key_findings) == 2
        assert extract.model_names[0] == "BERT"
        assert extract.extract_failed is False
    
    def test_extract_with_defaults(self):
        """Test extract with default empty lists."""
        extract = Extract(
            source_title="Test",
            source_url="https://example.com"
        )
        assert extract.key_findings == []
        assert extract.metrics == []
        assert extract.future_work == []


class TestContradiction:
    """Test Contradiction schema."""
    
    def test_valid_contradiction(self):
        """Test creating a valid contradiction."""
        contradiction = Contradiction(
            source_a_title="Paper A",
            source_b_title="Paper B",
            claim_a="Method X is superior",
            claim_b="Method Y is superior",
            conflict_description="Papers disagree on method superiority",
            severity="major"
        )
        assert contradiction.severity == "major"
        assert contradiction.source_a_title == "Paper A"
    
    def test_invalid_severity(self):
        """Test that invalid severity values are rejected."""
        with pytest.raises(Exception):  # Pydantic ValidationError
            Contradiction(
                source_a_title="Paper A",
                source_b_title="Paper B",
                claim_a="Claim A",
                claim_b="Claim B",
                conflict_description="Conflict",
                severity="invalid"
            )


class TestResearchGap:
    """Test ResearchGap schema."""
    
    def test_valid_gap(self):
        """Test creating a valid research gap."""
        gap = ResearchGap(
            gap_description="Lack of efficient algorithms",
            mentioned_by=["Paper1", "Paper2"],
            suggested_direction="Develop more efficient approaches",
            priority="high"
        )
        assert gap.priority == "high"
        assert len(gap.mentioned_by) == 2
    
    def test_gap_with_empty_mentioned_by(self):
        """Test gap with no sources mentioned."""
        gap = ResearchGap(
            gap_description="Unknown gap",
            suggested_direction="Research this",
            priority="low"
        )
        assert gap.mentioned_by == []


class TestPipelineState:
    """Test PipelineState schema."""
    
    def test_initial_pipeline_state(self):
        """Test creating an initial pipeline state."""
        state = PipelineState(topic="Test Topic")
        assert state.topic == "Test Topic"
        assert state.current_stage == "init"
        assert state.queries == []
        assert state.raw_results == []
        assert state.errors == []
    
    def test_pipeline_state_with_results(self):
        """Test pipeline state with populated results."""
        query = SearchQuery(
            query_text="test",
            angle="methods",
            expected_source_type="arxiv"
        )
        
        state = PipelineState(
            topic="Test",
            queries=[query],
            report_markdown="# Test Report",
            current_stage="export"
        )
        
        assert len(state.queries) == 1
        assert state.report_markdown == "# Test Report"
        assert state.current_stage == "export"
    
    def test_pipeline_state_with_errors(self):
        """Test adding errors to pipeline state."""
        state = PipelineState(topic="Test")
        state.errors.append("[planner] API call failed")
        
        assert len(state.errors) == 1
        assert "[planner]" in state.errors[0]


class TestSchemaIntegration:
    """Integration tests for multiple schemas."""
    
    def test_complete_pipeline_state(self):
        """Test a complete pipeline state with all components."""
        # Create all components
        query = SearchQuery(
            query_text="transformers",
            angle="methods",
            expected_source_type="arxiv"
        )
        
        raw_result = RawResult(
            title="Attention is All You Need",
            url="https://arxiv.org/abs/1706.03762",
            source_type="arxiv",
            snippet="Introducing the transformer architecture"
        )
        
        validated = ValidatedSource(
            title="Attention is All You Need",
            url="https://arxiv.org/abs/1706.03762",
            source_type="arxiv",
            snippet="Introducing the transformer architecture",
            credibility_score=0.95,
            recency_score=0.7,
            depth_score=0.9,
            final_score=0.85
        )
        
        extract = Extract(
            source_title="Attention is All You Need",
            source_url="https://arxiv.org/abs/1706.03762",
            key_findings=["Introduced transformer architecture"],
            model_names=["Transformer"]
        )
        
        gap = ResearchGap(
            gap_description="Improving transformer efficiency",
            suggested_direction="Develop more efficient variants",
            priority="high"
        )
        
        # Create complete state
        state = PipelineState(
            topic="Transformer Architectures",
            queries=[query],
            raw_results=[raw_result],
            validated_sources=[validated],
            extracts=[extract],
            gaps=[gap],
            report_markdown="# Report",
            current_stage="export"
        )
        
        # Validate all components are present
        assert len(state.queries) == 1
        assert len(state.raw_results) == 1
        assert len(state.validated_sources) == 1
        assert len(state.extracts) == 1
        assert len(state.gaps) == 1
        assert state.current_stage == "export"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
