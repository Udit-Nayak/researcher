"""
PDF parser for downloading and extracting text from PDF files.
Uses pdfplumber to extract text from PDFs.
"""

import logging
import sys
from pathlib import Path
from typing import Optional
import tempfile
import requests
import pdfplumber

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Maximum text to extract from a PDF
MAX_PDF_TEXT_LENGTH = 8000

# Request timeout
REQUEST_TIMEOUT = 30


def download_pdf(url: str) -> Optional[str]:
    """
    Download a PDF from a URL and save it to a temporary file.
    
    Args:
        url: The URL to download the PDF from
    
    Returns:
        Path to the temporary file where PDF was saved
        Returns None if download fails
    """
    logger.info(f"Downloading PDF from: {url}")
    
    try:
        # Make request to download PDF
        response = requests.get(url, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        
        # Create temporary file
        temp_file = tempfile.NamedTemporaryFile(
            delete=False,
            suffix=".pdf",
            dir=None
        )
        
        # Write PDF content to file
        temp_file.write(response.content)
        temp_file.close()
        
        logger.info(f"Successfully downloaded PDF to: {temp_file.name}")
        return temp_file.name
    
    except requests.Timeout:
        logger.error(f"Timeout downloading PDF from {url}")
        return None
    except requests.RequestException as e:
        logger.error(f"Failed to download PDF from {url}: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error downloading PDF: {e}")
        return None


def parse_pdf(filepath: str) -> str:
    """
    Extract text from a PDF file.
    
    Args:
        filepath: Path to the PDF file
    
    Returns:
        Extracted plain text (limited to MAX_PDF_TEXT_LENGTH characters)
        Returns empty string if parsing fails
    
    Behavior:
        - Extracts text page by page
        - Limits output to 8000 characters
        - Handles PermissionError and corrupt PDFs gracefully
    """
    logger.info(f"Parsing PDF: {filepath}")
    
    try:
        text_parts = []
        
        # Open and parse PDF
        with pdfplumber.open(filepath) as pdf:
            num_pages = len(pdf.pages)
            logger.info(f"PDF has {num_pages} pages")
            
            # Extract text from each page
            for page_num, page in enumerate(pdf.pages, 1):
                try:
                    text = page.extract_text()
                    if text:
                        text_parts.append(text)
                    logger.debug(f"Extracted text from page {page_num}")
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num}: {e}")
                    continue
        
        # Join text and limit length
        content = "\n".join(text_parts)
        content = content[:MAX_PDF_TEXT_LENGTH]
        
        logger.info(f"Successfully parsed PDF, extracted {len(content)} characters")
        return content
    
    except PermissionError:
        logger.error(f"Permission denied reading PDF: {filepath}")
        return ""
    except Exception as e:
        logger.error(f"Failed to parse PDF {filepath}: {e}")
        return ""


if __name__ == "__main__":
    # Test the PDF parser with a real ArXiv PDF
    print("=" * 70)
    print("Testing PDF Parser")
    print("=" * 70)
    
    test_pdf_url = "https://arxiv.org/pdf/1706.03762.pdf"  # Attention is All You Need
    print(f"\nDownloading and parsing PDF from: {test_pdf_url}")
    
    # Download the PDF
    pdf_path = download_pdf(test_pdf_url)
    
    if pdf_path:
        print(f"✅ PDF downloaded to: {pdf_path}")
        
        # Parse the PDF
        content = parse_pdf(pdf_path)
        
        if content:
            print(f"✅ Successfully parsed PDF, extracted {len(content)} characters:")
            print(f"\n{content[:500]}...")
        else:
            print("❌ Failed to parse PDF")
        
        # Clean up
        try:
            Path(pdf_path).unlink()
            print(f"\n✅ Temporary file cleaned up")
        except Exception as e:
            print(f"\n⚠️  Failed to clean up temporary file: {e}")
    else:
        print("❌ Failed to download PDF")
