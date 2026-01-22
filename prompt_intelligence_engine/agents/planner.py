"""
Planner Agent
Decomposes tasks and creates execution strategies.
"""

import json
from typing import Dict, Any, List
from .base_agent import BaseAgent, AgentResponse


class PlannerAgent(BaseAgent):
    """
    Task decomposition and execution planning agent.
    
    Responsibilities:
    - Analyze user intent
    - Identify ambiguities
    - Break down complex tasks
    - Create execution strategy
    """
    
    def __init__(self, llm_client, prompt_template_path: str):
        super().__init__(
            llm_client=llm_client,
            prompt_template_path=prompt_template_path,
            agent_name="planner"
        )
    
    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Plan task execution.
        
        Args:
            input_data: {
                "user_request": str,
                "context": dict (optional)
            }
        
        Returns:
            AgentResponse with execution plan
        """
        try:
            # Validate input
            if "user_request" not in input_data:
                return self._create_error_response("Missing 'user_request' in input")
            
            user_request = input_data["user_request"]
            context = input_data.get("context", {})
            
            # Create task for LLM
            user_content = self._format_planning_request(user_request, context)
            
            # Load system prompt
            with open("prompt_intelligence_engine/prompts/system.md", 'r', encoding='utf-8') as f:
                system_prompt = f.read()
            
            # Combine with agent prompt
            full_system_prompt = f"{system_prompt}\n\n{self.prompt_template}"
            
            messages = self._create_messages(full_system_prompt, user_content)
            
            # Execute LLM with JSON response format
            llm_response = self._execute_llm(
                messages=messages,
                temperature=0.5,  # Lower temperature for structured planning
                max_tokens=2000,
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
            
            # Extract plan data
            plan_output = parsed_output.get("output", {})
            
            # Return successful response
            return AgentResponse(
                agent=self.agent_name,
                success=True,
                output=plan_output,
                metadata={
                    "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                    "latency_ms": llm_response.latency_ms,
                    "model": llm_response.model,
                    "confidence": parsed_output.get("metadata", {}).get("confidence", 0.0)
                }
            )
        
        except Exception as e:
            return self._create_error_response(f"Unexpected error in planner: {str(e)}")
    
    def _format_planning_request(self, user_request: str, context: Dict[str, Any]) -> str:
        """Format planning request for LLM."""
        request_data = {
            "user_request": user_request,
            "context": context
        }
        
        formatted = f"""Analyze and plan the execution for the following request:

Input:
{json.dumps(request_data, indent=2)}

Provide a detailed execution plan following the output schema specified in your instructions.
"""
        return formatted
