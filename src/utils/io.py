"""
I/O utilities for the OneHourBook system.
"""
import json
import logging
import os
import yaml
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


def setup_logging(debug: bool = False):
    """Setup logging configuration."""
    level = logging.DEBUG if debug else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('onehourbook.log')
        ]
    )
    
    # Suppress noisy libraries
    logging.getLogger('httpx').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)


def load_config(config_path: str) -> Dict[str, Any]:
    """Load YAML configuration file."""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except FileNotFoundError:
        logger.warning(f"Config file not found: {config_path}, using defaults")
        return {}
    except yaml.YAMLError as e:
        logger.error(f"Error parsing config file: {e}")
        return {}


def load_text_file(file_path: str) -> str:
    """Load text content from file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        logger.error(f"Error loading text file {file_path}: {e}")
        raise


def load_multiple_text_files(file_paths: List[str]) -> Dict[str, str]:
    """Load multiple text files into a dictionary."""
    texts = {}
    for path in file_paths:
        try:
            texts[path] = load_text_file(path)
            logger.info(f"Loaded text file: {path}")
        except Exception as e:
            logger.error(f"Failed to load {path}: {e}")
    return texts


def save_json(data: Any, file_path: str, indent: int = 2):
    """Save data as JSON file."""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=indent, ensure_ascii=False, default=str)
    
    logger.info(f"Saved JSON: {file_path}")


def save_jsonl(items: List[Dict], file_path: str):
    """Save items as JSONL (one JSON object per line)."""
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        for item in items:
            json.dump(item, f, ensure_ascii=False, default=str)
            f.write('\n')
    
    logger.info(f"Saved JSONL: {file_path}")


def save_csv(data: List[Dict], file_path: str):
    """Save data as CSV file."""
    import csv
    
    if not data:
        logger.warning(f"No data to save to CSV: {file_path}")
        return
    
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    with open(file_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=data[0].keys())
        writer.writeheader()
        writer.writerows(data)
    
    logger.info(f"Saved CSV: {file_path}")


def save_text(content: str, file_path: str):
    """Save text content to file.""" 
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info(f"Saved text: {file_path}")


def load_prompt_template(prompt_name: str, prompts_dir: str = "configs/prompts") -> str:
    """Load a prompt template from the prompts directory."""
    prompt_path = Path(prompts_dir) / f"{prompt_name}.md"
    
    try:
        return load_text_file(str(prompt_path))
    except FileNotFoundError:
        logger.error(f"Prompt template not found: {prompt_path}")
        raise


def create_output_directory(book_slug: str, base_dir: str = "outputs") -> Path:
    """Create output directory for a book."""
    output_dir = Path(base_dir) / book_slug
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Created output directory: {output_dir}")
    return output_dir


def get_file_extension(format_name: str) -> str:
    """Get file extension for output format."""
    extensions = {
        "markdown": "md",
        "html": "html", 
        "pdf": "pdf",
        "json": "json",
        "csv": "csv",
        "jsonl": "jsonl"
    }
    return extensions.get(format_name, format_name)


def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file system usage."""
    # Remove or replace unsafe characters
    unsafe_chars = '<>:"/\\|?*'
    for char in unsafe_chars:
        filename = filename.replace(char, '_')
    
    # Remove leading/trailing whitespace and dots
    filename = filename.strip('. ')
    
    # Limit length
    if len(filename) > 255:
        filename = filename[:252] + "..."
    
    return filename


def estimate_tokens(text: str) -> int:
    """Rough estimate of token count for text."""
    # Approximation: 1 token ~= 0.75 words
    words = len(text.split())
    return int(words / 0.75)


def chunk_text(
    text: str, 
    max_tokens: int = 1500, 
    overlap_tokens: int = 150
) -> List[str]:
    """
    Chunk text into overlapping segments.
    
    Args:
        text: Text to chunk
        max_tokens: Maximum tokens per chunk
        overlap_tokens: Overlap between chunks in tokens
        
    Returns:
        List of text chunks
    """
    words = text.split()
    max_words = int(max_tokens * 0.75)  # Convert tokens to approximate words
    overlap_words = int(overlap_tokens * 0.75)
    
    if len(words) <= max_words:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(words):
        end = min(start + max_words, len(words))
        chunk_words = words[start:end]
        chunks.append(' '.join(chunk_words))
        
        if end >= len(words):
            break
            
        start = end - overlap_words
    
    return chunks