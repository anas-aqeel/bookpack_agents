"""
Main entry point for the OneHourBook system.
"""
import argparse
import asyncio
import os
import sys
from pathlib import Path
from typing import Optional, List

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # Continue without dotenv

# Add src to Python path
sys.path.append(str(Path(__file__).parent))

from schemas import BookMeta
from orchestrator import ChronosReader
from utils.io import setup_logging, load_config
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="OneHourBook: Create precisely timed 58-60 minute book summaries"
    )
    
    # Required arguments
    parser.add_argument("--book-title", required=True, help="Title of the book")
    parser.add_argument("--author", required=True, help="Author of the book")
    
    # Optional book metadata
    parser.add_argument("--edition-year", help="Edition or publication year")
    parser.add_argument("--pages", type=int, help="Number of pages in the book")
    
    # Reading preferences  
    parser.add_argument("--wpm", type=int, default=230, help="Reading speed in words per minute")
    parser.add_argument("--research-scope", choices=["tight", "normal", "broad"], default="normal")
    parser.add_argument("--output-style", choices=["concise-dense", "balanced", "expansive-narrative"], default="balanced")
    
    # Model selection
    parser.add_argument("--model", help="Groq model to use (e.g., llama-3.3-70b-versatile, openai/gpt-oss-120b, moonshotai/kimi-k2-instruct)")
    
    # Text sources
    parser.add_argument("--user-text", nargs="+", help="Paths to user-uploaded text files")
    parser.add_argument("--public-domain", action="store_true", help="Mark as public domain for extended quotations")
    parser.add_argument("--chapters", nargs="+", help="Override chapter list")
    
    # Output options
    parser.add_argument("--output-dir", default="outputs", help="Output directory")
    parser.add_argument("--formats", nargs="+", choices=["markdown", "html", "pdf"], default=["markdown", "html", "pdf"])
    
    # Debug options
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    parser.add_argument("--config", help="Path to custom config file")
    
    return parser.parse_args()


