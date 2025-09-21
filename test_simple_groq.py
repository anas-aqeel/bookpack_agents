#!/usr/bin/env python3
"""
Simple test to see what Groq API returns for Atomic Habits
"""
import asyncio
import os
from dotenv import load_dotenv
from src.frameworks.groq_client import GroqClient

async def test_groq_simple():
    # Load environment variables
    load_dotenv()
    
    # Initialize client
    api_key = os.getenv('GROQ_API_KEY')
    if not api_key:
        print("Error: GROQ_API_KEY not found in environment")
        return
        
    client = GroqClient(api_key=api_key)
    
    # Simple prompt for Atomic Habits
    prompt = """Give me a 3-sentence summary of the book "Atomic Habits" by James Clear."""
    
    try:
        # Test simple completion
        print("Testing simple completion...")
        result = await client.complete(
            prompt=prompt,
            system="You are a helpful book summarizer.",
            model="openai/gpt-oss-120b",
            max_tokens=200,
            temperature=0.7
        )
        
        print(f"SUCCESS! Response: {result}")
        print(f"Response type: {type(result)}")
        print(f"Response length: {len(str(result))}")
        
    except Exception as e:
        print(f"ERROR: {e}")
        print(f"Error type: {type(e)}")

if __name__ == "__main__":
    asyncio.run(test_groq_simple())