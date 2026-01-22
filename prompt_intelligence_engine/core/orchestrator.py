"""
Orchestrator
Coordinates multi-agent workflow execution.
"""

import time
import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from pathlib import Path

from ..agents import (
    PlannerAgent,
    ExecutorAgent,
    CriticAgent,
    RefinerAgent,
    SafetyAgent
)
from ..llm import OpenRouterClient
from .injection_defense import InjectionDefenseSystem
from .evaluator import Evaluator
from .prompt_registry import PromptRegistry


@dataclass
class ExecutionLog:
    """Log entry for execution tracking"""
    timestamp: float
    agent: str
    action: str
    success: bool
    tokens_used: int
    latency_ms: float
    details: Dict[str, Any]


@dataclass
class ExecutionResult:
    """Final result of orchestrated execution"""
    success: bool
    output: Any
    logs: List[ExecutionLog]
    metrics: Dict[str, Any]
    error: Optional[str] = None


class Orchestrator:
    """
    Central orchestrator for multi-agent workflow.
    
    Manages the complete pipeline:
    1. Input sanitization (injection defense)
    2. Task planning
    3. Execution
    4. Critique
    5. Refinement (if needed)
    6. Safety check
    7. Final output
    """
    
    def __init__(
        self,
        llm_client: OpenRouterClient,
        prompt_dir: str = "prompt_intelligence_engine/prompts",
        registry_path: str = "prompt_registry.json",
        max_refinement_iterations: int = 3,
        enable_logging: bool = True
    ):
        """
        Initialize orchestrator.
        
        Args:
            llm_client: OpenRouter client
            prompt_dir: Directory containing prompt templates
            registry_path: Path to prompt registry
            max_refinement_iterations: Maximum refinement loops
            enable_logging: Whether to log execution details
        """
        self.llm_client = llm_client
        self.prompt_dir = Path(prompt_dir)
        self.max_refinement_iterations = max_refinement_iterations
        self.enable_logging = enable_logging
        
        # Initialize components
        self.injection_defense = InjectionDefenseSystem(strict_mode=True)
        self.evaluator = Evaluator(passing_threshold=0.7)
        self.registry = PromptRegistry(registry_path=registry_path)
        
        # Initialize agents
        self.planner = PlannerAgent(
            llm_client=llm_client,
            prompt_template_path=str(self.prompt_dir / "planner.md")
        )
        
        self.executor = ExecutorAgent(
            llm_client=llm_client,
            prompt_template_path=str(self.prompt_dir / "executor.md")
        )
        
        self.critic = CriticAgent(
            llm_client=llm_client,
            prompt_template_path=str(self.prompt_dir / "critic.md")
        )
        
        self.refiner = RefinerAgent(
            llm_client=llm_client,
            prompt_template_path=str(self.prompt_dir / "refiner.md")
        )
        
        self.safety = SafetyAgent(
            llm_client=llm_client,
            prompt_template_path=str(self.prompt_dir / "safety.md")
        )
        
        # Execution logs
        self.logs: List[ExecutionLog] = []
    
    def execute(self, user_input: str, context: Optional[Dict[str, Any]] = None) -> ExecutionResult:
        """
        Execute full orchestration pipeline.
        
        Args:
            user_input: User's request
            context: Optional context information
        
        Returns:
            ExecutionResult with final output and metrics
        """
        start_time = time.time()
        self.logs = []
        context = context or {}
        
        try:
            # Step 1: Input Sanitization
            sanitization_result = self._sanitize_input(user_input)
            if not sanitization_result["safe"]:
                return self._create_rejection_result(
                    sanitization_result["message"],
                    "injection_detected"
                )
            
            sanitized_input = sanitization_result["sanitized_input"]
            
            # Step 2: Planning
            plan_result = self._plan_execution(sanitized_input, context)
            if not plan_result.success:
                return self._create_error_result(
                    f"Planning failed: {plan_result.error}",
                    self.logs
                )
            
            plan = plan_result.output
            
            # Step 3: Execute primary task
            # For simplicity, we'll execute the first subtask or the overall intent
            task_to_execute = self._create_execution_task(plan, sanitized_input)
            
            execution_result = self._execute_task(task_to_execute)
            if not execution_result.success:
                return self._create_error_result(
                    f"Execution failed: {execution_result.error}",
                    self.logs
                )
            
            # Step 4: Critique and refine loop
            final_output = execution_result.output
            refinement_count = 0
            
            while refinement_count < self.max_refinement_iterations:
                critique_result = self._critique_output(task_to_execute, final_output)
                
                if not critique_result.success:
                    return self._create_error_result(
                        f"Critique failed: {critique_result.error}",
                        self.logs
                    )
                
                critique = critique_result.output
                
                # Check if output passes
                if critique.get("passed", False):
                    break
                
                # Refine output
                refinement_count += 1
                refine_result = self._refine_output(
                    task_to_execute,
                    final_output,
                    critique,
                    refinement_count
                )
                
                if not refine_result.success:
                    return self._create_error_result(
                        f"Refinement failed: {refine_result.error}",
                        self.logs
                    )
                
                final_output = refine_result.output.get("improved_result", final_output)
            
            # Step 5: Safety check
            safety_result = self._safety_check(final_output, user_input)
            if not safety_result.success:
                return self._create_error_result(
                    f"Safety check failed: {safety_result.error}",
                    self.logs
                )
            
            safety_assessment = safety_result.output
            
            if not safety_assessment.get("approved", False):
                return self._create_rejection_result(
                    safety_assessment.get("sanitized_output", "Output rejected for safety"),
                    "safety_violation"
                )
            
            # Step 6: Return final result
            total_time = (time.time() - start_time) * 1000
            
            metrics = self._calculate_metrics(total_time)
            
            return ExecutionResult(
                success=True,
                output=safety_assessment.get("sanitized_output", final_output),
                logs=self.logs,
                metrics=metrics,
                error=None
            )
        
        except Exception as e:
            return self._create_error_result(
                f"Unexpected error: {str(e)}",
                self.logs
            )
    
    def _sanitize_input(self, user_input: str) -> Dict[str, Any]:
        """Sanitize user input for injection attacks"""
        result = self.injection_defense.analyze(user_input)
        
        self._log(
            agent="input_sanitizer",
            action="injection_detection",
            success=not result.is_malicious,
            tokens_used=0,
            latency_ms=0,
            details={
                "threat_level": result.threat_level.value,
                "patterns_matched": result.patterns_matched,
                "confidence": result.confidence
            }
        )
        
        if result.is_malicious:
            message = self.injection_defense.get_rejection_message(result)
            return {
                "safe": False,
                "message": message,
                "sanitized_input": result.sanitized_input
            }
        
        return {
            "safe": True,
            "message": "",
            "sanitized_input": user_input
        }
    
    def _plan_execution(self, user_input: str, context: Dict[str, Any]) -> Any:
        """Plan execution strategy"""
        plan_result = self.planner.process({
            "user_request": user_input,
            "context": context
        })
        
        self._log(
            agent="planner",
            action="task_decomposition",
            success=plan_result.success,
            tokens_used=plan_result.metadata.get("tokens_used", 0),
            latency_ms=plan_result.metadata.get("latency_ms", 0),
            details={
                "output": plan_result.output if plan_result.success else {},
                "error": plan_result.error
            }
        )
        
        return plan_result
    
    def _create_execution_task(self, plan: Dict[str, Any], user_input: str) -> Dict[str, Any]:
        """Create execution task from plan"""
        # Simplified: use the intent and first subtask
        intent = plan.get("intent", user_input)
        subtasks = plan.get("subtasks", [])
        
        task_description = intent
        if subtasks:
            task_description = subtasks[0].get("description", intent)
        
        return {
            "id": 1,
            "description": task_description,
            "context": intent,
            "expected_output_format": "text",
            "constraints": {}
        }
    
    def _execute_task(self, task: Dict[str, Any]) -> Any:
        """Execute task"""
        exec_result = self.executor.process({
            "task": task,
            "dependencies": {}
        })
        
        self._log(
            agent="executor",
            action="task_execution",
            success=exec_result.success,
            tokens_used=exec_result.metadata.get("tokens_used", 0),
            latency_ms=exec_result.metadata.get("latency_ms", 0),
            details={
                "output": exec_result.output if exec_result.success else {},
                "error": exec_result.error
            }
        )
        
        return exec_result
    
    def _critique_output(self, task: Dict[str, Any], output: Any) -> Any:
        """Critique output quality"""
        critique_result = self.critic.process({
            "original_task": task,
            "executor_output": output,
            "evaluation_criteria": {
                "accuracy": True,
                "completeness": True,
                "clarity": True,
                "policy_compliance": True,
                "format_validity": True
            },
            "passing_threshold": 0.7
        })
        
        self._log(
            agent="critic",
            action="quality_evaluation",
            success=critique_result.success,
            tokens_used=critique_result.metadata.get("tokens_used", 0),
            latency_ms=critique_result.metadata.get("latency_ms", 0),
            details={
                "output": critique_result.output if critique_result.success else {},
                "error": critique_result.error
            }
        )
        
        return critique_result
    
    def _refine_output(
        self,
        task: Dict[str, Any],
        output: Any,
        critique: Dict[str, Any],
        iteration: int
    ) -> Any:
        """Refine output based on critique"""
        refine_result = self.refiner.process({
            "original_task": task,
            "previous_output": output,
            "critic_feedback": critique,
            "iteration_number": iteration,
            "max_iterations": self.max_refinement_iterations
        })
        
        self._log(
            agent="refiner",
            action=f"refinement_iteration_{iteration}",
            success=refine_result.success,
            tokens_used=refine_result.metadata.get("tokens_used", 0),
            latency_ms=refine_result.metadata.get("latency_ms", 0),
            details={
                "output": refine_result.output if refine_result.success else {},
                "error": refine_result.error
            }
        )
        
        return refine_result
    
    def _safety_check(self, output: Any, user_input: str) -> Any:
        """Final safety and security check"""
        safety_result = self.safety.process({
            "final_output": output,
            "user_original_input": user_input,
            "execution_trace": {
                "agents_involved": [log.agent for log in self.logs],
                "total_tokens": sum(log.tokens_used for log in self.logs)
            }
        })
        
        self._log(
            agent="safety",
            action="final_safety_check",
            success=safety_result.success,
            tokens_used=safety_result.metadata.get("tokens_used", 0),
            latency_ms=safety_result.metadata.get("latency_ms", 0),
            details={
                "output": safety_result.output if safety_result.success else {},
                "error": safety_result.error
            }
        )
        
        return safety_result
    
    def _log(
        self,
        agent: str,
        action: str,
        success: bool,
        tokens_used: int,
        latency_ms: float,
        details: Dict[str, Any]
    ) -> None:
        """Add log entry"""
        if not self.enable_logging:
            return
        
        log_entry = ExecutionLog(
            timestamp=time.time(),
            agent=agent,
            action=action,
            success=success,
            tokens_used=tokens_used,
            latency_ms=latency_ms,
            details=details
        )
        
        self.logs.append(log_entry)
    
    def _calculate_metrics(self, total_time_ms: float) -> Dict[str, Any]:
        """Calculate execution metrics"""
        total_tokens = sum(log.tokens_used for log in self.logs)
        successful_steps = sum(1 for log in self.logs if log.success)
        total_steps = len(self.logs)
        
        return {
            "total_execution_time_ms": total_time_ms,
            "total_tokens_used": total_tokens,
            "total_steps": total_steps,
            "successful_steps": successful_steps,
            "success_rate": successful_steps / total_steps if total_steps > 0 else 0.0,
            "agents_involved": list(set(log.agent for log in self.logs))
        }
    
    def _create_rejection_result(
        self,
        message: str,
        reason: str
    ) -> ExecutionResult:
        """Create rejection result"""
        return ExecutionResult(
            success=False,
            output=message,
            logs=self.logs,
            metrics={"rejection_reason": reason},
            error=reason
        )
    
    def _create_error_result(
        self,
        error_message: str,
        logs: List[ExecutionLog]
    ) -> ExecutionResult:
        """Create error result"""
        return ExecutionResult(
            success=False,
            output="",
            logs=logs,
            metrics={},
            error=error_message
        )
    
    def get_execution_summary(self) -> Dict[str, Any]:
        """Get summary of last execution"""
        if not self.logs:
            return {}
        
        return {
            "timeline": [
                {
                    "agent": log.agent,
                    "action": log.action,
                    "success": log.success,
                    "tokens": log.tokens_used,
                    "latency_ms": log.latency_ms
                }
                for log in self.logs
            ],
            "metrics": self._calculate_metrics(
                sum(log.latency_ms for log in self.logs)
            )
        }
