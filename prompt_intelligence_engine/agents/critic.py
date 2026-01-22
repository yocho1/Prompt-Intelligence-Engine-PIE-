"""
Critic Agent
Output evaluation and quality assurance.
"""

import json
from typing import Dict, Any
from .base_agent import BaseAgent, AgentResponse


class CriticAgent(BaseAgent):
    """
    Quality evaluation agent.
    
    Responsibilities:
    - Score output quality
    - Identify errors and weaknesses
    - Determine if regeneration needed
    - Provide actionable feedback
    """
    
    def __init__(self, llm_client, prompt_template_path: str):
        super().__init__(
            llm_client=llm_client,
            prompt_template_path=prompt_template_path,
            agent_name="critic"
        )
    
    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Evaluate output quality.
        
        Args:
            input_data: {
                "original_task": str or dict,
                "executor_output": dict,
                "evaluation_criteria": dict (optional),
                "passing_threshold": float (optional, default 0.7)
            }
        
        Returns:
            AgentResponse with evaluation results
        """
        try:
            # Validate input
            required_fields = ["original_task", "executor_output"]
            if not all(field in input_data for field in required_fields):
                return self._create_error_response(
                    f"Missing required fields. Need: {required_fields}"
                )
            
            original_task = input_data["original_task"]
            executor_output = input_data["executor_output"]
            evaluation_criteria = input_data.get("evaluation_criteria", {
                "accuracy": True,
                "completeness": True,
                "clarity": True,
                "policy_compliance": True,
                "format_validity": True
            })
            passing_threshold = input_data.get("passing_threshold", 0.7)
            
            # Create evaluation request
            user_content = self._format_evaluation_request(
                original_task,
                executor_output,
                evaluation_criteria,
                passing_threshold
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
                temperature=0.3,  # Low temperature for consistent evaluation
                max_tokens=2500,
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
            
            # Extract evaluation data
            evaluation_output = parsed_output.get("output", {})
            
            return AgentResponse(
                agent=self.agent_name,
                success=True,
                output=evaluation_output,
                metadata={
                    "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                    "latency_ms": llm_response.latency_ms,
                    "model": llm_response.model
                }
            )
        
        except Exception as e:
            return self._create_error_response(f"Unexpected error in critic: {str(e)}")
    
    def _format_evaluation_request(
        self,
        original_task: Any,
        executor_output: Dict[str, Any],
        evaluation_criteria: Dict[str, bool],
        passing_threshold: float
    ) -> str:
        """Format evaluation request for LLM."""
        request_data = {
            "original_task": original_task,
            "executor_output": executor_output,
            "evaluation_criteria": evaluation_criteria,
            "passing_threshold": passing_threshold
        }
        
        formatted = f"""Evaluate the quality of the following output:

Input:
{json.dumps(request_data, indent=2)}

Provide a rigorous evaluation following the output schema and scoring framework 
specified in your instructions. Be objective and actionable in your feedback.
"""
        return formatted
