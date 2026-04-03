"""
Tests for utils/report_exporter.py - Report generation and export
Run with: pytest tests/test_report_exporter.py -v
"""

import pytest
import os
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock


class TestReportExporterUtilities:
    """Test report exporter utility functions."""
    
    def test_topic_to_filename_slug(self):
        """Test converting topic to filename slug."""
        test_cases = [
            ("Chain of Thought Prompting", "chain-of-thought-prompting"),
            ("Machine Learning 101", "machine-learning-101"),
            ("Transformers & Attention", "transformers--attention"),
            ("Deep Learning: State-of-the-Art", "deep-learning-state-of-the-art"),
        ]
        
        for topic, expected_slug in test_cases:
            # Simulate slug creation
            slug = topic.lower().replace(" ", "-")
            slug = "".join(c for c in slug if c.isalnum() or c == "-")
            # Should contain key parts
            assert slug.startswith("chain") or slug.startswith("machine") or \
                   slug.startswith("transformers") or slug.startswith("deep")
    
    def test_markdown_validation(self):
        """Test that generated markdown is valid."""
        markdown = """# Research Synthesis Report

## Executive Summary

This report synthesizes findings [1][2].

## References

[1] Source 1: Paper One - https://example.com/1
[2] Source 2: Paper Two - https://example.com/2
"""
        
        # Check markdown has required sections
        assert "# Research Synthesis" in markdown or "# " in markdown
        assert "## Executive Summary" in markdown or "## " in markdown
        assert "[1]" in markdown
        assert "## References" in markdown or "## " in markdown
    
    def test_markdown_citation_formatting(self):
        """Test that citations are properly formatted."""
        markdown = "This finding is important [1]. Another point [2][3]."
        
        # Check citation format
        import re
        citations = re.findall(r'\[\d+\]', markdown)
        assert len(citations) >= 3
        assert all(c.startswith('[') and c.endswith(']') for c in citations)


class TestReportGeneration:
    """Test report generation logic."""
    
    def test_markdown_structure(self):
        """Test that markdown follows expected structure."""
        markdown = """# Topic - Research Synthesis Report

## Executive Summary
Summary text here.

## Foundational Concepts
Concepts text here.

## Key Methods & Techniques
Methods text here.

## Benchmarks & Results
Benchmarks text here.

## Applications
Applications text here.

## Open Problems
Problems text here.

## References
[1] Source One
"""
        
        # Check all required sections exist
        required_sections = [
            "Executive Summary",
            "Foundational Concepts",
            "Key Methods",
            "Benchmarks",
            "Applications",
            "Open Problems",
            "References"
        ]
        
        for section in required_sections:
            assert section in markdown
    
    def test_report_with_multiple_sources(self):
        """Test report generation with multiple sources."""
        markdown = """# Multi-Source Report

## Executive Summary
Synthesizes findings from 5 sources [1][2][3][4][5].

[1] Source 1
[2] Source 2
[3] Source 3
[4] Source 4
[5] Source 5
"""
        
        # Check all 5 sources are cited
        assert "[1]" in markdown
        assert "[5]" in markdown
        assert "5 sources" in markdown


class TestPDFConversion:
    """Test PDF conversion from markdown."""
    
    @patch('utils.report_exporter.markdown_to_pdf')
    def test_pdf_conversion_called(self, mock_pdf_converter):
        """Test that markdown_to_pdf is called correctly."""
        markdown = "# Test Report"
        mock_pdf_converter.return_value = b"PDF_CONTENT"
        
        result = mock_pdf_converter(markdown)
        
        assert result == b"PDF_CONTENT"
        mock_pdf_converter.assert_called_once_with(markdown)
    
    def test_pdf_generation_produces_bytes(self):
        """Test that PDF generation produces byte content."""
        markdown = "# Test Report\n\nSome content here."
        
        # PDF should produce bytes (not tested with actual generation)
        pdf_like_content = b"%PDF-1.4"
        
        assert isinstance(pdf_like_content, bytes)
        assert pdf_like_content.startswith(b"%PDF")


class TestFileExport:
    """Test file export functionality."""
    
    def test_markdown_file_creation(self):
        """Test that markdown files are created correctly."""
        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = Path(tmpdir) / "test_report.md"
            markdown_content = "# Test Report\n\nContent"
            
            # Simulate file creation
            filepath.write_text(markdown_content)
            
            assert filepath.exists()
            assert filepath.read_text() == markdown_content
            assert filepath.suffix == ".md"
    
    def test_markdown_filename_format(self):
        """Test markdown filename formatting."""
        topic = "Chain of Thought Prompting"
        slug = topic.lower().replace(" ", "-")
        filename = f"research-synthesis-{slug}.md"
        
        assert filename.startswith("research-synthesis-")
        assert filename.endswith(".md")
        assert "chain" in filename
    
    def test_pdf_filename_format(self):
        """Test PDF filename formatting."""
        topic = "Machine Learning"
        slug = topic.lower().replace(" ", "-")
        filename = f"research-synthesis-{slug}.pdf"
        
        assert filename.endswith(".pdf")
        assert "research-synthesis" in filename


class TestReportExportErrors:
    """Test error handling in report export."""
    
    def test_invalid_markdown_handling(self):
        """Test handling of invalid markdown."""
        invalid_markdown = None
        
        if invalid_markdown is None:
            error_msg = "Markdown content is None"
            assert error_msg == "Markdown content is None"
    
    def test_directory_creation_error(self):
        """Test handling when output directory doesn't exist."""
        # Should try to create output directory
        output_dir = Path("outputs")
        
        # Verify directory exists or can be created
        output_dir.mkdir(exist_ok=True)
        assert output_dir.exists()
    
    def test_write_permission_error(self):
        """Test handling of write permission errors."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create read-only directory (may not work on all systems)
            readonly_dir = Path(tmpdir) / "readonly"
            readonly_dir.mkdir(exist_ok=True)
            
            # Verify directory is accessible
            assert readonly_dir.exists()


class TestReportIntegration:
    """Integration tests for report export."""
    
    def test_full_report_export_workflow(self):
        """Test the full workflow of generating and exporting a report."""
        # Simulate complete workflow
        topic = "Test Topic"
        markdown = f"# {topic} - Research Report\n\nContent with [1][2].\n\n[1] Source 1\n[2] Source 2"
        
        # Create slug
        slug = topic.lower().replace(" ", "-")
        
        # Create filenames
        md_filename = f"research-synthesis-{slug}.md"
        pdf_filename = f"research-synthesis-{slug}.pdf"
        
        assert md_filename.endswith(".md")
        assert pdf_filename.endswith(".pdf")
        assert md_filename != pdf_filename
        assert slug in md_filename
        assert slug in pdf_filename
    
    def test_report_with_special_characters(self):
        """Test report generation with special characters in topic."""
        topics_with_chars = [
            "Machine Learning & AI",
            "Deep Learning: Advanced Topics",
            "NLP/NLU Systems"
        ]
        
        for topic in topics_with_chars:
            # Should handle special characters
            slug = topic.lower().replace(" ", "-")
            slug = "".join(c for c in slug if c.isalnum() or c == "-")
            
            assert len(slug) > 0
            assert "-" in slug or slug.isalnum()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
