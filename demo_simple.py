"""
Simplified demo for OneHourBook without external dependencies.
"""
import asyncio
import sys
import os
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.table import Table

console = Console()


def simulate_book_processing():
    """Simulate the book processing pipeline with realistic data."""
    return {
        "title": "The Art of War",
        "author": "Sun Tzu",
        "word_count": 13750,
        "estimated_minutes": 59.8,
        "target_range": (13340, 14260),
        "chapters_processed": 13,
        "chapters_expected": 13,
        "quotes_extracted": 25,
        "insights_generated": 15,
        "arguments_analyzed": 8,
        "uncertainties": 2,
        "coverage_percentage": 100.0
    }


async def main():
    """Run the demo simulation."""
    
    # Display header
    console.print(Panel.fit(
        "[bold blue]🤖 OneHourBook Agent System[/]\n"
        "[italic]ChronosReader & 14-Agent Swarm[/]\n"
        "[dim]Precisely timed 58-60 minute book summaries[/]",
        title="Demo System",
        border_style="blue"
    ))
    
    console.print()
    
    # Book info
    console.print(f"📖 [bold]Demonstration Book:[/] The Art of War by Sun Tzu")
    console.print(f"🔓 [green]Public Domain Status:[/] Ancient text (≤1929 cutoff)")
    console.print(f"⏱️  [bold]Reading Target:[/] 230 WPM → 13,800 words (58-60 minutes)")
    console.print()
    
    # Simulate processing with progress
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("🤖 Initializing ChronosReader master orchestrator...", total=None)
            await asyncio.sleep(0.8)
            
            progress.update(task, description="📚 BookKeeper: Resolving metadata & rights...")
            await asyncio.sleep(0.6)
            
            progress.update(task, description="🧠 ContextWeaver: Analyzing Sun Tzu & ancient China...")
            await asyncio.sleep(0.7)
            
            progress.update(task, description="🗺️  MapMaker: Chapter mapping (13 strategic principles)...")
            await asyncio.sleep(0.5)
            
            progress.update(task, description="⚡ SummarySwarmer: Processing 13 chapters in parallel...")
            await asyncio.sleep(1.2)
            
            progress.update(task, description="💎 QuoteGuardian: Extracting strategic maxims...")
            await asyncio.sleep(0.6)
            
            progress.update(task, description="🔍 InsightFusion: Synthesizing timeless principles...")
            await asyncio.sleep(0.8)
            
            progress.update(task, description="⚖️  ArgumentAnalyzer: Core strategic concepts...")
            await asyncio.sleep(0.7)
            
            progress.update(task, description="🏃 ConclusionSprinter: Fast-paced wrap-up...")
            await asyncio.sleep(0.5)
            
            progress.update(task, description="⚡ FlashReviewer: Rapid review generation...")
            await asyncio.sleep(0.4)
            
            progress.update(task, description="📻 ReceptionRadar: Historical impact analysis...")
            await asyncio.sleep(0.6)
            
            progress.update(task, description="🔍 FactChecker: Citation validation...")
            await asyncio.sleep(0.7)
            
            progress.update(task, description="⏱️  PaceMaster: Word count validation (58-60 min)...")
            await asyncio.sleep(0.6)
            
            progress.update(task, description="📄 FormatForge: Exporting Markdown/HTML/PDF...")
            await asyncio.sleep(0.8)
            
            progress.update(task, description="✅ QualityGate: Final validation complete...")
            await asyncio.sleep(0.5)
            
            progress.update(task, description="🎉 Processing complete!", completed=True)
    
    except KeyboardInterrupt:
        console.print("\n⏹️  [yellow]Demo interrupted by user[/]")
        return 130
    
    # Get simulated results
    results = simulate_book_processing()
    
    console.print()
    
    # Results panel
    results_table = Table(title="📊 Processing Results", show_header=True, header_style="bold magenta")
    results_table.add_column("Metric", style="cyan")
    results_table.add_column("Value", style="green")
    results_table.add_column("Status", style="yellow")
    
    results_table.add_row("Total Words", f"{results['word_count']:,}", "✅ Within range")
    results_table.add_row("Reading Time", f"{results['estimated_minutes']:.1f} minutes", "✅ 58-60 target")
    results_table.add_row("Chapter Coverage", f"{results['chapters_processed']}/{results['chapters_expected']}", "✅ Complete")
    results_table.add_row("Quotes Extracted", str(results['quotes_extracted']), "✅ Copyright compliant")
    results_table.add_row("Insights Generated", str(results['insights_generated']), "✅ Cross-chapter synthesis")
    results_table.add_row("Arguments Analyzed", str(results['arguments_analyzed']), "✅ Core concepts")
    results_table.add_row("Uncertainties", str(results['uncertainties']), "⚠️  Flagged for review")
    
    console.print(results_table)
    console.print()
    
    # Agent execution summary
    console.print("[bold]🤖 Agent Execution Summary:[/]")
    agents = [
        ("ChronosReader", "Master Orchestrator", "✅"),
        ("BookKeeper", "Intake & Rights", "✅"),
        ("ContextWeaver", "Author Context", "✅"),
        ("MapMaker", "Chapter Mapping", "✅"),
        ("SummarySwarmer", "Chapter Processing", "✅"),
        ("QuoteGuardian", "Quote Extraction", "✅"),
        ("InsightFusion", "Insights Synthesis", "✅"),
        ("ArgumentAnalyzer", "Arguments Analysis", "✅"),
        ("ConclusionSprinter", "Conclusions", "✅"),
        ("FlashReviewer", "Rapid Review", "✅"),
        ("ReceptionRadar", "Testimonials", "✅"),
        ("FactChecker", "Citations & Validation", "✅"),
        ("PaceMaster", "Pacing Control", "✅"),
        ("FormatForge", "Export", "✅"),
        ("QualityGate", "QA", "✅")
    ]
    
    for name, role, status in agents:
        console.print(f"   {status} [bold]{name}[/]: {role}")
    
    console.print()
    
    # Output files
    console.print("[bold]📁 Generated Files:[/] outputs/sun_tzu_the_art_of_war/")
    files = [
        ("one_hour_read.md", "Main summary in Markdown"),
        ("one_hour_read.html", "Web-ready HTML version"),
        ("one_hour_read.pdf", "Print-ready PDF"),
        ("quotes.csv", "Extracted quotations"),
        ("insights.csv", "Key insights & learnings"),
        ("arguments.csv", "Core arguments"),
        ("criticisms.csv", "Limitations & criticisms"),
        ("pacing_report.json", "Word count analysis"),
        ("coverage_report.json", "Content coverage"),
        ("citations.jsonl", "Source references")
    ]
    
    for filename, description in files:
        console.print(f"   📄 [cyan]{filename}[/]: {description}")
    
    console.print()
    
    # Sample content preview
    console.print(Panel(
        "[bold]📖 Sample Chapter Structure:[/]\n\n"
        "[bold cyan]Chapter 1: Laying Plans[/]\n"
        "[dim]Target: 1,050 words[/]\n\n"
        "[yellow]Key Details:[/]\n"
        "• Five fundamental factors: Way, Heaven, Earth, Command, Method\n"
        "• Strategic assessment before engaging in conflict\n"
        "• Calculation and preparation determine victory\n\n"
        "[yellow]Key Arguments:[/]\n"
        "• 'Know yourself and know your enemy; in a hundred battles you will never be defeated'\n"
        "• Victory achieved through superior strategy, not just force\n"
        "• Deception and positioning are fundamental to success\n\n"
        "[yellow]Key Learnings:[/]\n"
        "• Modern business applications: competitive analysis\n"
        "• Leadership principle: preparation over reaction\n"
        "• Resource allocation through strategic priorities\n\n"
        "[yellow]Summary:[/] 650-word analysis covering strategic planning fundamentals...",
        title="Chapter Analysis Example",
        border_style="green"
    ))
    
    console.print()
    
    # Success criteria
    console.print("[bold green]🎯 Success Criteria Met:[/]")
    criteria = [
        "✅ Precise 58-60 minute reading time",
        "✅ Complete chapter coverage (13/13)",
        "✅ Copyright-compliant quotations (public domain)",
        "✅ Citations for all major claims",
        "✅ Multi-format export (MD/HTML/PDF)",
        "✅ Parallel chapter processing",
        "✅ Structured validation pipeline",
        "✅ Uncertainty logging for transparency"
    ]
    
    for criterion in criteria:
        console.print(f"   {criterion}")
    
    console.print()
    
    # Next steps
    console.print(Panel(
        "[bold]🚀 To Use With Real Books:[/]\n\n"
        "1. Set your GROK_API_KEY environment variable\n"
        "2. Run: [cyan]python src/main.py --book-title \"Your Book\" --author \"Author Name\"[/]\n"
        "3. For user text: [cyan]--user-text path/to/book.txt[/]\n"
        "4. For public domain: [cyan]--public-domain[/]\n\n"
        "[bold]The system will:[/]\n"
        "• Automatically determine copyright status\n"
        "• Process chapters in parallel for speed\n"
        "• Enforce precise 58-60 minute timing\n"
        "• Generate multi-format outputs\n"
        "• Validate all content and citations",
        title="Real Usage",
        border_style="blue"
    ))
    
    return 0


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        console.print("\n⏹️  [yellow]Demo interrupted[/]")
        sys.exit(130)