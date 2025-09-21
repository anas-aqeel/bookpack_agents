"""
Tests for the OneHourBook system.
"""
import pytest
import asyncio
from src.utils.pacing import count_words, analyze_text, calculate_chapter_budgets
from src.utils.text_utils import extract_chapters_from_toc, is_public_domain_us
from src.schemas import BookMeta, ChapterInfo


def test_word_counting():
    """Test word counting with markdown formatting."""
    text = """
    # Chapter Title
    
    This is a **bold** text with *italic* and `code` formatting.
    
    - List item 1
    - List item 2
    
    > A blockquote
    
    ```python
    def hello():
        print("Hello world")
    ```
    
    Final paragraph with [link](http://example.com).
    """
    
    word_count = count_words(text)
    # Should count only the actual words, not markdown formatting
    assert 15 <= word_count <= 25  # Approximate range


def test_chapter_budget_allocation():
    """Test chapter budget allocation."""
    chapters = ["Chapter 1", "Chapter 2", "Chapter 3"]
    total_words = 1000
    
    budgets = calculate_chapter_budgets(chapters, total_words)
    
    assert len(budgets) == 3
    assert sum(budgets.values()) == total_words
    assert all(budget > 0 for budget in budgets.values())


def test_toc_extraction():
    """Test table of contents extraction."""
    toc_text = """
    Chapter 1: Introduction
    Chapter 2: The Problem
    Chapter 3: Solutions
    Chapter 4: Implementation
    Chapter 5: Conclusion
    """
    
    chapters = extract_chapters_from_toc(toc_text)
    
    assert len(chapters) == 5
    assert "Chapter 1: Introduction" in chapters


def test_public_domain_detection():
    """Test public domain detection logic."""
    assert is_public_domain_us(1920) == True  # Before 1929
    assert is_public_domain_us(1950) == False  # After 1929
    assert is_public_domain_us(None) == False  # Unknown year


def test_book_meta_properties():
    """Test BookMeta calculated properties."""
    book = BookMeta(
        title="Test Book",
        author="Test Author", 
        reading_speed_wpm=250
    )
    
    assert book.target_words == 15000  # 250 * 60
    assert book.word_range == (14500, 15000)  # 58-60 minutes
    assert book.book_slug == "test_author_test_book"


def test_text_analysis():
    """Test text analysis functionality."""
    text = "This is a sample text. It has multiple sentences. Let's see how it analyzes."
    
    analysis = analyze_text(text, wpm=200)
    
    assert analysis.total_words > 0
    assert analysis.sentences > 0
    assert analysis.reading_time_minutes > 0
    assert analysis.readability_score > 0


@pytest.mark.asyncio
async def test_agent_validation():
    """Test agent input validation."""
    from src.agents.base import BaseAgent
    from src.frameworks.grok_client import GrokClient
    
    # Mock client for testing
    class MockGrokClient:
        async def complete(self, **kwargs):
            return {"choices": [{"message": {"content": "Test response"}}]}
    
    # Mock agent for testing
    class TestAgent(BaseAgent):
        async def process(self, input_data):
            return {"test": "result"}
    
    agent = TestAgent(MockGrokClient(), {})
    
    # Test validation
    with pytest.raises(ValueError):
        agent.validate_input("not a dict", ["required_field"])
    
    with pytest.raises(ValueError):
        agent.validate_input({}, ["required_field"])
    
    # Should not raise
    agent.validate_input({"required_field": "value"}, ["required_field"])


if __name__ == "__main__":
    pytest.main([__file__])