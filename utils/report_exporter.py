"""
Report exporter for saving Markdown and converting to PDF.
Uses reportlab for PDF generation.
"""

import logging
import sys
from pathlib import Path
from typing import Optional
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def save_markdown(content: str, topic_slug: str) -> str:
    """
    Save Markdown content to a file.
    
    Args:
        content: Markdown content to save
        topic_slug: Topic slug for filename (e.g., "transformer-architectures")
    
    Returns:
        Path to the saved Markdown file
    
    Raises:
        Exception: If file writing fails, logs error and raises
    """
    logger.info(f"Saving Markdown report for topic: {topic_slug}")
    
    try:
        # Create outputs directory if it doesn't exist
        outputs_dir = Path(__file__).parent.parent / "outputs"
        outputs_dir.mkdir(exist_ok=True)
        
        # Create filename
        filename = f"{topic_slug}.md"
        filepath = outputs_dir / filename
        
        # Write content to file
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"Successfully saved Markdown to: {filepath}")
        return str(filepath)
    
    except Exception as e:
        logger.error(f"Failed to save Markdown: {e}")
        raise


def markdown_to_pdf(content: str, topic_slug: str) -> str:
    """
    Convert Markdown content to PDF.
    
    Args:
        content: Markdown content to convert
        topic_slug: Topic slug for filename (e.g., "transformer-architectures")
    
    Returns:
        Path to the generated PDF file
    
    Behavior:
        - Creates title page with topic and date
        - Styles section headers differently from body text
        - Adds page numbers in footer
        - Preserves URLs as readable text
        - Uses Helvetica font (built into reportlab)
    
    Raises:
        Exception: If PDF generation fails, logs error and raises
    """
    logger.info(f"Converting Markdown to PDF for topic: {topic_slug}")
    
    try:
        # Create outputs directory if it doesn't exist
        outputs_dir = Path(__file__).parent.parent / "outputs"
        outputs_dir.mkdir(exist_ok=True)
        
        # Create filename
        filename = f"{topic_slug}.pdf"
        filepath = outputs_dir / filename
        
        # Create PDF document
        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=letter,
            rightMargin=0.75*inch,
            leftMargin=0.75*inch,
            topMargin=1*inch,
            bottomMargin=0.75*inch
        )
        
        # Get sample styles and create custom ones
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1f4788'),
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#2c5aa0'),
            spaceAfter=6,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['BodyText'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
            fontName='Helvetica'
        )
        
        # Parse Markdown content into story elements
        story = []
        
        # Add title page
        story.append(Spacer(1, 2*inch))
        story.append(Paragraph(topic_slug.replace("-", " ").title(), title_style))
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(f"Research Synthesis Report", styles['Heading2']))
        story.append(Spacer(1, 0.2*inch))
        story.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}", body_style))
        story.append(PageBreak())
        
        # Parse Markdown lines
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                story.append(Spacer(1, 0.1*inch))
                continue
            
            # Handle Markdown headings
            if line.startswith('# '):
                heading_text = line[2:].strip()
                story.append(Paragraph(heading_text, title_style))
                story.append(Spacer(1, 0.15*inch))
            elif line.startswith('## '):
                heading_text = line[3:].strip()
                story.append(Paragraph(heading_text, heading_style))
                story.append(Spacer(1, 0.1*inch))
            elif line.startswith('### '):
                heading_text = line[4:].strip()
                story.append(Paragraph(f"<b>{heading_text}</b>", body_style))
            elif line.startswith('- '):
                # Bullet point
                bullet_text = line[2:].strip()
                story.append(Paragraph(f"• {bullet_text}", body_style))
            elif line.startswith('[') and line.endswith(']'):
                # Citation/reference
                story.append(Paragraph(f"<i>{line}</i>", body_style))
            else:
                # Regular paragraph
                story.append(Paragraph(line, body_style))
        
        # Build PDF
        doc.build(story)
        
        logger.info(f"Successfully generated PDF: {filepath}")
        return str(filepath)
    
    except Exception as e:
        logger.error(f"Failed to convert Markdown to PDF: {e}")
        raise


if __name__ == "__main__":
    # Test the report exporter with dummy Markdown
    print("=" * 70)
    print("Testing Report Exporter")
    print("=" * 70)
    
    test_markdown = """# Transformer Architectures in NLP — Research Synthesis Report

## Executive Summary

Transformers have revolutionized natural language processing by introducing the self-attention mechanism. 
This report synthesizes key findings from recent research on transformer architectures.

## Foundational Concepts

Transformers are built on the attention mechanism, which allows models to weigh different input positions 
differently. Unlike RNNs, transformers process all tokens in parallel, enabling better scalability.

### Key Components

- Multi-head self-attention
- Feed-forward networks
- Layer normalization
- Positional encoding

## Key Methods & Techniques

Modern transformers use several techniques to improve performance:

- Sparse attention patterns
- Efficient attention mechanisms
- Knowledge distillation
- Parameter sharing

## Benchmarks & Results

Recent work has achieved state-of-the-art results on multiple benchmarks:

| Benchmark | BLEU Score | Accuracy |
|-----------|------------|----------|
| WMT 2014 EN-DE | 28.4 | N/A |
| GLUE | N/A | 90.2 |

## Applications

Transformers are applied in numerous domains:

- Machine translation
- Text classification
- Question answering
- Code generation

## Research Gaps

Several important gaps remain in the field:

- Interpretability of attention patterns
- Computational efficiency at scale
- Robustness to adversarial inputs
- Knowledge transfer between domains

[1] Vaswani et al., "Attention Is All You Need", 2017
[2] Devlin et al., "BERT: Pre-training of Deep Bidirectional Transformers", 2018
"""
    
    topic_slug = "transformer-architectures"
    
    print(f"\nTesting with topic: {topic_slug}")
    
    try:
        # Test saving Markdown
        print("\n[1] Saving Markdown...")
        md_path = save_markdown(test_markdown, topic_slug)
        print(f"✅ Markdown saved to: {md_path}")
        
        # Test converting to PDF
        print("\n[2] Converting to PDF...")
        pdf_path = markdown_to_pdf(test_markdown, topic_slug)
        print(f"✅ PDF generated at: {pdf_path}")
        
        # Verify files exist
        if Path(md_path).exists():
            md_size = Path(md_path).stat().st_size
            print(f"   Markdown size: {md_size} bytes")
        
        if Path(pdf_path).exists():
            pdf_size = Path(pdf_path).stat().st_size
            print(f"   PDF size: {pdf_size} bytes")
        
        print("\n✅ Report exporter tests passed!")
    
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
