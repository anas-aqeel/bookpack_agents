"""
Utility functions for the OneHourBook system.
"""
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
import logging

logger = logging.getLogger(__name__)


def estimate_publication_year(edition_string: str) -> Optional[int]:
    """Extract publication year from edition string."""
    if not edition_string:
        return None
    
    # Look for 4-digit years
    year_match = re.search(r'\b(19|20)\d{2}\b', edition_string)
    if year_match:
        return int(year_match.group())
    
    return None


def is_public_domain_us(publication_year: Optional[int]) -> bool:
    """Check if work is in US public domain (simplified rule)."""
    if not publication_year:
        return False
    return publication_year <= 1929


def sanitize_for_filename(text: str) -> str:
    """Sanitize text for safe filename usage."""
    # Remove unsafe characters
    safe_text = re.sub(r'[<>:"/\\|?*]', '_', text)
    # Remove extra whitespace
    safe_text = ' '.join(safe_text.split())
    # Limit length
    return safe_text[:100]


def format_number(number: int) -> str:
    """Format number with thousands separators."""
    return f"{number:,}"


def calculate_reading_time(word_count: int, wpm: int = 230) -> float:
    """Calculate reading time in minutes."""
    return word_count / wpm


async def process_in_batches(items: List, batch_size: int, processor_func, *args, **kwargs):
    """Process items in batches to avoid overwhelming APIs."""
    results = []
    
    for i in range(0, len(items), batch_size):
        batch = items[i:i + batch_size]
        batch_tasks = [processor_func(item, *args, **kwargs) for item in batch]
        
        try:
            batch_results = await asyncio.gather(*batch_tasks, return_exceptions=True)
            results.extend(batch_results)
            
            # Small delay between batches
            if i + batch_size < len(items):
                await asyncio.sleep(0.5)
                
        except Exception as e:
            logger.error(f"Batch processing failed: {e}")
            # Add None placeholders for failed batch
            results.extend([None] * len(batch))
    
    return results


def merge_dictionaries(*dicts: Dict[str, Any]) -> Dict[str, Any]:
    """Merge multiple dictionaries, with later ones taking precedence."""
    result = {}
    for d in dicts:
        if isinstance(d, dict):
            result.update(d)
    return result


def validate_word_count_range(word_count: int, target: int, tolerance_percent: float = 10.0) -> tuple[bool, str]:
    """Validate if word count is within acceptable range."""
    tolerance = int(target * tolerance_percent / 100)
    min_words = target - tolerance
    max_words = target + tolerance
    
    if word_count < min_words:
        deficit = min_words - word_count
        return False, f"Under target by {deficit} words"
    elif word_count > max_words:
        excess = word_count - max_words
        return False, f"Over target by {excess} words"
    else:
        return True, "Within target range"


def extract_chapters_from_toc(toc_text: str) -> List[str]:
    """Extract chapter titles from table of contents text."""
    if not toc_text:
        return []
    
    chapters = []
    lines = toc_text.split('\n')
    
    patterns = [
        r'^(?:Chapter|Ch\.?)\s*(\d+)[:.]\s*(.+)',  # "Chapter 1: Title"
        r'^(\d+)\.\s*(.+)',  # "1. Title"  
        r'^[-*]\s*(.+)',  # "- Title" or "* Title"
    ]
    
    for line in lines:
        line = line.strip()
        if not line or len(line) < 3:
            continue
            
        for pattern in patterns:
            match = re.match(pattern, line, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2:
                    # Pattern with chapter number
                    chapters.append(f"Chapter {match.group(1)}: {match.group(2)}")
                else:
                    # Pattern without explicit number
                    chapters.append(line)
                break
        else:
            # If no pattern matches but looks like a chapter, include it
            if len(line) < 100 and not line.lower().startswith(('table', 'contents', 'index')):
                chapters.append(line)
    
    return chapters[:25]  # Reasonable limit


def create_book_slug(title: str, author: str) -> str:
    """Create URL-safe slug for book."""
    # Combine title and author
    combined = f"{author}_{title}".lower()
    
    # Replace spaces and special chars with underscores
    slug = re.sub(r'[^\w\s-]', '', combined)
    slug = re.sub(r'[\s_-]+', '_', slug)
    
    # Remove leading/trailing underscores
    slug = slug.strip('_')
    
    # Limit length
    return slug[:50]


def chunk_list(items: List, chunk_size: int) -> List[List]:
    """Split list into chunks of specified size."""
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]


def safe_get(dictionary: Dict, key_path: str, default=None):
    """Safely get nested dictionary value using dot notation."""
    keys = key_path.split('.')
    value = dictionary
    
    try:
        for key in keys:
            value = value[key]
        return value
    except (KeyError, TypeError):
        return default


def format_duration(seconds: float) -> str:
    """Format duration in seconds to human readable string."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def compress_whitespace(text: str) -> str:
    """Compress multiple whitespace characters to single spaces."""
    return re.sub(r'\s+', ' ', text).strip()


def truncate_text(text: str, max_length: int, suffix: str = "...") -> str:
    """Truncate text to max length with suffix."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix