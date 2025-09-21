"""
ChronosReader - Master Orchestrator for the OneHourBook system.
"""
import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

try:
    from schemas import (
        BookMeta, ChapterInfo, OneHourBookOutput, 
        PacingReport, CoverageReport, UncertaintyItem
    )
    from utils.io import load_prompt_template, create_output_directory
    from utils.pacing import calculate_chapter_budgets, analyze_text, validate_word_range
    from frameworks.groq_client import GroqClient
except ImportError:
    # If run as module (python -m src.main)
    from .schemas import (
        BookMeta, ChapterInfo, OneHourBookOutput, 
        PacingReport, CoverageReport, UncertaintyItem
    )
    from .utils.io import load_prompt_template, create_output_directory
    from .utils.pacing import calculate_chapter_budgets, analyze_text, validate_word_range
    from .frameworks.groq_client import GroqClient

try:
    from agents.base import BaseAgent
    # Import all agents
    from agents.intake_rights import BookKeeperAgent
    from agents.author_context import AuthorContextAgent
    from agents.chapter_map import ChapterMapAgent
    from agents.chapter_worker import SummarySwarmerAgent
    from agents.quotes_extractor import QuotesExtractorAgent
    from agents.insights_synthesizer import InsightsSynthesizerAgent
    from agents.arguments_agent import ArgumentsAgentAgent
    from agents.conclusion_agent import ConclusionAgentAgent
    from agents.rapid_review_agent import RapidReviewAgentAgent
    from agents.testimonials_agent import TestimonialsAgentAgent
    from agents.validator_agent import ValidatorAgentAgent
    from agents.pacer_agent import PacerAgentAgent
    from agents.formatter_exporter import FormatterExporterAgent
    from agents.qa_gatekeeper import QaGatekeeperAgent
except ImportError:
    # If run as module
    from .agents.base import BaseAgent
    # Import all agents
    from .agents.intake_rights import BookKeeperAgent
    from .agents.author_context import AuthorContextAgent
    from .agents.chapter_map import ChapterMapAgent
    from .agents.chapter_worker import SummarySwarmerAgent
    from .agents.quotes_extractor import QuotesExtractorAgent
    from .agents.insights_synthesizer import InsightsSynthesizerAgent
    from .agents.arguments_agent import ArgumentsAgentAgent
    from .agents.conclusion_agent import ConclusionAgentAgent
    from .agents.rapid_review_agent import RapidReviewAgentAgent
    from .agents.testimonials_agent import TestimonialsAgentAgent
    from .agents.validator_agent import ValidatorAgentAgent
    from .agents.pacer_agent import PacerAgentAgent
    from .agents.formatter_exporter import FormatterExporterAgent
    from .agents.qa_gatekeeper import QaGatekeeperAgent

logger = logging.getLogger(__name__)


