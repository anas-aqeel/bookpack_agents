"""
Data schemas for the OneHourBook system.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, validator


class BookMeta(BaseModel):
    """Metadata about the book being processed."""
    title: str
    author: str
    edition_or_year: Optional[str] = None
    pages: Optional[int] = None
    is_public_domain: bool = False
    user_uploaded_text_paths: List[str] = []
    reading_speed_wpm: int = 230
    research_scope: Literal["tight", "normal", "broad"] = "normal"
    output_style: Literal["concise-dense", "balanced", "expansive-narrative"] = "balanced"
    chapters_override: Optional[List[str]] = None
    
    @property
    def target_words(self) -> int:
        """Calculate target word count for 60-minute read."""
        return self.reading_speed_wpm * 60
    
    @property 
    def word_range(self) -> tuple[int, int]:
        """Acceptable word range for 58-60 minutes."""
        min_words = self.reading_speed_wpm * 58
        max_words = self.reading_speed_wpm * 60
        return (min_words, max_words)
    
    @property
    def book_slug(self) -> str:
        """Generate URL-safe slug for output directory."""
        safe_title = "".join(c if c.isalnum() else "_" for c in self.title.lower())
        safe_author = "".join(c if c.isalnum() else "_" for c in self.author.lower())
        return f"{safe_author}_{safe_title}"


class ChapterInfo(BaseModel):
    """Information about a single chapter."""
    number: int
    title: str
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    target_words: int
    importance_weight: float = 1.0


class ChapterSummary(BaseModel):
    """Complete analysis of a single chapter."""
    chapter_info: ChapterInfo
    key_details: List[str]
    key_arguments: List[str] 
    key_learnings: List[str]
    detailed_summary: str
    notable_concepts: List[str] = []
    citations: List[str] = []
    word_count: int = 0


class QuoteItem(BaseModel):
    """A quote or excerpt from the book."""
    text: str
    page_reference: Optional[str] = None
    location_reference: Optional[str] = None  
    context: str
    importance_rationale: str
    word_count: int = Field(default_factory=lambda: 0)
    is_compliant: bool = True  # Copyright compliance
    
    @validator('word_count', always=True)
    def set_word_count(cls, v, values):
        if 'text' in values:
            return len(values['text'].split())
        return v


class InsightItem(BaseModel):
    """A key insight synthesized across chapters."""
    title: str
    description: str
    supporting_chapters: List[int]
    framework_or_model: Optional[str] = None
    practical_application: Optional[str] = None


class ArgumentItem(BaseModel):
    """A key argument from the book."""
    title: str
    description: str
    evidence: List[str]
    assumptions: List[str] = []
    counterarguments: List[str] = []
    chapters: List[int] = []


class CriticismItem(BaseModel):
    """A criticism or limitation of the book."""
    title: str
    description: str
    source: str  # Citation to critic or review
    type: Literal["methodological", "theoretical", "practical", "ethical"] = "theoretical"


class CitationItem(BaseModel):
    """A citation reference."""
    source: str
    url: Optional[str] = None
    access_date: Optional[datetime] = None
    page_reference: Optional[str] = None
    claim_supported: str


class UncertaintyItem(BaseModel):
    """An item flagged as uncertain or unverified."""
    claim: str
    reason: str
    confidence_level: Literal["low", "medium", "high"] = "medium"
    section: str


class PacingReport(BaseModel):
    """Report on word counts and timing."""
    total_words: int
    estimated_minutes: float
    target_words: int
    word_range: tuple[int, int]
    is_within_range: bool
    section_word_counts: Dict[str, int]
    chapter_word_counts: Dict[str, int]
    
    @validator('estimated_minutes', always=True)
    def calculate_minutes(cls, v, values):
        if 'total_words' in values:
            # Assume 230 WPM default, but this should be passed from BookMeta
            return values['total_words'] / 230
        return v


class CoverageReport(BaseModel):
    """Report on content coverage completeness."""
    chapters_expected: int
    chapters_processed: int
    missing_chapters: List[int] = []
    required_sections: List[str]
    completed_sections: List[str]
    missing_sections: List[str] = []
    coverage_percentage: float
    
    @validator('coverage_percentage', always=True)  
    def calculate_coverage(cls, v, values):
        if 'chapters_expected' in values and 'chapters_processed' in values:
            chapter_coverage = values['chapters_processed'] / values['chapters_expected'] if values['chapters_expected'] > 0 else 0
            section_coverage = len(values.get('completed_sections', [])) / len(values.get('required_sections', [])) if values.get('required_sections') else 0
            return (chapter_coverage + section_coverage) / 2 * 100
        return v


class OneHourBookOutput(BaseModel):
    """Complete output structure for the one-hour book."""
    meta: BookMeta
    overview: str
    background: str
    importance_and_reception: str
    chapter_summaries: List[ChapterSummary]
    conclusion: str
    rapid_review: str
    quotations: List[QuoteItem] 
    key_learnings: List[InsightItem]
    key_arguments: List[ArgumentItem]
    key_criticisms: List[CriticismItem]
    references: List[CitationItem]
    uncertainty_log: List[UncertaintyItem]
    pacing_report: PacingReport
    coverage_report: CoverageReport
    generation_timestamp: datetime = Field(default_factory=datetime.now)