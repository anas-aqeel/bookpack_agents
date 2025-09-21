"""
SummarySwarmer Agent - Processes individual chapters in parallel.
"""
import asyncio
from typing import Dict, Any, List

from .base import BaseAgent
from schemas import ChapterInfo, ChapterSummary, BookMeta
from utils.pacing import count_words


class SummarySwarmerAgent(BaseAgent):
    """
    SummarySwarmer processes individual chapters to extract key details,
    arguments, learnings, and create detailed summaries within word budgets.
    
    This agent is designed to be executed in parallel for multiple chapters.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs, agent_name="SummarySwarmer")
    
    async def process(self, input_data: Any) -> ChapterSummary:
        """Main processing method - delegates to process_chapter."""
        return await self.process_chapter(input_data)
    
    async def process_chapter(self, input_data: Dict[str, Any]) -> ChapterSummary:
        """
        Process a single chapter to extract all required information.
        
        Args:
            input_data: Dictionary containing:
                - chapter_info: ChapterInfo object
                - book_meta: BookMeta object
                
        Returns:
            ChapterSummary with all extracted information
        """
        self.validate_input(input_data, ["chapter_info", "book_meta"])
        
        chapter_info = input_data["chapter_info"]
        book_meta = input_data["book_meta"]
        
        self.logger.info(f"Processing Chapter {chapter_info.number}: {chapter_info.title}")
        
        # Load prompt template
        system_prompt = self.load_prompt_template("chapter_worker")
        
        # Construct detailed prompt
        prompt = self._build_chapter_prompt(chapter_info, book_meta)
        
        try:
            # Generate structured response
            response = await self.generate_structured_completion(
                prompt=prompt,
                system_message=system_prompt,
                max_tokens=3000,  # Longer for detailed chapter analysis
                temperature=0.1
            )
            
            # Validate and adjust word count
            validated_response = await self._validate_and_adjust_response(
                response, chapter_info
            )
            
            # Create ChapterSummary object
            summary = ChapterSummary(
                chapter_info=chapter_info,
                key_details=validated_response.get("key_details", []),
                key_arguments=validated_response.get("key_arguments", []),
                key_learnings=validated_response.get("key_learnings", []),
                detailed_summary=validated_response.get("detailed_summary", ""),
                notable_concepts=validated_response.get("notable_concepts", []),
                citations=validated_response.get("citations", []),
                word_count=validated_response.get("word_count", 0)
            )
            
            self.logger.info(f"Chapter {chapter_info.number} processed: {summary.word_count} words")
            return summary
            
        except Exception as e:
            self.logger.error(f"Chapter {chapter_info.number} processing failed: {e}")
            # Return minimal fallback summary
            return self._create_fallback_summary(chapter_info)
    
    def _build_chapter_prompt(self, chapter_info: ChapterInfo, book_meta: BookMeta) -> str:
        """Build the prompt for chapter processing."""
        
        # Text availability context
        text_context = ""
        if book_meta.is_public_domain or book_meta.user_uploaded_text_paths:
            text_context = "Full text access available - analyze actual chapter content."
        else:
            text_context = "Limited to secondary sources - analyze based on reviews, summaries, and academic discussions."
        
        # Copyright compliance
        quote_policy = ""
        if book_meta.is_public_domain or book_meta.user_uploaded_text_paths:
            quote_policy = "Extended quotations allowed with proper attribution."
        else:
            quote_policy = "Brief excerpts only (≤25 words per quote)."
        
        prompt = f"""
Analyze Chapter {chapter_info.number}: "{chapter_info.title}" from "{book_meta.title}" by {book_meta.author}.

**Context:**
- {text_context}
- {quote_policy}
- Target word budget: {chapter_info.target_words} words (±10% acceptable)
- Importance weight: {chapter_info.importance_weight}

**Book Overview:**
"{book_meta.title}" by {book_meta.author} - a {book_meta.output_style} analysis focusing on the book's core contributions and practical applications.

**Chapter Context:**
Chapter {chapter_info.number} of the book. This chapter should be analyzed within the broader context of the book's thesis and argument structure.

**Required Analysis:**
1. **Key Details** (5-8 factual points): Specific data, findings, historical context
2. **Key Arguments** (3-6 points): Claims + evidence + reasoning, include limitations
3. **Key Learnings** (3-5 points): Actionable insights and takeaways for readers
4. **Detailed Summary** (bulk of word budget): Multi-paragraph comprehensive analysis
5. **Notable Concepts**: Frameworks, models, terminology introduced
6. **Citations**: Sources for major claims

