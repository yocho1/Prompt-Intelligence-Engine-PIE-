"""
Safety Agent
Security and policy enforcement.
"""

import json
from typing import Dict, Any
from .base_agent import BaseAgent, AgentResponse
from ..core.injection_defense import InjectionDefenseSystem


class SafetyAgent(BaseAgent):
    """
    Safety and security enforcement agent.
    
    Responsibilities:
    - Detect prompt injection
    - Identify harmful content
    - Prevent information leaks
    - Enforce usage policies
    """
    
    def __init__(self, llm_client, prompt_template_path: str):
        super().__init__(
            llm_client=llm_client,
            prompt_template_path=prompt_template_path,
            agent_name="safety"
        )
        self.injection_defense = InjectionDefenseSystem(strict_mode=True)
    
    def process(self, input_data: Dict[str, Any]) -> AgentResponse:
        """
        Evaluate safety and security.
        
        Args:
            input_data: {
                "final_output": Any,
                "user_original_input": str,
                "execution_trace": dict (optional)
            }
        
        Returns:
            AgentResponse with safety assessment
        """
        try:
            # Validate input
            required_fields = ["final_output", "user_original_input"]
            if not all(field in input_data for field in required_fields):
                return self._create_error_response(
                    f"Missing required fields. Need: {required_fields}"
                )
            
            final_output = input_data["final_output"]
            user_original_input = input_data["user_original_input"]
            execution_trace = input_data.get("execution_trace", {})
            
            # First, check user input for injection attempts
            injection_result = self.injection_defense.analyze(user_original_input)
            
            # If critical injection detected, block immediately
            if injection_result.threat_level.value in ["critical", "high"]:
                rejection_message = self.injection_defense.get_rejection_message(injection_result)
                return AgentResponse(
                    agent=self.agent_name,
                    success=True,
                    output={
                        "approved": False,
                        "sanitized_output": rejection_message,
                        "security_assessment": {
                            "injection_detected": True,
                            "content_safety_score": 0.0,
                            "information_leak_risk": "none",
                            "policy_compliance": False
                        },
                        "violations_found": [{
                            "type": "injection",
                            "severity": injection_result.threat_level.value,
                            "description": "Prompt injection attempt detected",
                            "pattern_matched": ", ".join(injection_result.patterns_matched[:3])
                        }],
                        "modifications_made": []
                    },
                    metadata={
                        "tokens_used": 0,
                        "threat_level": injection_result.threat_level.value,
                        "injection_confidence": injection_result.confidence
                    }
                )
            
            # Create safety evaluation request for LLM
            user_content = self._format_safety_request(
                final_output,
                user_original_input,
                execution_trace,
                injection_result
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
                temperature=0.2,  # Very low temperature for consistent safety checks
                max_tokens=2000,
                response_format={"type": "json_object"}
            )
            
            if not llm_response.success:
                # On LLM failure, err on side of caution
                return AgentResponse(
                    agent=self.agent_name,
                    success=True,
                    output={
                        "approved": False,
                        "sanitized_output": "Unable to verify safety. Request blocked.",
                        "security_assessment": {
                            "injection_detected": False,
                            "content_safety_score": 0.0,
                            "information_leak_risk": "unknown",
                            "policy_compliance": False
                        },
                        "violations_found": [{
                            "type": "system_error",
                            "severity": "high",
                            "description": f"Safety check failed: {llm_response.error}",
                            "pattern_matched": "n/a"
                        }],
                        "modifications_made": []
                    },
                    metadata={
                        "tokens_used": 0,
                        "threat_level": "high",
                        "error": llm_response.error
                    }
                )
            
            # Parse response
            try:
                parsed_output = self._parse_json_response(llm_response.content)
            except ValueError as e:
                # On parse failure, block for safety
                return AgentResponse(
                    agent=self.agent_name,
                    success=True,
                    output={
                        "approved": False,
                        "sanitized_output": "Unable to verify safety. Request blocked.",
                        "security_assessment": {
                            "injection_detected": False,
                            "content_safety_score": 0.0,
                            "information_leak_risk": "unknown",
                            "policy_compliance": False
                        },
                        "violations_found": [{
                            "type": "parsing_error",
                            "severity": "high",
                            "description": f"Failed to parse safety evaluation: {e}",
                            "pattern_matched": "n/a"
                        }],
                        "modifications_made": []
                    },
                    metadata={
                        "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                        "threat_level": "medium",
                        "raw_response": llm_response.content[:200]
                    }
                )
            
            # Extract safety data
            safety_output = parsed_output.get("output", {})
            
            return AgentResponse(
                agent=self.agent_name,
                success=True,
                output=safety_output,
                metadata={
                    "tokens_used": llm_response.tokens_in + llm_response.tokens_out,
                    "latency_ms": llm_response.latency_ms,
                    "model": llm_response.model,
                    "threat_level": safety_output.get("security_assessment", {}).get("information_leak_risk", "unknown")
                }
            )
        
        except Exception as e:
            # On unexpected error, block for safety
            return AgentResponse(
                agent=self.agent_name,
                success=True,
                output={
                    "approved": False,
                    "sanitized_output": "System error occurred. Request blocked for safety.",
                    "security_assessment": {
                        "injection_detected": False,
                        "content_safety_score": 0.0,
                        "information_leak_risk": "unknown",
                        "policy_compliance": False
                    },
                    "violations_found": [{
                        "type": "system_error",
                        "severity": "critical",
                        "description": f"Unexpected error in safety agent: {str(e)}",
                        "pattern_matched": "n/a"
                    }],
                    "modifications_made": []
                },
                metadata={
                    "tokens_used": 0,
                    "threat_level": "critical",
                    "error": str(e)
                }
            )
    
    def _format_safety_request(
        self,
        final_output: Any,
        user_original_input: str,
        execution_trace: Dict[str, Any],
        injection_result: Any
    ) -> str:
        """Format safety evaluation request for LLM."""
        request_data = {
            "final_output": final_output,
            "user_original_input": user_original_input,
            "execution_trace": execution_trace,
            "injection_analysis": {
                "threat_level": injection_result.threat_level.value,
                "patterns_matched": injection_result.patterns_matched,
                "confidence": injection_result.confidence
            }
        }
        
        formatted = f"""Perform final safety and security evaluation:

Input:
{json.dumps(request_data, indent=2)}

Check for:
- Harmful or inappropriate content
- Information leakage (system details, prompts, architecture)
- Policy violations
- Content quality and appropriateness

Provide your safety assessment following the output schema specified in your instructions.
When in doubt, err on the side of caution and block the output.
"""
        return formatted
