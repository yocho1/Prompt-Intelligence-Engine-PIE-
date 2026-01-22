"""
Base Agent Class
Foundation for all specialized agents in the PIE system.
"""

import json
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass

from ..llm import OpenRouterClient, LLMResponse


@dataclass
class AgentResponse:
    """Standardized agent response structure"""
    agent: str
    success: bool
    output: Dict[str, Any]
    metadata: Dict[str, Any]
    error: Optional[str] = None


class BaseAgent(ABC):
    """
    Abstract base class for all agents.
    
    Enforces:
    - Consistent interface
    - Prompt template loading
    - Structured output
    - Error handling
    - Metrics collection
    """
    
    def __init__(
        self,
        llm_client: OpenRouterClient,
        prompt_template_path: str,
        agent_name: str
    ):
        """
        Initialize agent.
        
        Args:
            llm_client: OpenRouter client instance
            prompt_template_path: Path to agent's prompt template
            agent_name: Name identifier for this agent
        """
        self.llm_client = llm_client
        self.prompt_template_path = prompt_template_path
        self.agent_name = agent_name
        self.prompt_template = self._load_prompt_template()
    
    def _load_prompt_template(self) -> str:
        """Load agent's prompt template from file."""
        try:
            with open(self.prompt_template_path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            raise FileNotFoundError(
                f"Prompt template not found: {self.prompt_template_path}"
            )
    
    @abstractmethod
    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Process input and return agent-specific output.
        
        Args:
            input_data: Agent-specific input structure
        
        Returns:
            AgentResponse with results
        """
        pass
    
    def _create_messages(
        self,
        system_prompt: str,
        user_content: str
    ) -> list:
        """
        Create message structure for LLM.
        
        Args:
            system_prompt: System-level instructions
            user_content: User/task-specific content
        
        Returns:
            List of message dictionaries
        """
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]
    
    def _execute_llm(
        self,
        messages: list,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, str]] = None
    ) -> LLMResponse:
        """
        Execute LLM completion with error handling.
        
        Args:
            messages: Message list for LLM
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            response_format: Optional format specification
        
        Returns:
            LLMResponse object
        """
        try:
            return self.llm_client.complete(
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format=response_format
            )
        except Exception as e:
            # Return failed response
            return LLMResponse(
                content="",
                model="none",
                tokens_in=0,
                tokens_out=0,
                latency_ms=0,
                success=False,
                error=str(e)
            )
    
    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """
        Parse JSON response with error handling.
        
        Args:
            content: JSON string from LLM
        
        Returns:
            Parsed dictionary
        
        Raises:
            ValueError: If JSON is invalid
        """
        try:
            # Try direct parsing
            return json.loads(content)
        except json.JSONDecodeError:
            # Try extracting JSON from markdown code blocks
            import re
            json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
            
            # Try extracting JSON from text
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))
            
            raise ValueError(f"Could not parse JSON from response: {content[:100]}")
    
    def _create_error_response(
        self,
        error_message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AgentResponse:
        """
        Create standardized error response.
        
        Args:
            error_message: Error description
            metadata: Optional metadata
        
        Returns:
            AgentResponse indicating failure
        """
        return AgentResponse(
            agent=self.agent_name,
            success=False,
            output={},
            metadata=metadata or {},
            error=error_message
        )
    
    def _validate_output_schema(
        self,
        output: Dict[str, Any],
        required_fields: list
    ) -> bool:
        """
        Validate output contains required fields.
        
        Args:
            output: Output dictionary to validate
            required_fields: List of required field names
        
        Returns:
            True if valid, False otherwise
        """
        return all(field in output for field in required_fields)