**Word Budget Allocation:**
- Key Details: ~{int(chapter_info.target_words * 0.15)} words
- Key Arguments: ~{int(chapter_info.target_words * 0.20)} words  
- Key Learnings: ~{int(chapter_info.target_words * 0.15)} words
- Detailed Summary: ~{int(chapter_info.target_words * 0.45)} words
- Notable Concepts: ~{int(chapter_info.target_words * 0.05)} words

Provide response in the exact JSON structure specified in the system prompt.
Focus on density and value - every word must contribute to understanding.
        """
        
        return prompt
    
    async def _validate_and_adjust_response(
        self, 
        response: Dict[str, Any], 
        chapter_info: ChapterInfo
    ) -> Dict[str, Any]:
        """Validate response and adjust if word count is off target."""
        
        # Calculate total word count
        total_words = 0
        total_words += sum(len(detail.split()) for detail in response.get("key_details", []))
        total_words += sum(len(arg.split()) for arg in response.get("key_arguments", []))
        total_words += sum(len(learning.split()) for learning in response.get("key_learnings", []))
        total_words += len(response.get("detailed_summary", "").split())
        total_words += sum(len(concept.split()) for concept in response.get("notable_concepts", []))
        
        response["word_count"] = total_words
        
        # Check if within acceptable range (±10%)
        target = chapter_info.target_words
        tolerance = int(target * 0.1)
        min_words = target - tolerance
        max_words = target + tolerance
        
        if min_words <= total_words <= max_words:
            self.logger.debug(f"Word count {total_words} within target range {min_words}-{max_words}")
            return response
        
        # If significantly off target, attempt adjustment
        if total_words < min_words:
            self.logger.warning(f"Word count {total_words} below target {target}, expanding content")
            response = await self._expand_content(response, target - total_words)
        elif total_words > max_words:
            self.logger.warning(f"Word count {total_words} above target {target}, compressing content")
            response = await self._compress_content(response, total_words - target)
        
        # Recalculate word count
        total_words = 0
        total_words += sum(len(detail.split()) for detail in response.get("key_details", []))
        total_words += sum(len(arg.split()) for arg in response.get("key_arguments", []))
        total_words += sum(len(learning.split()) for learning in response.get("key_learnings", []))
        total_words += len(response.get("detailed_summary", "").split())
        total_words += sum(len(concept.split()) for concept in response.get("notable_concepts", []))
        
        response["word_count"] = total_words
        return response
    
    async def _expand_content(self, response: Dict[str, Any], target_increase: int) -> Dict[str, Any]:
        """Expand content to increase word count."""
        
        if target_increase > 200:
            # Major expansion needed - focus on detailed summary
            expansion_prompt = f"""
Expand this detailed summary by approximately {target_increase} words while maintaining quality:

Current summary: {response.get('detailed_summary', '')}

Add:
- More specific examples and illustrations
- Deeper analysis of implications
- Additional context or background
- Clarifying explanations of complex concepts

Maintain the same structure and flow. Focus on value-added content, not filler.
            """
            
            try:
                expanded_summary = await self.generate_completion(
                    prompt=expansion_prompt,
                    max_tokens=2000,
                    temperature=0.1
                )
                response["detailed_summary"] = expanded_summary
            except Exception as e:
                self.logger.error(f"Content expansion failed: {e}")
        
        return response
    
    async def _compress_content(self, response: Dict[str, Any], target_reduction: int) -> Dict[str, Any]:
        """Compress content to reduce word count."""
        
        if target_reduction > 100:
            # Significant compression needed
            compression_prompt = f"""
Compress this detailed summary by approximately {target_reduction} words while preserving key information:

Current summary: {response.get('detailed_summary', '')}

Techniques:
- Remove redundant phrases and explanations
- Combine similar points
- Use more concise language
- Focus on core arguments and findings

Maintain all essential information and logical flow.
            """
            
            try:
                compressed_summary = await self.generate_completion(
                    prompt=compression_prompt,
                    max_tokens=1500,
                    temperature=0.1
                )
                response["detailed_summary"] = compressed_summary
            except Exception as e:
                self.logger.error(f"Content compression failed: {e}")
        
        return response
    
    def _create_fallback_summary(self, chapter_info: ChapterInfo) -> ChapterSummary:
        """Create minimal fallback summary when processing fails."""
        return ChapterSummary(
            chapter_info=chapter_info,
            key_details=[f"Analysis of {chapter_info.title} was not available"],
            key_arguments=[f"Chapter {chapter_info.number} content could not be processed"],
            key_learnings=["Content processing failed - manual review needed"],
            detailed_summary=f"Chapter {chapter_info.number}: {chapter_info.title} - Content analysis failed due to processing error. Manual review required for complete analysis.",
            notable_concepts=[],
            citations=[],
            word_count=50  # Minimal word count
        )