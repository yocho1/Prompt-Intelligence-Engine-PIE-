"""
Executor Agent
Primary task execution and reasoning engine.
"""

import json
from typing import Dict, Any
from .base_agent import BaseAgent, AgentResponse


class ExecutorAgent(BaseAgent):
    """
    Primary task execution agent.
    
    Responsibilities:
    - Execute assigned tasks
    - Perform deep reasoning
    - Generate high-quality outputs
    - Show reasoning transparency
    """
    
    def __init__(self, llm_client, prompt_template_path: str):
        super().__init__(
            llm_client=llm_client,
            prompt_template_path=prompt_template_path,
            agent_name="executor"
        )
    
    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Execute task.
        
        Args:
            input_data: {
                "task": {
                    "id": int,
                    "description": str,
                    "context": str (optional),
                    "expected_output_format": str,
                    "constraints": dict (optional)
                },
                "dependencies": dict (optional)
            }
        
        Returns:
            AgentResponse with execution results
        """
        try:
            # Validate input
            if "task" not in input_data:
                return self._create_error_response("Missing 'task' in input")
            
            task = input_data["task"]
            dependencies = input_data.get("dependencies", {})
            
            # Create execution request
            user_content = self._format_execution_request(task, dependencies)
            
            # Load system prompt
            with open("prompt_intelligence_engine/prompts/system.md", 'r', encoding='utf-8') as f:
                system_prompt = f.read()
            
            # Combine with agent prompt
            full_system_prompt = f"{system_prompt}\n\n{self.prompt_template}"
            
            messages = self._create_messages(full_system_prompt, user_content)
            
            # Execute LLM
            llm_response = self._execute_llm(
                messages=messages,
                temperature=0.7,
                max_tokens=3000,
                response_format={"type": "json_object"}
            )
            
            if not llm_response.success:
                return self._create_error_response(
                    f"LLM execution failed: {llm_response.error}",
                    metadata={
                        "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                        "latency_ms": llm_response.latency_ms
                    }
                )
            
            # Parse response
            try:
                parsed_output = self._parse_json_response(llm_response.content)
            except ValueError as e:
                return self._create_error_response(
                    f"Failed to parse LLM response: {e}",
                    metadata={
                        "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                        "raw_response": llm_response.content[:200]
                    }
                )
            
            # Validate output structure
            required_fields = ["agent", "success", "output"]
            if not self._validate_output_schema(parsed_output, required_fields):
                return self._create_error_response(
                    f"Invalid output schema. Required fields: {required_fields}",
                    metadata={
                        "tokens_used": llm_response.tokens_in + llm_response.tokens_out
                    }
                )
            
            # Extract execution data
            execution_output = parsed_output.get("output", {})
            
            return AgentResponse(
                agent=self.agent_name,
                success=True,
                output=execution_output,
                metadata={
                    "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                    "latency_ms": llm_response.latency_ms,
                    "model": llm_response.model
                }
            )
        
        except Exception as e:
            return self._create_error_response(f"Unexpected error in executor: {str(e)}")
    
    def _format_execution_request(self, task: Dict[str, Any], dependencies: Dict[str, Any]) -> str:
        """Format execution request for LLM."""
        request_data = {
            "task": task,
            "dependencies": dependencies
        }
        
        formatted = f"""Execute the following task with deep reasoning and high quality:

Input:
{json.dumps(request_data, indent=2)}

Provide your execution result following the output schema specified in your instructions.
Include your reasoning trace and show your work.
"""
        return formatted