async def main():
    """Main entry point."""
    args = parse_args()
    
    # Setup logging
    setup_logging(debug=args.debug)
    
    # Load configuration
    config_path = args.config or "configs/settings.yaml"
    config = load_config(config_path)
    
    # Validate and override model if specified
    if args.model:
        # Import here to validate model
        from frameworks.groq_client import GroqClient
        
        # Validate the model
        available_models = list(GroqClient.AVAILABLE_MODELS.keys())
        if args.model not in available_models:
            console.print(f"❌ Invalid model: [red]{args.model}[/]")
            console.print(f"Available Groq models:")
            for model in available_models:
                console.print(f"  • {model}")
            return 1
        
        config.setdefault("llm", {})["model"] = args.model
    
    # Create book metadata
    book_meta = BookMeta(
        title=args.book_title,
        author=args.author,
        edition_or_year=args.edition_year,
        pages=args.pages,
        reading_speed_wpm=args.wpm,
        research_scope=args.research_scope,
        output_style=args.output_style,
        user_uploaded_text_paths=args.user_text or [],
        is_public_domain=args.public_domain,
        chapters_override=args.chapters
    )
    
    # Display startup information
    console.print(f"\n🤖 [bold blue]ChronosReader[/] - OneHourBook System")
    console.print(f"📖 Book: [bold]{book_meta.title}[/] by [bold]{book_meta.author}[/]")
    console.print(f"⏱️  Target: [bold]{book_meta.reading_speed_wpm} WPM[/] → [bold]{book_meta.target_words:,} words[/] (58-60 minutes)")
    console.print(f"🤖 Model: [bold]{config.get('llm', {}).get('model', 'llama-3.3-70b-versatile')}[/]")
    console.print(f"📁 Output: [bold]{args.output_dir}/{book_meta.book_slug}/[/]")
    
    if book_meta.is_public_domain:
        console.print("🔓 [green]Public domain - extended quotations allowed[/]")
    elif book_meta.user_uploaded_text_paths:
        console.print(f"📄 [yellow]User text provided - full access to {len(book_meta.user_uploaded_text_paths)} files[/]")
    else:
        console.print("🔒 [red]Protected content - limited quotations (≤25 words)[/]")
    
    console.print()
    
    # Initialize orchestrator
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            # Create orchestrator
            task = progress.add_task("Initializing ChronosReader orchestrator...", total=None)
            orchestrator = ChronosReader(config=config)
            
            # Process the book
            progress.update(task, description="Processing book with agent swarm...")
            result = await orchestrator.process_book(book_meta)
            
            # Export outputs
            progress.update(task, description="Exporting final outputs...")
            output_dir = Path(args.output_dir) / book_meta.book_slug
            await orchestrator.export_outputs(result, output_dir, formats=args.formats)
            
            progress.update(task, description="✅ Complete!", completed=True)
    
    except Exception as e:
        console.print(f"\n❌ [bold red]Error:[/] {e}")
        if args.debug:
            console.print_exception()
        return 1
    
    # Display results
    console.print(f"\n🎉 [bold green]Success![/] One-hour book created:")
    
    # Handle both dict and object formats
    if isinstance(result, dict):
        pacing = result.get('pacing_report', {})
        coverage = result.get('coverage_report', {})
        quotes = result.get('quotations', [])
        
        if pacing:
            console.print(f"📊 [bold]{pacing.get('total_words', 0):,} words[/] → [bold]{pacing.get('estimated_minutes', 0):.1f} minutes[/]")
            if pacing.get('is_within_range', False):
                console.print("✅ [green]Within 58-60 minute target range[/]")
            else:
                console.print("⚠️  [yellow]Outside target range - review needed[/]")
        
        if coverage:
            console.print(f"📈 Coverage: [bold]{coverage.get('coverage_percentage', 0):.1f}%[/]")
            console.print(f"📝 Chapters: [bold]{coverage.get('chapters_processed', 0)}/{coverage.get('chapters_expected', 0)}[/]")
        
        console.print(f"💬 Quotes: [bold]{len(quotes)}[/]")
        console.print(f"🧠 Insights: [bold]{len(result.get('key_learnings', []))}[/]")
        console.print(f"⚖️  Arguments: [bold]{len(result.get('key_arguments', []))}[/]")
        console.print(f"⚠️  Uncertainties: [bold]{len(result.get('uncertainty_log', []))}[/]")
    else:
        # Original object format
        console.print(f"📊 [bold]{result.pacing_report.total_words:,} words[/] → [bold]{result.pacing_report.estimated_minutes:.1f} minutes[/]")
        
        if result.pacing_report.is_within_range:
            console.print("✅ [green]Within 58-60 minute target range[/]")
        else:
            console.print("⚠️  [yellow]Outside target range - review needed[/]")
        
        console.print(f"📈 Coverage: [bold]{result.coverage_report.coverage_percentage:.1f}%[/]")
        console.print(f"📝 Chapters: [bold]{result.coverage_report.chapters_processed}/{result.coverage_report.chapters_expected}[/]")
        console.print(f"💬 Quotes: [bold]{len(result.quotations)}[/]")
        console.print(f"🧠 Insights: [bold]{len(result.key_learnings)}[/]")
        console.print(f"⚖️  Arguments: [bold]{len(result.key_arguments)}[/]")
        console.print(f"⚠️  Uncertainties: [bold]{len(result.uncertainty_log)}[/]")
    
    console.print(f"\n📁 Files created in [bold]{output_dir}/[/]:")
    for fmt in args.formats:
        console.print(f"   • one_hour_read.{fmt}")
    
    console.print(f"   • quotes.csv")
    console.print(f"   • insights.csv") 
    console.print(f"   • arguments.csv")
    console.print(f"   • criticisms.csv")
    console.print(f"   • pacing_report.json")
    console.print(f"   • coverage_report.json")
    console.print(f"   • citations.jsonl")
    
    return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n⏹️  [yellow]Interrupted by user[/]")
        sys.exit(130)