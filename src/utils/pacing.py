"""
Pacing and word count utilities for the OneHourBook system.
"""
import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class WordCountReport:
    """Detailed word count analysis."""
    total_words: int
    sentences: int
    paragraphs: int
    avg_words_per_sentence: float
    avg_sentences_per_paragraph: float
    reading_time_minutes: float
    readability_score: float


def count_words(text: str) -> int:
    """Count words in text, excluding markdown formatting."""
    # Remove markdown formatting
    clean_text = remove_markdown_formatting(text)
    
    # Split on whitespace and count non-empty strings
    words = [word for word in clean_text.split() if word.strip()]
    return len(words)


def remove_markdown_formatting(text: str) -> str:
    """Remove markdown formatting to get clean text for word counting."""
    # Remove headers
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    
    # Remove bold/italic
    text = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', text)
    text = re.sub(r'_{1,3}([^_]+)_{1,3}', r'\1', text)
    
    # Remove links
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    
    # Remove code blocks and inline code
    text = re.sub(r'```[^`]*```', '', text, flags=re.DOTALL)
    text = re.sub(r'`[^`]+`', '', text)
    
    # Remove list markers
    text = re.sub(r'^\s*[-*+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\s*\d+\.\s+', '', text, flags=re.MULTILINE)
    
    # Remove blockquotes
    text = re.sub(r'^\s*>\s+', '', text, flags=re.MULTILINE)
    
    # Clean up extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()


def analyze_text(text: str, wpm: int = 230) -> WordCountReport:
    """Analyze text for detailed statistics."""
    clean_text = remove_markdown_formatting(text)
    
    word_count = count_words(clean_text)
    sentence_count = textstat.sentence_count(clean_text)
    paragraph_count = len([p for p in clean_text.split('\n\n') if p.strip()])
    
    avg_words_per_sentence = word_count / sentence_count if sentence_count > 0 else 0
    avg_sentences_per_paragraph = sentence_count / paragraph_count if paragraph_count > 0 else 0
    
    reading_time = word_count / wpm
    
    # Flesch reading ease score
    try:
        readability = textstat.flesch_reading_ease(clean_text)
    except:
        readability = 50.0  # Default moderate difficulty
    
    return WordCountReport(
        total_words=word_count,
        sentences=sentence_count,
        paragraphs=paragraph_count,
        avg_words_per_sentence=avg_words_per_sentence,
        avg_sentences_per_paragraph=avg_sentences_per_paragraph,
        reading_time_minutes=reading_time,
        readability_score=readability
    )


def calculate_chapter_budgets(
    chapters: List[str],
    total_target_words: int,
    page_weights: Optional[Dict[str, float]] = None,
    importance_weights: Optional[Dict[str, float]] = None
) -> Dict[str, int]:
    """
    Calculate word budget allocation for each chapter.
    
    Args:
        chapters: List of chapter names
        total_target_words: Total word budget
        page_weights: Weight by page count (chapter_name -> page_ratio)
        importance_weights: Weight by importance (chapter_name -> importance_ratio)
        
    Returns:
        Dictionary mapping chapter names to word budgets
    """
    if not chapters:
        return {}
    
    # Calculate weights
    weights = {}
    for chapter in chapters:
        page_weight = page_weights.get(chapter, 1.0) if page_weights else 1.0
        importance_weight = importance_weights.get(chapter, 1.0) if importance_weights else 1.0
        weights[chapter] = page_weight * importance_weight
    
    # Normalize weights
    total_weight = sum(weights.values())
    if total_weight == 0:
        total_weight = len(chapters)
        weights = {ch: 1.0 for ch in chapters}
    
    # Allocate budgets
    budgets = {}
    allocated_words = 0
    
    for i, chapter in enumerate(chapters):
        if i == len(chapters) - 1:
            # Last chapter gets remaining words
            budgets[chapter] = total_target_words - allocated_words
        else:
            budget = int((weights[chapter] / total_weight) * total_target_words)
            budgets[chapter] = budget
            allocated_words += budget
    
    logger.info(f"Allocated chapter budgets: {budgets}")
    return budgets


