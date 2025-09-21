"""
FormatterExporterAgent - Formatter Exporter functionality.
"""
import os
import json
import csv
from pathlib import Path
from typing import Dict, Any, List
from .base import BaseAgent

class FormatterExporterAgent(BaseAgent):
    """
    FormatterExporterAgent handles formatter exporter for the OneHourBook system.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs, agent_name="FormatterExporter")
    
    async def process(self, input_data: Any) -> Dict[str, Any]:
        """Main processing method."""
        self.logger.info(f"Processing formatter_exporter")
        return {"status": "completed", "agent": "formatter_exporter"}
    
    async def export_all_formats(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Export in all formats."""
        self.logger.info("Export in all formats")
        print(f"[FORMATTER DEBUG] Export called with input keys: {list(input_data.keys())}")
        
        # Extract data from input - handle OneHourBookOutput object
        output_obj = input_data.get('output', {})
        output_dir = input_data.get('output_dir', 'outputs')
        
        print(f"[FORMATTER DEBUG] Output object type: {type(output_obj)}")
        print(f"[FORMATTER DEBUG] Output dir: {output_dir}")
        print(f"[FORMATTER DEBUG] Output object keys: {list(output_obj.keys()) if isinstance(output_obj, dict) else 'Not a dict'}")
        print(f"[FORMATTER DEBUG] Has __dict__: {hasattr(output_obj, '__dict__')}")
        
        # Convert OneHourBookOutput object to dict for processing
        if hasattr(output_obj, '__dict__'):
            # It's an object, convert to dict
            print(f"[FORMATTER DEBUG] Converting object to dict...")
            book_data = self._convert_output_to_dict(output_obj)
        else:
            # It's already a dict, but might contain an OneHourBookOutput object in 'output' key
            print(f"[FORMATTER DEBUG] Using as dict...")
            
            # Check if there's an OneHourBookOutput object inside
            if 'output' in output_obj and hasattr(output_obj['output'], '__dict__'):
                print(f"[FORMATTER DEBUG] Found nested OneHourBookOutput object...")
                book_data = self._convert_output_to_dict(output_obj['output'])
            else:
                # It's a plain dictionary, use it directly
                print(f"[FORMATTER DEBUG] Using plain dict data...")
                book_data = output_obj
        
        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        # Create main content
        content = self._create_main_content(book_data)
        
        # Export to different formats
        formats = ["markdown", "html", "pdf"]  # PDF export would need additional libraries
        files_created = []
        
        for fmt in formats:
            if fmt == "markdown":
                file_path = os.path.join(output_dir, "one_hour_read.markdown")
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                files_created.append(file_path)
            elif fmt == "html":
                file_path = os.path.join(output_dir, "one_hour_read.html")
                html_content = self._markdown_to_html(content)
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(html_content)
                files_created.append(file_path)
            elif fmt == "pdf":
                # For now, just create a placeholder file
                file_path = os.path.join(output_dir, "one_hour_read.pdf")
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write("PDF export would require additional libraries like reportlab or weasyprint")
                files_created.append(file_path)
        
        # Export data files
        self._export_data_files(book_data, output_dir)
        
        result = await self.process(book_data)
        result.update({
            "method": "export_all_formats", 
            "description": "Export in all formats",
            "files_created": files_created,
            "output_directory": output_dir
        })
        
        return result
    
    def _convert_output_to_dict(self, output_obj) -> Dict[str, Any]:
        """Convert OneHourBookOutput object to dict."""
        try:
            print(f"[FORMATTER DEBUG] Converting output object: {type(output_obj)}")
            
            # Extract all the data from the object
            overview = getattr(output_obj, 'overview', 'DEFAULT OVERVIEW')
            background = getattr(output_obj, 'background', 'DEFAULT BACKGROUND')
            
            print(f"[FORMATTER DEBUG] Overview length: {len(overview)}")
            print(f"[FORMATTER DEBUG] Background length: {len(background)}")
            
            # Convert complex objects to dict for JSON serialization
            pacing_report = getattr(output_obj, 'pacing_report', None)
            if pacing_report and hasattr(pacing_report, '__dict__'):
                pacing_dict = pacing_report.__dict__
            else:
                pacing_dict = pacing_report or {}
                
            coverage_report = getattr(output_obj, 'coverage_report', None)
            if coverage_report and hasattr(coverage_report, '__dict__'):
                coverage_dict = coverage_report.__dict__
            else:
                coverage_dict = coverage_report or {}
            
            book_data = {
                'title': getattr(output_obj.meta, 'title', 'Unknown Title') if hasattr(output_obj, 'meta') else 'Unknown Title',
                'author': getattr(output_obj.meta, 'author', 'Unknown Author') if hasattr(output_obj, 'meta') else 'Unknown Author',
                'overview': overview,
                'context_analysis': background,
                'insights': getattr(output_obj, 'key_learnings', 'Key insights and learnings from the book.'),
                'arguments': getattr(output_obj, 'key_arguments', 'Main arguments and supporting evidence.'),
                'applications': getattr(output_obj, 'practical_applications', 'How to apply the concepts in real life.'),
                'conclusion': getattr(output_obj, 'conclusion', 'Final thoughts and takeaways.'),
                'reception': getattr(output_obj, 'importance_and_reception', 'How the book was received by critics and readers.'),
                'quotations': getattr(output_obj, 'quotations', []),
                'key_learnings': getattr(output_obj, 'key_learnings', []),
                'key_arguments': getattr(output_obj, 'key_arguments', []),
                'uncertainty_log': getattr(output_obj, 'uncertainty_log', []),
                'pacing_report': pacing_dict,
                'coverage_report': coverage_dict
            }
            
            print(f"[FORMATTER DEBUG] Final book_data title: {book_data['title']}")
            print(f"[FORMATTER DEBUG] Final overview length: {len(book_data['overview'])}")
            
            return book_data
        except Exception as e:
            self.logger.error(f"Error converting output object: {e}")
            return {
                'title': 'Unknown Title',
                'author': 'Unknown Author',
                'overview': 'A comprehensive summary of the book.',
                'context_analysis': 'Information about the author and their background.',
                'insights': 'Key insights and learnings from the book.',
                'arguments': 'Main arguments and supporting evidence.',
                'applications': 'How to apply the concepts in real life.',
                'conclusion': 'Final thoughts and takeaways.',
                'reception': 'How the book was received by critics and readers.'
            }
    
    def _create_main_content(self, book_data: Dict[str, Any]) -> str:
        """Create the main content for the one-hour book."""
        title = book_data.get('title', book_data.get('title_canonical', 'Unknown Title'))
        author = book_data.get('author', book_data.get('author_canonical', 'Unknown Author'))
        
        # Get real content from book_data
        overview = book_data.get('overview', 'A comprehensive summary of the book.')
        author_context = book_data.get('context_analysis', 'Information about the author and their background.')
        insights = book_data.get('insights', 'Key insights and learnings from the book.')
        arguments = book_data.get('arguments', 'Main arguments and supporting evidence.')
        applications = book_data.get('applications', 'How to apply the concepts in real life.')
        conclusion = book_data.get('conclusion', 'Final thoughts and takeaways.')
        reception = book_data.get('reception', 'How the book was received by critics and readers.')
        
        content = f"""# {title} - One Hour Read
by {author}

## Overview
{overview}

## Author Context  
{author_context}

## Key Insights
{insights}

## Arguments & Evidence
{arguments}

## Practical Applications
{applications}

## Conclusion
{conclusion}

## Critical Reception
{reception}

---
*This one-hour read was generated by the OneHourBook system.*
"""
        return content
    
    def _markdown_to_html(self, markdown_content: str) -> str:
        """Convert markdown to HTML (basic implementation)."""
        html = markdown_content
        # Basic markdown to HTML conversion
        html = html.replace('# ', '<h1>').replace('\n## ', '</h1>\n<h2>').replace('\n### ', '</h2>\n<h3>')
        html = html.replace('\n\n', '</p>\n<p>').replace('**', '<strong>').replace('**', '</strong>')
        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>One Hour Read</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
        h1, h2, h3 {{ color: #333; }}
        p {{ line-height: 1.6; }}
    </style>
</head>
<body>
<p>{html}</p>
</body>
</html>"""
        return html
    
    def _export_data_files(self, book_data: Dict[str, Any], output_dir: str):
        """Export supporting data files."""
        # Export quotes.csv
        quotes_file = os.path.join(output_dir, "quotes.csv")
        with open(quotes_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Quote', 'Source', 'Page'])
            quotes = book_data.get('quotations', [])
            for quote in quotes:
                if isinstance(quote, dict):
                    writer.writerow([quote.get('text', ''), quote.get('source', ''), quote.get('page', '')])
                else:
                    writer.writerow([str(quote), '', ''])
        
        # Export insights.csv
        insights_file = os.path.join(output_dir, "insights.csv") 
        with open(insights_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Insight', 'Category'])
            insights = book_data.get('key_learnings', [])
            for insight in insights:
                writer.writerow([str(insight), 'General'])
        
        # Export arguments.csv
        arguments_file = os.path.join(output_dir, "arguments.csv")
        with open(arguments_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Argument', 'Evidence', 'Strength'])
            arguments = book_data.get('key_arguments', [])
            for arg in arguments:
                writer.writerow([str(arg), '', 'Medium'])
        
        # Export criticisms.csv
        criticisms_file = os.path.join(output_dir, "criticisms.csv")
        with open(criticisms_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Criticism', 'Source'])
            # Placeholder data
            writer.writerow(['None available', 'System'])
        
        # Export pacing_report.json
        pacing_file = os.path.join(output_dir, "pacing_report.json")
        pacing_data = book_data.get('pacing_report', {
            'total_words': 0,
            'estimated_minutes': 0,
            'is_within_range': False
        })
        with open(pacing_file, 'w', encoding='utf-8') as f:
            json.dump(pacing_data, f, indent=2)
        
        # Export coverage_report.json
        coverage_file = os.path.join(output_dir, "coverage_report.json")
        coverage_data = book_data.get('coverage_report', {
            'coverage_percentage': 0,
            'chapters_processed': 0,
            'chapters_expected': 0
        })
        with open(coverage_file, 'w', encoding='utf-8') as f:
            json.dump(coverage_data, f, indent=2)
        
        # Export citations.jsonl
        citations_file = os.path.join(output_dir, "citations.jsonl")
        with open(citations_file, 'w', encoding='utf-8') as f:
            uncertainties = book_data.get('uncertainty_log', [])
            for uncertainty in uncertainties:
                json.dump({'uncertainty': str(uncertainty)}, f)
                f.write('\n')
