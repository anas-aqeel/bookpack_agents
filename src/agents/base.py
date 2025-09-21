"""
Base agent class for the OneHourBook system.
"""
import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from ..frameworks.groq_client import GroqClient
from ..utils.io import load_prompt_template

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Base class for all OneHourBook agents.
    
    Provides common functionality including:
    - Grok API client integration
    - Prompt template loading
    - Error handling and logging
    - Configuration management
    """
    
    def __init__(
        self, 
        groq_client: GroqClient, 
        config: Dict[str, Any],
        agent_name: Optional[str] = None
    ):
        self.groq_client = groq_client
        self.config = config
        self.agent_name = agent_name or self.__class__.__name__
        self.logger = logging.getLogger(f"agent.{self.agent_name}")
    
    async def generate_completion(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        max_tokens: int = 4096,
        temperature: float = 0.1,
        **kwargs
    ) -> str:
        """
        Generate a completion using the Groq API.
        
        Args:
            prompt: User prompt
            system_message: System message (optional)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            **kwargs: Additional API parameters
            
        Returns:
            Generated text content
        """
        try:
            response = await self.groq_client.complete(
                prompt=prompt,
                system=system_message,
                max_tokens=max_tokens,
                temperature=temperature,
                **kwargs
            )
            
            content = response["choices"][0]["message"]["content"]
            self.logger.debug(f"Generated {len(content)} characters")
            return content
            
        except Exception as e:
            self.logger.error(f"Completion generation failed: {e}")
            raise
    
    async def generate_structured_completion(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        schema: Optional[Dict] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate a structured completion that conforms to a JSON schema.
        
        Args:
            prompt: User prompt
            system_message: System message
            schema: JSON schema for structured output
            **kwargs: Additional completion parameters
            
        Returns:
            Parsed JSON object
        """
        try:
            result = await self.groq_client.complete_structured(
                prompt=prompt,
                system=system_message,
                schema=schema,
                **kwargs
            )
            
            if isinstance(result, dict):
                self.logger.debug(f"Generated structured output with {len(result)} fields")
                return result
            else:
                self.logger.warning("Structured completion returned non-dict, parsing manually")
                import json
                return json.loads(result)
                
        except Exception as e:
            self.logger.error(f"Structured completion failed: {e}")
            raise
    
    def load_prompt_template(self, template_name: Optional[str] = None) -> str:
        """
        Load prompt template for this agent.
        
        Args:
            template_name: Template name (defaults to agent name)
            
        Returns:
            Prompt template content
        """
        template_name = template_name or self.agent_name.lower()
        
        try:
            return load_prompt_template(template_name)
        except FileNotFoundError:
            self.logger.warning(f"Prompt template not found: {template_name}")
            return self.get_default_system_prompt()
    
    def get_default_system_prompt(self) -> str:
        """Get default system prompt if template not found."""
        return f"""
You are {self.agent_name}, a specialized agent in the OneHourBook system.
Your role is to process book content and generate high-quality, structured output.
Always follow the specified format and maintain consistency with other agents.
Focus on accuracy, relevance, and adherence to the word count targets.
        """.strip()
    
    def get_config_value(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.
        
        Args:
            key_path: Configuration key path (e.g., "llm.max_tokens")
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key_path.split(".")
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def validate_input(self, input_data: Any, required_fields: list) -> bool:
        """
        Validate input data contains required fields.
        
        Args:
            input_data: Input data to validate
            required_fields: List of required field names
            
        Returns:
            True if valid, raises ValueError if invalid
        """
        if not isinstance(input_data, dict):
            raise ValueError(f"Input data must be a dictionary, got {type(input_data)}")
        
        missing_fields = [field for field in required_fields if field not in input_data]
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")
        
        return True
    
    async def retry_on_failure(
        self,
        func,
        *args,
        max_retries: int = 3,
        delay: float = 1.0,
        **kwargs
    ) -> Any:
        """
        Retry a function call on failure with exponential backoff.
        
        Args:
            func: Function to retry
            *args: Function arguments
            max_retries: Maximum number of retries
            delay: Initial delay between retries
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
        """
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                if asyncio.iscoroutinefunction(func):
                    return await func(*args, **kwargs)
                else:
                    return func(*args, **kwargs)
                    
            except Exception as e:
                last_exception = e
                
                if attempt < max_retries:
                    wait_time = delay * (2 ** attempt)
                    self.logger.warning(f"Attempt {attempt + 1} failed: {e}, retrying in {wait_time}s")
                    await asyncio.sleep(wait_time)
                else:
                    self.logger.error(f"All {max_retries + 1} attempts failed")
        
        raise last_exception
    
    @abstractmethod
    async def process(self, input_data: Any) -> Any:
        """
        Main processing method for the agent.
        
        Must be implemented by subclasses.
        
        Args:
            input_data: Input data for processing
            
        Returns:
            Processed output
        """
        pass