class ChronosReader:
    """
    Master Orchestrator for the OneHourBook system.
    
    Coordinates 14 specialized agents to create precisely timed 58-60 minute
    reading equivalents of books while maintaining essential value.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        
        # Get model from config with fallback
        model_name = config.get("llm", {}).get("model", "llama-3.3-70b-versatile")
        
        self.groq_client = GroqClient(
            model=model_name,
            rate_limiter=None  # Will be configured based on config
        )
        
        # Initialize all agents
        self.agents = self._initialize_agents()
        
        # Orchestration state
        self.current_book: Optional[BookMeta] = None
        self.execution_log: List[Dict] = []
        self.uncertainty_log: List[UncertaintyItem] = []
    
    def _initialize_agents(self) -> Dict[str, BaseAgent]:
        """Initialize all specialized agents."""
        base_kwargs = {
            "groq_client": self.groq_client,
            "config": self.config
        }
        
        agents = {
            "book_keeper": BookKeeperAgent(**base_kwargs),
            "context_weaver": AuthorContextAgent(**base_kwargs),
            "map_maker": ChapterMapAgent(**base_kwargs),
            "summary_swarmer": SummarySwarmerAgent(**base_kwargs),
            "quote_guardian": QuotesExtractorAgent(**base_kwargs),
            "insight_fusion": InsightsSynthesizerAgent(**base_kwargs),
            "argument_analyzer": ArgumentsAgentAgent(**base_kwargs),
            "conclusion_sprinter": ConclusionAgentAgent(**base_kwargs),
            "flash_reviewer": RapidReviewAgentAgent(**base_kwargs),
            "reception_radar": TestimonialsAgentAgent(**base_kwargs),
            "fact_checker": ValidatorAgentAgent(**base_kwargs),
            "pace_master": PacerAgentAgent(**base_kwargs),
            "format_forge": FormatterExporterAgent(**base_kwargs),
            "quality_gate": QaGatekeeperAgent(**base_kwargs)
        }
        
        logger.info(f"Initialized {len(agents)} agents: {list(agents.keys())}")
        return agents
    
    async def process_book(self, book_meta: BookMeta) -> OneHourBookOutput:
        """
        Main orchestration method to process a book into a one-hour read.
        
        Args:
            book_meta: Book metadata and processing preferences
            
        Returns:
            Complete OneHourBookOutput with all sections and reports
        """
        self.current_book = book_meta
        self.execution_log = []
        self.uncertainty_log = []
        
        logger.info(f"Starting orchestration for '{book_meta.title}' by {book_meta.author}")
        
        try:
            # Phase 1: Book Intake & Rights Resolution
            logger.info("Phase 1: Book intake & rights resolution")
            book_info = await self._execute_agent("book_keeper", "resolve_book_info", book_meta)
            logger.info(f"🔍 DEBUG - BookKeeper returned: {book_info}")
            logger.info(f"🔍 DEBUG - BookKeeper keys: {list(book_info.keys()) if isinstance(book_info, dict) else 'Not a dict'}")
            
            # Phase 2: Author & Context Analysis  
            logger.info("Phase 2: Author & context analysis")
            context_tasks = [
                self._execute_agent("context_weaver", "analyze_author_context", book_meta),
                self._execute_agent("reception_radar", "gather_reception_info", book_meta)
            ]
            author_context, reception_info = await asyncio.gather(*context_tasks)
            logger.info(f"🔍 DEBUG - AuthorContext returned: {author_context}")
            logger.info(f"🔍 DEBUG - AuthorContext keys: {list(author_context.keys()) if isinstance(author_context, dict) else 'Not a dict'}")
            logger.info(f"🔍 DEBUG - ReceptionInfo returned: {reception_info}")
            
            # Phase 3: Chapter Mapping & Budget Allocation
            logger.info("Phase 3: Chapter mapping & budget allocation")
            chapter_map = await self._execute_agent("map_maker", "create_chapter_map", {
                "book_meta": book_meta,
                "book_info": book_info
            })
            
            # Phase 4: Parallel Chapter Processing (key bottleneck)
            logger.info("Phase 4: Parallel chapter processing")
            chapter_summaries = await self._process_chapters_parallel(chapter_map, book_meta)
            
            # Phase 5: Cross-Chapter Synthesis
            logger.info("Phase 5: Cross-chapter synthesis")
            synthesis_tasks = [
                self._execute_agent("quote_guardian", "extract_quotes", {
                    "book_meta": book_meta,
                    "chapter_summaries": chapter_summaries
                }),
                self._execute_agent("insight_fusion", "synthesize_insights", {
                    "chapter_summaries": chapter_summaries
                }),
                self._execute_agent("argument_analyzer", "analyze_arguments", {
                    "chapter_summaries": chapter_summaries
                })
            ]
            quotes, insights, arguments = await asyncio.gather(*synthesis_tasks)
            
            # Phase 6: Conclusions & Reviews
            logger.info("Phase 6: Conclusions & reviews")
            conclusion_tasks = [
                self._execute_agent("conclusion_sprinter", "create_conclusion", {
                    "chapter_summaries": chapter_summaries,
                    "insights": insights,
                    "arguments": arguments
                }),
                self._execute_agent("flash_reviewer", "create_rapid_review", {
                    "chapter_summaries": chapter_summaries
                })
            ]
            conclusion, rapid_review = await asyncio.gather(*conclusion_tasks)
            
            # Phase 7: Validation & Fact Checking
            logger.info("Phase 7: Validation & fact checking")
            validation_result = await self._execute_agent("fact_checker", "validate_content", {
                "book_meta": book_meta,
                "author_context": author_context,
                "chapter_summaries": chapter_summaries,
                "quotes": quotes,
                "insights": insights,
                "arguments": arguments
            })
            
            # Phase 8: Assemble First Draft
            logger.info("Phase 8: Assembling first draft")
            
            # Debug what we're about to assemble
            overview_data = book_info.get("overview", book_info.get("status", "No overview available"))
            background_data = author_context.get("context_analysis", author_context.get("background", "No author context available"))
            # Remove debug logging that causes unicode errors
            print(f"[DEBUG] Overview length: {len(overview_data)} chars")
            print(f"[DEBUG] Background length: {len(background_data)} chars")
            
            draft_output = OneHourBookOutput(
                meta=book_meta,
                overview=overview_data,
                background=background_data,
                importance_and_reception=reception_info.get("importance", reception_info.get("status", "No reception info available")),
                chapter_summaries=chapter_summaries,
                conclusion=conclusion,
                rapid_review=rapid_review,
                quotations=quotes,
                key_learnings=insights,
                key_arguments=arguments,
                key_criticisms=validation_result.get("criticisms", []),
                references=validation_result.get("references", []),
                uncertainty_log=self.uncertainty_log,
                pacing_report=PacingReport(total_words=0, estimated_minutes=0, target_words=book_meta.target_words, word_range=book_meta.word_range, is_within_range=False, section_word_counts={}, chapter_word_counts={}),
                coverage_report=CoverageReport(chapters_expected=len(chapter_map), chapters_processed=len(chapter_summaries), required_sections=[], completed_sections=[], coverage_percentage=0)
            )
            
            # Phase 9: Pacing Control & Rebalancing
            logger.info("Phase 9: Pacing control & rebalancing")
            pacing_result = await self._execute_agent("pace_master", "control_pacing", draft_output)
            
            # Phase 10: Final QA
            logger.info("Phase 10: Final QA validation")
            qa_result = await self._execute_agent("quality_gate", "final_qa", draft_output)
            
            if not qa_result.get("passed", False):
                logger.warning(f"QA failed: {qa_result.get('issues', [])}")
                # Log issues but continue - we'll still deliver best effort
            
            logger.info("Orchestration completed successfully")
            return draft_output
            
        except Exception as e:
            logger.error(f"Orchestration failed: {e}")
            # Add to uncertainty log
            self.uncertainty_log.append(UncertaintyItem(
                claim=f"Orchestration failed: {str(e)}",
                reason="System error during processing",
                confidence_level="low",
                section="orchestration"
            ))
            raise
    
    async def _process_chapters_parallel(
        self, 
        chapter_map: List[ChapterInfo], 
        book_meta: BookMeta
    ) -> List:
        """Process all chapters in parallel using SummarySwarmer."""
        if not chapter_map:
            logger.warning("No chapters found in chapter map")
            return []
        
        # Create tasks for parallel processing
        tasks = []
        for chapter_info in chapter_map:
            task = self._execute_agent("summary_swarmer", "process_chapter", {
                "chapter_info": chapter_info,
                "book_meta": book_meta
            })
            tasks.append(task)
        
        logger.info(f"Processing {len(tasks)} chapters in parallel")
        
        # Execute all chapter processing in parallel
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Handle any exceptions
            successful_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Chapter {i+1} processing failed: {result}")
                    self.uncertainty_log.append(UncertaintyItem(
                        claim=f"Chapter {i+1} processing failed",
                        reason=str(result),
                        confidence_level="low",
                        section=f"chapter_{i+1}"
                    ))
                else:
                    successful_results.append(result)
            
            logger.info(f"Successfully processed {len(successful_results)}/{len(chapter_map)} chapters")
            return successful_results
            
        except Exception as e:
            logger.error(f"Parallel chapter processing failed: {e}")
            raise
    
    async def _execute_agent(
        self, 
        agent_name: str, 
        method_name: str, 
        input_data: Any
    ) -> Any:
        """
        Execute a specific agent method with error handling and logging.
        
        Args:
            agent_name: Name of the agent to execute
            method_name: Method name to call on the agent
            input_data: Input data for the method
            
        Returns:
            Agent execution result
        """
        start_time = asyncio.get_event_loop().time()
        
        try:
            agent = self.agents[agent_name]
            method = getattr(agent, method_name)
            
            logger.debug(f"Executing {agent_name}.{method_name}")
            result = await method(input_data)
            
            execution_time = asyncio.get_event_loop().time() - start_time
            self.execution_log.append({
                "agent": agent_name,
                "method": method_name,
                "execution_time": execution_time,
                "success": True
            })
            
            logger.debug(f"Completed {agent_name}.{method_name} in {execution_time:.2f}s")
            return result
            
        except Exception as e:
            execution_time = asyncio.get_event_loop().time() - start_time
            error_msg = f"Agent {agent_name}.{method_name} failed: {e}"
            
            logger.error(error_msg)
            
            self.execution_log.append({
                "agent": agent_name,
                "method": method_name,
                "execution_time": execution_time,
                "success": False,
                "error": str(e)
            })
            
            # Add to uncertainty log
            self.uncertainty_log.append(UncertaintyItem(
                claim=f"Agent execution failed: {agent_name}.{method_name}",
                reason=str(e),
                confidence_level="low",
                section=agent_name
            ))
            
            # For now, re-raise the exception
            # In production, we might want more graceful degradation
            raise
    
    async def export_outputs(
        self, 
        output: OneHourBookOutput, 
        output_dir: Path, 
        formats: List[str] = ["markdown", "html", "pdf"]
    ):
        """Export the final output in multiple formats."""
        logger.info(f"Exporting outputs to {output_dir}")
        
        # Use FormatForge agent for export
        await self._execute_agent("format_forge", "export_all_formats", {
            "output": output,
            "output_dir": output_dir,
            "formats": formats
        })
        
        logger.info("Export completed successfully")
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get summary of orchestration execution."""
        total_time = sum(log["execution_time"] for log in self.execution_log)
        successful_executions = [log for log in self.execution_log if log["success"]]
        failed_executions = [log for log in self.execution_log if not log["success"]]
        
        return {
            "total_execution_time": total_time,
            "total_agents_executed": len(self.execution_log),
            "successful_executions": len(successful_executions),
            "failed_executions": len(failed_executions),
            "success_rate": len(successful_executions) / len(self.execution_log) if self.execution_log else 0,
            "uncertainties_logged": len(self.uncertainty_log),
            "execution_log": self.execution_log
        }