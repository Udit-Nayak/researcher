"""
Web scraper for extracting text content from URLs.
Uses requests and BeautifulSoup to parse HTML and extract content.
"""

import logging
import sys
from pathlib import Path
from typing import Optional
import requests
from bs4 import BeautifulSoup

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Realistic User-Agent header
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

# Maximum characters to extract from a page
MAX_TEXT_LENGTH = 6000


def scrape_url(url: str, timeout: int = 10) -> str:
    """
    Scrape text content from a URL.
    
    Args:
        url: The URL to scrape
        timeout: Request timeout in seconds (default: 10)
    
    Returns:
        Extracted plain text content (up to MAX_TEXT_LENGTH characters)
        Returns empty string if scraping fails
    
    Behavior:
        - Extracts only <p> and <h> tags
        - Strips scripts, styles, nav, footer elements
        - Limits output to 6000 characters
        - Returns empty string on timeout or error
    """
    logger.info(f"Scraping URL: {url}")
    
    try:
        # Make request with timeout and user-agent
        headers = {"User-Agent": USER_AGENT}
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Remove nav and footer
        for element in soup(["nav", "footer"]):
            element.decompose()
        
        # Extract text from paragraphs and headers
        text_parts = []
        for tag in soup.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6"]):
            text = tag.get_text(strip=True)
            if text:
                text_parts.append(text)
        
        # Join and limit length
        content = "\n".join(text_parts)
        content = content[:MAX_TEXT_LENGTH]
        
        logger.info(f"Successfully scraped {len(content)} characters from {url}")
        return content
    
    except requests.Timeout:
        logger.warning(f"Timeout ({timeout}s) while scraping {url}")
        return ""
    except requests.RequestException as e:
        logger.warning(f"HTTP error while scraping {url}: {e}")
        return ""
    except Exception as e:
        logger.error(f"Unexpected error scraping {url}: {e}")
        return ""


if __name__ == "__main__":
    # Test the web scraper with a real ArXiv abstract page
    print("=" * 70)
    print("Testing Web Scraper")
    print("=" * 70)
    
    test_url = "https://arxiv.org/abs/1706.03762"  # Attention is All You Need
    print(f"\nScraping URL: {test_url}")
    
    content = scrape_url(test_url)
    
    if content:
        print(f"\n✅ Successfully scraped {len(content)} characters:")
        print(f"\n{content[:500]}...")
    else:
        print("\n❌ Failed to scrape URL")
