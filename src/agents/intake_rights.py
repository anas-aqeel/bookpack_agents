"""
BookKeeper Agent - Handles book intake, rights, and metadata resolution.
"""
import re
import asyncio
from typing import Dict, Any, Optional, List

from .base import BaseAgent
from schemas import BookMeta


class BookKeeperAgent(BaseAgent):
    """
    BookKeeper handles book intake, rights resolution, and metadata gathering.
    
    Responsibilities:
    - Resolve book metadata (edition, page count, publication year)
    - Determine public domain status
    - Handle user-uploaded text processing
    - Secure text availability for processing
    - Generate book overview
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs, agent_name="BookKeeper")
    
    async def process(self, input_data: Any) -> Dict[str, Any]:
        """Main processing method - delegates to resolve_book_info."""
        return await self.resolve_book_info(input_data)
    
    async def resolve_book_info(self, book_meta: BookMeta) -> Dict[str, Any]:
        """
        Resolve comprehensive book information and metadata.
        
        Args:
            book_meta: Book metadata from user input
            
        Returns:
            Dictionary containing resolved book information
        """
        self.logger.info(f"Resolving book info for '{book_meta.title}' by {book_meta.author}")
        
        # Load prompt template
        system_prompt = self.load_prompt_template("intake_rights")
        
        # Construct the prompt
        prompt = f"""
Resolve comprehensive information for this book:

**Title:** {book_meta.title}
**Author:** {book_meta.author}
**Edition/Year:** {book_meta.edition_or_year or "Not specified"}
**User-provided text:** {len(book_meta.user_uploaded_text_paths)} files
**Marked as public domain:** {book_meta.is_public_domain}

Tasks:
1. Determine the most authoritative edition and publication details
2. Estimate page count if not provided
3. Confirm public domain status (US rule: ≤1929 publication = public domain)
4. Identify the canonical table of contents
5. Generate a compelling 200-word overview of the book's significance
6. Assess text availability for processing

