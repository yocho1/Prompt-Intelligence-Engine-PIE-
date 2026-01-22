"""
Prompt Intelligence Engine (PIE)
A secure, self-optimizing, multi-agent prompt engineering platform.
"""

__version__ = "1.0.0"
__author__ = "PIE Development Team"

from .llm import OpenRouterClient, LLMResponse
from .agents import (
    PlannerAgent,
    ExecutorAgent,
    CriticAgent,
    RefinerAgent,
    SafetyAgent
)
from .core import (
    Orchestrator,
    InjectionDefenseSystem,
    Evaluator,
    PromptRegistry
)

__all__ = [
    "OpenRouterClient",
    "LLMResponse",
    "PlannerAgent",
    "ExecutorAgent",
    "CriticAgent",
    "RefinerAgent",
    "SafetyAgent",
    "Orchestrator",
    "InjectionDefenseSystem",
    "Evaluator",
    "PromptRegistry"
]