def rebalance_sections(
    section_word_counts: Dict[str, int],
    target_total: int,
    tolerance: int = 460,
    min_section_words: int = 100
) -> Dict[str, int]:
    """
    Rebalance section word counts to meet target.
    
    Args:
        section_word_counts: Current word counts per section
        target_total: Target total word count
        tolerance: Acceptable deviation from target
        min_section_words: Minimum words per section
        
    Returns:
        Adjusted word count targets per section
    """
    current_total = sum(section_word_counts.values())
    
    if abs(current_total - target_total) <= tolerance:
        logger.info(f"Word count {current_total} within tolerance of target {target_total}")
        return section_word_counts
    
    # Calculate scaling factor
    scaling_factor = target_total / current_total if current_total > 0 else 1.0
    
    adjusted_counts = {}
    adjusted_total = 0
    
    sections = list(section_word_counts.keys())
    for i, section in enumerate(sections):
        if i == len(sections) - 1:
            # Last section gets remaining words
            adjusted_counts[section] = max(target_total - adjusted_total, min_section_words)
        else:
            current_count = section_word_counts[section]
            adjusted_count = max(int(current_count * scaling_factor), min_section_words)
            adjusted_counts[section] = adjusted_count
            adjusted_total += adjusted_count
    
    logger.info(f"Rebalanced sections from {current_total} to {sum(adjusted_counts.values())} words")
    return adjusted_counts


def estimate_reading_time(text: str, wpm: int = 230) -> float:
    """Estimate reading time in minutes for given text."""
    word_count = count_words(text)
    return word_count / wpm


def validate_word_range(
    word_count: int,
    target_range: Tuple[int, int]
) -> Tuple[bool, str]:
    """
    Validate if word count is within target range.
    
    Returns:
        (is_valid, status_message)
    """
    min_words, max_words = target_range
    
    if word_count < min_words:
        deficit = min_words - word_count
        return False, f"Under target by {deficit} words ({deficit/230:.1f} minutes)"
    elif word_count > max_words:
        excess = word_count - max_words
        return False, f"Over target by {excess} words ({excess/230:.1f} minutes)"
    else:
        return True, "Within target range"


def get_section_priorities() -> Dict[str, float]:
    """Get default priority weights for different sections."""
    return {
        "overview": 0.8,
        "background": 0.7,
        "importance_and_reception": 0.6,
        "chapters": 6.0,  # Bulk of content
        "conclusion": 0.8,
        "rapid_review": 0.3,
        "quotations": 0.4,
        "key_learnings": 0.5,
        "key_arguments": 0.5,
        "key_criticisms": 0.3,
        "references": 0.2,
        "uncertainty_log": 0.1
    }


def compress_text_suggestions(text: str, target_reduction: int) -> List[str]:
    """
    Suggest ways to compress text to reduce word count.
    
    Returns:
        List of compression suggestions
    """
    current_words = count_words(text)
    reduction_percentage = (target_reduction / current_words) * 100
    
    suggestions = []
    
    if reduction_percentage <= 10:
        suggestions.extend([
            "Remove redundant adjectives and adverbs",
            "Combine short sentences",
            "Use active voice instead of passive",
            "Remove filler words and phrases"
        ])
    elif reduction_percentage <= 25:
        suggestions.extend([
            "Merge similar points and examples",
            "Remove less important supporting details",
            "Use bullet points instead of full sentences",
            "Eliminate repetitive explanations"
        ])
    else:
        suggestions.extend([
            "Focus on core arguments only",
            "Remove tangential examples",
            "Combine related sections",
            "Use summary format for minor points"
        ])
    
    return suggestions


def expand_text_suggestions(text: str, target_increase: int) -> List[str]:
    """
    Suggest ways to expand text to increase word count.
    
    Returns:
        List of expansion suggestions
    """
    current_words = count_words(text)
    increase_percentage = (target_increase / current_words) * 100
    
    suggestions = []
    
    if increase_percentage <= 15:
        suggestions.extend([
            "Add clarifying examples",
            "Expand on key concepts",
            "Include relevant context",
            "Add transitional sentences"
        ])
    elif increase_percentage <= 30:
        suggestions.extend([
            "Include additional supporting evidence",
            "Add comparative analysis",
            "Expand practical applications",
            "Include relevant historical context"
        ])
    else:
        suggestions.extend([
            "Add new subsections for complex topics",
            "Include case studies or examples",
            "Expand on implications and consequences",
            "Add detailed analysis of methods"
        ])
    
    return suggestions