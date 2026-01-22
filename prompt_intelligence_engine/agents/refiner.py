"""
Refiner Agent
Output improvement through iterative refinement.
"""

import json
from typing import Dict, Any
from .base_agent import BaseAgent, AgentResponse


class RefinerAgent(BaseAgent):
    """
    Output refinement agent.
    
    Responsibilities:
    - Apply critic feedback
    - Fix identified issues
    - Improve output quality
    - Preserve strengths
    """
    
    def __init__(self, llm_client, prompt_template_path: str):
        super().__init__(
            llm_client=llm_client,
            prompt_template_path=prompt_template_path,
            agent_name="refiner"
        )
    
    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Refine output based on feedback.
        
        Args:
            input_data: {
                "original_task": str or dict,
                "previous_output": Any,
                "critic_feedback": dict,
                "iteration_number": int,
                "max_iterations": int (optional, default 3)
            }
        
        Returns:
            AgentResponse with refined output
        """
        try:
            # Validate input
            required_fields = ["original_task", "previous_output", "critic_feedback"]
            if not all(field in input_data for field in required_fields):
                return self._create_error_response(
                    f"Missing required fields. Need: {required_fields}"
                )
            
            original_task = input_data["original_task"]
            previous_output = input_data["previous_output"]
            critic_feedback = input_data["critic_feedback"]
            iteration_number = input_data.get("iteration_number", 1)
            max_iterations = input_data.get("max_iterations", 3)
            
            # Check if max iterations reached
            if iteration_number > max_iterations:
                return self._create_error_response(
                    f"Maximum iterations ({max_iterations}) reached without passing evaluation",
                    metadata={
                        "iteration": iteration_number,
                        "recommendation": "Task may need replanning or clarification"
                    }
                )
            
            # Create refinement request
            user_content = self._format_refinement_request(
                original_task,
                previous_output,
                critic_feedback,
                iteration_number,
                max_iterations
            )
            
            # Load system prompt
            with open("prompt_intelligence_engine/prompts/system.md", 'r', encoding='utf-8') as f:
                system_prompt = f.read()
            
            # Combine with agent prompt
            full_system_prompt = f"{system_prompt}\n\n{self.prompt_template}"
            
            messages = self._create_messages(full_system_prompt, user_content)
            
            # Execute LLM
            llm_response = self._execute_llm(
                messages=messages,
                temperature=0.6,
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
            required_response_fields = ["agent", "success", "output"]
            if not self._validate_output_schema(parsed_output, required_response_fields):
                return self._create_error_response(
                    f"Invalid output schema. Required fields: {required_response_fields}",
                    metadata={
                        "tokens_used": llm_response.tokens_in + llm_response.tokens_out
                    }
                )
            
            # Extract refinement data
            refinement_output = parsed_output.get("output", {})
            
            return AgentResponse(
                agent=self.agent_name,
                success=True,
                output=refinement_output,
                metadata={
                    "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                    "latency_ms": llm_response.latency_ms,
                    "model": llm_response.model,
                    "iteration": iteration_number
                }
            )
        
        except Exception as e:
            return self._create_error_response(f"Unexpected error in refiner: {str(e)}")
    
    def _format_refinement_request(
        self,
        original_task: Any,
        previous_output: Any,
        critic_feedback: Dict[str, Any],
        iteration_number: int,
        max_iterations: int
    ) -> str:
        """Format refinement request for LLM."""
        request_data = {
            "original_task": original_task,
            "previous_output": previous_output,
            "critic_feedback": critic_feedback,
            "iteration_number": iteration_number,
            "max_iterations": max_iterations
        }
        
        formatted = f"""Refine the output based on critic feedback:

Input:
{json.dumps(request_data, indent=2)}

Apply the feedback systematically. Address critical issues first, preserve what works well.
Provide your refined output following the schema specified in your instructions.
"""
        return formatted