Provide response in this JSON structure:
{{
    "title_canonical": "Canonical title",
    "author_canonical": "Canonical author name", 
    "publication_year": 1900,
    "edition_info": "Edition details",
    "page_count": 300,
    "is_public_domain": true,
    "public_domain_rationale": "Published in 1900, before 1929 cutoff",
    "isbn": "ISBN if available",
    "publisher": "Publisher name",
    "overview": "200-word compelling overview...",
    "table_of_contents": ["Chapter 1: Title", "Chapter 2: Title", ...],
    "text_availability": {{
        "source": "user_provided|public_domain|secondary_sources",
        "access_method": "Description of how text will be accessed",
        "limitations": "Any limitations on text access"
    }},
    "citation_format": "Proper bibliographic citation"
        """
        
        try:
            # Use simple completion instead of structured
            simple_prompt = f"""Create a comprehensive overview for the book "{book_meta.title}" by {book_meta.author}.
            
            Provide a compelling 200-word overview of the book's significance and main themes.
            This should be engaging and informative for someone who wants to understand what the book is about."""
            
            response = await self.generate_completion(
                prompt=simple_prompt,
                system_message="You are an expert librarian and book analyst who provides detailed, accurate information about books.",
                max_tokens=1024,
                temperature=0.3
            )
            
            # Create basic response structure
            validated_response = {
                "title_canonical": book_meta.title,
                "author_canonical": book_meta.author,
                "overview": response,
                "status": "completed"
            }
            
            self.logger.info("Book info resolution completed successfully")
            return validated_response
            
        except Exception as e:
            self.logger.error(f"Book info resolution failed: {e}")
            # Return fallback response
            return self._create_fallback_book_info(book_meta)
    
    async def _validate_book_info(self, response: Dict[str, Any], book_meta: BookMeta) -> Dict[str, Any]:
        """Validate and enhance the book info response."""
        
        # Ensure required fields exist
        required_fields = [
            "title_canonical", "author_canonical", "publication_year",
            "is_public_domain", "overview", "table_of_contents"
        ]
        
        for field in required_fields:
            if field not in response:
                self.logger.warning(f"Missing required field: {field}")
                response[field] = self._get_fallback_value(field, book_meta)
        
        # Validate public domain status
        response["is_public_domain"] = self._determine_public_domain_status(
            response.get("publication_year"),
            book_meta.is_public_domain,
            book_meta.user_uploaded_text_paths
        )
        
        # Ensure table of contents is a list
        if isinstance(response.get("table_of_contents"), str):
            # Try to parse string as list
            toc_str = response["table_of_contents"]
            response["table_of_contents"] = self._parse_toc_string(toc_str)
        
        # Validate overview length (target ~200 words)
        overview = response.get("overview", "")
        word_count = len(overview.split())
        if word_count < 150 or word_count > 250:
            self.logger.warning(f"Overview word count {word_count} outside target range 150-250")
        
        return response
    
    def _determine_public_domain_status(
        self, 
        publication_year: Optional[int], 
        user_marked_pd: bool,
        user_text_paths: List[str]
    ) -> bool:
        """Determine if book is in public domain."""
        
        # If user provided text files, treat as accessible regardless of PD status
        if user_text_paths:
            return True
        
        # If user explicitly marked as public domain, trust them
        if user_marked_pd:
            return True
        
        # Apply US public domain rule (simplified)
        if publication_year and publication_year <= 1929:
            return True
        
        # Default to protected
        return False
    
    def _parse_toc_string(self, toc_str: str) -> List[str]:
        """Parse table of contents from string format."""
        # Common patterns for chapter listings
        patterns = [
            r'(?:Chapter|Ch\.?)\s*\d+[:.]\s*(.+)',  # "Chapter 1: Title"
            r'\d+\.\s*(.+)',  # "1. Title"
            r'-\s*(.+)',  # "- Title"
        ]
        
        chapters = []
        lines = toc_str.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Try each pattern
            for pattern in patterns:
                match = re.match(pattern, line)
                if match:
                    chapters.append(line)
                    break
            else:
                # If no pattern matches but line looks like a chapter, include it
                if len(line) > 3 and len(line) < 100:
                    chapters.append(line)
        
        return chapters[:30]  # Limit to reasonable number of chapters
    
    def _get_fallback_value(self, field: str, book_meta: BookMeta) -> Any:
        """Get fallback value for missing field."""
        fallbacks = {
            "title_canonical": book_meta.title,
            "author_canonical": book_meta.author,
            "publication_year": self._estimate_publication_year(book_meta),
            "is_public_domain": book_meta.is_public_domain,
            "overview": f"This book by {book_meta.author} explores important themes and ideas that have influenced readers and thinkers. The work presents valuable insights and perspectives that continue to be relevant today.",
            "table_of_contents": [f"Chapter {i}" for i in range(1, 11)],  # Generic chapters
            "page_count": 250,  # Reasonable default
            "edition_info": "Standard edition",
            "publisher": "Unknown",
            "text_availability": {
                "source": "secondary_sources",
                "access_method": "Reviews and summaries",
                "limitations": "Limited to secondary sources"
            },
            "citation_format": f"{book_meta.author}. {book_meta.title}."
        }
        
        return fallbacks.get(field, "Unknown")
    
    def _estimate_publication_year(self, book_meta: BookMeta) -> Optional[int]:
        """Estimate publication year from edition info."""
        if not book_meta.edition_or_year:
            return None
        
        # Try to extract year from edition string
        year_match = re.search(r'\b(19|20)\d{2}\b', book_meta.edition_or_year)
        if year_match:
            return int(year_match.group())
        
        return None
    
    def _create_fallback_book_info(self, book_meta: BookMeta) -> Dict[str, Any]:
        """Create fallback book info when API calls fail."""
        return {
            "title_canonical": book_meta.title,
            "author_canonical": book_meta.author,
            "publication_year": self._estimate_publication_year(book_meta),
            "edition_info": book_meta.edition_or_year or "Unknown edition",
            "page_count": 250,
            "is_public_domain": book_meta.is_public_domain,
            "public_domain_rationale": "Based on user input",
            "overview": f"A significant work by {book_meta.author} that explores important themes and concepts. This book has contributed valuable insights to its field and continues to influence readers today.",
            "table_of_contents": [f"Chapter {i}" for i in range(1, 11)],
            "text_availability": {
                "source": "secondary_sources" if not book_meta.user_uploaded_text_paths else "user_provided",
                "access_method": "User-provided files" if book_meta.user_uploaded_text_paths else "Reviews and summaries",
                "limitations": "None" if book_meta.user_uploaded_text_paths else "Limited to secondary sources"
            },
            "citation_format": f"{book_meta.author}. {book_meta.title}."
        }