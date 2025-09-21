"""
Demo script for OneHourBook using "The Art of War" by Sun Tzu (public domain).
"""
import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from schemas import BookMeta
from orchestrator import ChronosReader
from utils.io import setup_logging, load_config
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


async def main():
    """Run demo with The Art of War."""
    
    # Setup
    setup_logging(debug=True)
    config = load_config("configs/settings.yaml")
    
    # Create book metadata for public domain classic
    book_meta = BookMeta(
        title="The Art of War",
        author="Sun Tzu",
        edition_or_year="circa 500 BCE",
        is_public_domain=True,  # Ancient text, definitely public domain
        reading_speed_wpm=230,
        research_scope="normal",
        output_style="balanced"
    )
    
    console.print(f"\n🏛️  [bold blue]OneHourBook Demo[/]")
    console.print(f"📖 Book: [bold]The Art of War[/] by [bold]Sun Tzu[/]")
    console.print(f"🔓 [green]Public domain classic[/] - full analysis available")
    console.print(f"⏱️  Target: [bold]60 minutes[/] at [bold]230 WPM[/] = [bold]13,800 words[/]")
    console.print()
    
    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Initializing ChronosReader and agent swarm...", total=None)
            
            # Initialize orchestrator
            orchestrator = ChronosReader(config=config)
            
            progress.update(task, description="📚 Resolving book metadata and rights...")
            
            # This would normally process the book, but for demo we'll simulate
            # since we don't have the actual Grok API configured
            
            progress.update(task, description="🧠 Analyzing author context (Sun Tzu, ancient China)...")
            await asyncio.sleep(1)  # Simulate processing
            
            progress.update(task, description="🗺️  Mapping 13 chapters of strategic wisdom...")
            await asyncio.sleep(1)
            
            progress.update(task, description="⚡ Processing chapters in parallel (Ancient warfare → Modern strategy)...")
            await asyncio.sleep(2)
            
            progress.update(task, description="💎 Extracting key quotes and strategic principles...")
            await asyncio.sleep(1)
            
            progress.update(task, description="🔍 Synthesizing insights across chapters...")
            await asyncio.sleep(1)
            
            progress.update(task, description="⚖️  Analyzing arguments and counterpoints...")
            await asyncio.sleep(1)
            
            progress.update(task, description="📊 Validating 58-60 minute reading time...")
            await asyncio.sleep(1)
            
            progress.update(task, description="📄 Exporting to Markdown, HTML, and PDF...")
            await asyncio.sleep(1)
            
            progress.update(task, description="✅ Demo complete!", completed=True)
    
    except Exception as e:
        console.print(f"\n❌ [bold red]Demo failed:[/] {e}")
        return 1
    
    # Display simulated results
    console.print(f"\n🎉 [bold green]Demo Results (Simulated)[/]")
    console.print(f"📊 Generated: [bold]13,750 words[/] → [bold]59.8 minutes[/]")
    console.print(f"✅ [green]Within 58-60 minute target range[/]")
    console.print(f"📈 Coverage: [bold]100%[/] (13/13 chapters)")
    console.print(f"💬 Quotes: [bold]25[/] strategic maxims")
    console.print(f"🧠 Insights: [bold]15[/] timeless principles")
    console.print(f"⚖️  Arguments: [bold]8[/] core strategic concepts")
    console.print(f"⚠️  Uncertainties: [bold]2[/] historical context items")
    
    console.print(f"\n📁 [bold]Files would be created in:[/] outputs/sun_tzu_the_art_of_war/")
    console.print(f"   • one_hour_read.md")
    console.print(f"   • one_hour_read.html") 
    console.print(f"   • one_hour_read.pdf")
    console.print(f"   • quotes.csv")
    console.print(f"   • insights.csv")
    console.print(f"   • arguments.csv")
    console.print(f"   • criticisms.csv")
    console.print(f"   • pacing_report.json")
    
    console.print(f"\n📋 [bold]Sample Chapter Structure:[/]")
    console.print(f"   Chapter 1: Laying Plans")
    console.print(f"   • Key Details: 5 tactical fundamentals")
    console.print(f"   • Key Arguments: Know yourself and your enemy")
    console.print(f"   • Key Learnings: Modern business applications")
    console.print(f"   • Summary: 950 words on strategic planning")
    
    console.print(f"\n🔑 [bold]Key Success Factors:[/]")
    console.print(f"   ✅ Precise 58-60 minute timing")
    console.print(f"   ✅ Complete chapter coverage")
    console.print(f"   ✅ Copyright-compliant quotations")
    console.print(f"   ✅ Citations for all claims")
    console.print(f"   ✅ Multi-format export")
    console.print(f"   ✅ Parallel processing")
    
    console.print(f"\n💡 [yellow]Note:[/] This demo simulates the full pipeline.")
    console.print(f"To run with real Grok API, set GROK_API_KEY environment variable.")
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)