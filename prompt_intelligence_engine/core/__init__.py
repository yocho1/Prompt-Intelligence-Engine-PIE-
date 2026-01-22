"""Core module exports for the Prompt Intelligence Engine."""

__all__ = [
    "InjectionDefenseSystem",
    "InjectionDetectionResult",
    "ThreatLevel",
    "Evaluator",
    "EvaluationResult",
    "PromptRegistry",
    "PromptVersion",
    "PromptMetrics",
    "PromptStatus",
    "Orchestrator",
    "ExecutionResult",
    "ExecutionLog",
]


def __getattr__(name):
    """Lazily import core components to avoid circular imports."""
    if name in {"InjectionDefenseSystem", "InjectionDetectionResult", "ThreatLevel"}:
        from .injection_defense import InjectionDefenseSystem, InjectionDetectionResult, ThreatLevel

        return {
            "InjectionDefenseSystem": InjectionDefenseSystem,
            "InjectionDetectionResult": InjectionDetectionResult,
            "ThreatLevel": ThreatLevel,
        }[name]

    if name in {"Evaluator", "EvaluationResult"}:
        from .evaluator import Evaluator, EvaluationResult

        return {"Evaluator": Evaluator, "EvaluationResult": EvaluationResult}[name]

    if name in {"PromptRegistry", "PromptVersion", "PromptMetrics", "PromptStatus"}:
        from .prompt_registry import PromptRegistry, PromptVersion, PromptMetrics, PromptStatus

        return {
            "PromptRegistry": PromptRegistry,
            "PromptVersion": PromptVersion,
            "PromptMetrics": PromptMetrics,
            "PromptStatus": PromptStatus,
        }[name]

    if name in {"Orchestrator", "ExecutionResult", "ExecutionLog"}:
        from .orchestrator import Orchestrator, ExecutionResult, ExecutionLog

        return {
            "Orchestrator": Orchestrator,
            "ExecutionResult": ExecutionResult,
            "ExecutionLog": ExecutionLog,
        }[name]

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
