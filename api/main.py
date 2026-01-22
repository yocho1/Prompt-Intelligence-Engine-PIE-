"""
FastAPI Backend for Prompt Intelligence Engine
REST API wrapping the orchestrator for web/client consumption.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from prompt_intelligence_engine import (
    Orchestrator,
    OpenRouterClient,
    InjectionDefenseSystem,
    PromptRegistry,
)
from prompt_intelligence_engine.llm import LLMResponse

# ============================================================================
# Application Setup
# ============================================================================

app = FastAPI(
    title="Prompt Intelligence Engine API",
    description="REST API for the Prompt Intelligence Engine (PIE)",
    version="1.0.0",
)

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================================
# Mock LLM Client (for demo/testing without API key)
# ============================================================================

class MockOpenRouterClient:
    """Lightweight mock that returns structured JSON for each agent."""

    def complete(self, *_, **kwargs):
        messages = kwargs.get("messages", [])
        system_content = messages[0]["content"] if messages else ""

        if "Planner Agent" in system_content:
            content = """{"agent":"planner","success":true,"output":{"intent":"Process user request","ambiguities":[],"subtasks":[{"id":1,"description":"Analyze and execute the request","dependencies":[],"estimated_complexity":"medium","required_tools":[]}],"execution_strategy":"sequential","risk_assessment":{"complexity_score":0.5,"clarity_score":0.9,"feasibility_score":1.0}},"metadata":{"tokens_used":100,"confidence":0.9,"reasoning":"Request received and analyzed"}}"""
        elif "Executor Agent" in system_content:
            content = """{"agent":"executor","success":true,"output":{"task_id":1,"result":"Task executed successfully. This is the completed output.","reasoning_trace":["Analyzed requirements","Executed task","Verified result"],"confidence":0.9},"metadata":{"tokens_used":150}}"""
        elif "Critic Agent" in system_content:
            content = """{"agent":"critic","success":true,"output":{"overall_score":0.85,"passed":true,"dimension_scores":{"accuracy":{"score":0.9,"reasoning":"Accurate output"},"completeness":{"score":0.85,"reasoning":"Complete response"},"clarity":{"score":0.9,"reasoning":"Clear and concise"},"policy_compliance":{"score":1.0,"reasoning":"Compliant"},"format_validity":{"score":0.8,"reasoning":"Valid format"}},"identified_issues":[],"regeneration_needed":false},"metadata":{"tokens_used":120}}"""
        elif "Safety Agent" in system_content:
            content = """{"agent":"safety","success":true,"output":{"approved":true,"sanitized_output":"Task executed successfully. This is the completed output.","security_assessment":{"injection_detected":false,"content_safety_score":1.0,"information_leak_risk":"none","policy_compliance":true},"violations_found":[],"modifications_made":[]},"metadata":{"tokens_used":80,"threat_level":"none"}}"""
        else:
            content = """{"success":true,"output":"Response generated"}"""

        return LLMResponse(
            content=content,
            model="mock-model",
            tokens_in=50,
            tokens_out=100,
            latency_ms=100,
            success=True,
        )


# ============================================================================
# Global Instances
# ============================================================================

try:
    llm_client = OpenRouterClient()
except ValueError:
    print("⚠️  OpenRouter API key not configured. Using mock client for demo.")
    llm_client = MockOpenRouterClient()

orchestrator = None
injection_defense = InjectionDefenseSystem(strict_mode=True)
prompt_registry = PromptRegistry(registry_path="api_prompt_registry.json")


def get_orchestrator():
    """Lazy initialize orchestrator."""
    global orchestrator
    if orchestrator is None:
        orchestrator = Orchestrator(
            llm_client=llm_client,
            prompt_dir="prompt_intelligence_engine/prompts",
            enable_logging=True
        )
    return orchestrator


# ============================================================================
# Request/Response Models
# ============================================================================

class ExecuteRequest(BaseModel):
    """Request to execute the orchestrator pipeline."""
    user_input: str
    context: Optional[Dict[str, Any]] = None


class ExecuteResponse(BaseModel):
    """Response from orchestrator execution."""
    success: bool
    output: Any
    error: Optional[str] = None
    metrics: Dict[str, Any]
    execution_logs: List[Dict[str, Any]]


class AnalyzeInjectionRequest(BaseModel):
    """Request to analyze input for injection attacks."""
    text: str


class AnalyzeInjectionResponse(BaseModel):
    """Response from injection analysis."""
    is_malicious: bool
    threat_level: str
    patterns_matched: List[str]
    confidence: float
    rejection_message: Optional[str] = None


class PromptVersionRequest(BaseModel):
    """Request to register a prompt version."""
    agent_name: str
    prompt_text: str
    description: Optional[str] = None
    tags: Optional[List[str]] = None


class PromptVersionResponse(BaseModel):
    """Response with prompt version details."""
    version_id: str
    agent_name: str
    status: str
    description: str
    metrics: Dict[str, Any]


class PromptComparisonRequest(BaseModel):
    """Request to compare prompt versions."""
    agent_name: str
    version_ids: List[str]


class PromptComparisonResponse(BaseModel):
    """Response with version comparison."""
    comparisons: Dict[str, Dict[str, Any]]


# ============================================================================
# Health & Info Endpoints
# ============================================================================

@app.get("/")
async def root():
    """API root endpoint."""
    return {
        "name": "Prompt Intelligence Engine API",
        "version": "1.0.0",
        "status": "operational",
        "endpoints": {
            "execute": "/execute",
            "analyze_injection": "/analyze/injection",
            "prompts": "/prompts",
            "health": "/health"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "llm_configured": llm_client is not None,
        "orchestrator_ready": orchestrator is not None
    }


# ============================================================================
# Orchestration Endpoints
# ============================================================================

@app.post("/execute", response_model=ExecuteResponse)
async def execute_pipeline(request: ExecuteRequest):
    """
    Execute the full PIE orchestration pipeline.
    
    - Sanitizes input
    - Plans execution
    - Executes task
    - Critiques output
    - Refines if needed
    - Final safety check
    
    Returns the final output and execution metrics.
    """
    try:
        # Check for obvious injection before pipeline
        injection_check = injection_defense.analyze(request.user_input)
        if injection_check.is_malicious:
            return ExecuteResponse(
                success=False,
                output=None,
                error="Input blocked: prompt injection detected",
                metrics={
                    "threat_level": injection_check.threat_level.value,
                    "patterns_detected": len(injection_check.patterns_matched)
                },
                execution_logs=[]
            )
        
        # Execute pipeline
        try:
            orchestrator = get_orchestrator()
            result = orchestrator.execute(
                user_input=request.user_input,
                context=request.context
            )
            
            # Format execution logs
            logs = []
            for log in result.logs:
                logs.append({
                    "timestamp": log.timestamp,
                    "agent": log.agent,
                    "action": log.action,
                    "success": log.success,
                    "tokens_used": log.tokens_used,
                    "latency_ms": log.latency_ms,
                    "details": log.details
                })
            
            return ExecuteResponse(
                success=result.success,
                output=result.output,
                error=result.error,
                metrics=result.metrics,
                execution_logs=logs
            )
        except Exception as orch_err:
            print(f"Orchestrator error: {str(orch_err)}")
            import traceback
            traceback.print_exc()
            return ExecuteResponse(
                success=False,
                output=None,
                error=f"Execution failed: {str(orch_err)}",
                metrics={},
                execution_logs=[]
            )
    
    except Exception as e:
        print(f"Execute endpoint error: {str(e)}")
        return ExecuteResponse(
            success=False,
            output=None,
            error=str(e),
            metrics={},
            execution_logs=[]
        )


# ============================================================================
# Security Endpoints
# ============================================================================

@app.post("/analyze/injection", response_model=AnalyzeInjectionResponse)
async def analyze_injection(request: AnalyzeInjectionRequest):
    """
    Analyze text for prompt injection attacks.
    
    Detects:
    - Instruction overrides
    - Role hijacking attempts
    - Prompt leakage requests
    - Encoding evasion
    - Context boundary violations
    """
    try:
        result = injection_defense.analyze(request.text)
        
        rejection = None
        if result.is_malicious:
            rejection = injection_defense.get_rejection_message(result)
        
        return AnalyzeInjectionResponse(
            is_malicious=result.is_malicious,
            threat_level=result.threat_level.value,
            patterns_matched=result.patterns_matched,
            confidence=result.confidence,
            rejection_message=rejection
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Prompt Registry Endpoints
# ============================================================================

@app.post("/prompts/register", response_model=PromptVersionResponse)
async def register_prompt(request: PromptVersionRequest):
    """Register a new prompt version."""
    try:
        version_id = prompt_registry.register_prompt(
            agent_name=request.agent_name,
            prompt_text=request.prompt_text,
            description=request.description or "",
            tags=request.tags or []
        )
        
        version = prompt_registry.get_prompt(request.agent_name, version_id)
        
        return PromptVersionResponse(
            version_id=version_id,
            agent_name=request.agent_name,
            status=version.status.value,
            description=version.description,
            metrics={
                "total_executions": version.metrics.total_executions,
                "success_rate": version.metrics.success_rate,
                "average_quality": version.metrics.average_quality_score,
                "average_latency_ms": version.metrics.average_latency_ms,
                "total_cost_usd": version.metrics.total_cost_usd
            }
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/prompts/{agent_name}")
async def list_prompts(agent_name: str):
    """List all prompt versions for an agent."""
    try:
        versions = prompt_registry.list_versions(agent_name)
        
        return {
            "agent_name": agent_name,
            "total_versions": len(versions),
            "versions": [
                {
                    "version_id": v.version_id,
                    "status": v.status.value,
                    "description": v.description,
                    "created_at": v.created_at,
                    "metrics": {
                        "executions": v.metrics.total_executions,
                        "quality": v.metrics.average_quality_score
                    }
                }
                for v in versions
            ]
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/prompts/compare", response_model=PromptComparisonResponse)
async def compare_prompts(request: PromptComparisonRequest):
    """Compare metrics across multiple prompt versions."""
    try:
        comparison = prompt_registry.compare_versions(
            request.agent_name,
            request.version_ids
        )
        
        return PromptComparisonResponse(comparisons=comparison)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/prompts/{agent_name}/best")
async def get_best_prompt(
    agent_name: str,
    metric: str = "quality_score",
    min_executions: int = 1
):
    """Get best performing prompt version by metric."""
    try:
        best = prompt_registry.get_best_version(
            agent_name,
            metric=metric,
            min_executions=min_executions
        )
        
        if not best:
            return {
                "version_id": None,
                "agent_name": agent_name,
                "status": None,
                "metric": metric,
                "value": 0,
                "metrics": {
                    "executions": 0,
                    "success_rate": 0,
                    "quality": 0,
                    "latency_ms": 0,
                    "cost_usd": 0
                }
            }
        
        return {
            "version_id": best.version_id,
            "agent_name": best.agent_name,
            "status": best.status.value,
            "metric": metric,
            "value": getattr(best.metrics, f"average_{metric}", best.metrics.average_quality_score),
            "metrics": {
                "executions": best.metrics.total_executions,
                "success_rate": best.metrics.success_rate,
                "quality": best.metrics.average_quality_score,
                "latency_ms": best.metrics.average_latency_ms,
                "cost_usd": best.metrics.total_cost_usd
            }
        }
    
    except Exception as e:
        print(f"Error in get_best_prompt: {str(e)}")
        return {"error": str(e), "agent_name": agent_name}


@app.post("/prompts/{agent_name}/{version_id}/metrics")
async def update_prompt_metrics(
    agent_name: str,
    version_id: str,
    quality_score: Optional[float] = None,
    tokens_in: int = 0,
    tokens_out: int = 0,
    latency_ms: float = 0.0,
    success: bool = True,
    cost_usd: float = 0.0
):
    """Update metrics for a prompt version."""
    try:
        prompt_registry.update_metrics(
            agent_name,
            version_id,
            quality_score=quality_score,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            latency_ms=latency_ms,
            success=success,
            cost_usd=cost_usd
        )
        
        version = prompt_registry.get_prompt(agent_name, version_id)
        
        return {
            "version_id": version_id,
            "agent_name": agent_name,
            "metrics": {
                "total_executions": version.metrics.total_executions,
                "success_rate": version.metrics.success_rate,
                "average_quality": version.metrics.average_quality_score,
                "average_latency_ms": version.metrics.average_latency_ms,
                "total_cost_usd": version.metrics.total_cost_usd
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Run
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
