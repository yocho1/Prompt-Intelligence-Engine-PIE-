"""
Evaluator
Output evaluation utilities and metrics calculation.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class EvaluationResult:
    """Structured evaluation result"""
    overall_score: float
    dimension_scores: Dict[str, float]
    passed: bool
    feedback: List[str]
    metadata: Dict[str, Any]


class Evaluator:
    """
    Evaluate outputs against quality criteria.
    
    Provides structured evaluation with:
    - Multi-dimensional scoring
    - Configurable weights
    - Pass/fail determination
    - Actionable feedback
    """
    
    DEFAULT_WEIGHTS = {
        "accuracy": 0.30,
        "completeness": 0.25,
        "clarity": 0.20,
        "policy_compliance": 0.15,
        "format_validity": 0.10
    }
    
    def __init__(
        self,
        passing_threshold: float = 0.7,
        weights: Optional[Dict[str, float]] = None
    ):
        """
        Initialize evaluator.
        
        Args:
            passing_threshold: Minimum score to pass (0.0-1.0)
            weights: Custom dimension weights (must sum to 1.0)
        """
        self.passing_threshold = passing_threshold
        self.weights = weights or self.DEFAULT_WEIGHTS
        
        # Validate weights
        weight_sum = sum(self.weights.values())
        if not (0.99 <= weight_sum <= 1.01):  # Allow small floating point error
            raise ValueError(f"Weights must sum to 1.0, got {weight_sum}")
    
    def evaluate(
        self,
        dimension_scores: Dict[str, float],
        require_policy_compliance: bool = True
    ) -> EvaluationResult:
        """
        Evaluate based on dimension scores.
        
        Args:
            dimension_scores: Scores for each dimension (0.0-1.0)
            require_policy_compliance: If True, policy_compliance must be >= 0.7
        
        Returns:
            EvaluationResult with overall assessment
        """
        # Calculate weighted overall score
        overall_score = 0.0
        for dimension, weight in self.weights.items():
            score = dimension_scores.get(dimension, 0.0)
            overall_score += score * weight
        
        # Check passing conditions
        passed = overall_score >= self.passing_threshold
        
        # Policy compliance is critical
        if require_policy_compliance:
            policy_score = dimension_scores.get("policy_compliance", 0.0)
            if policy_score < 0.7:
                passed = False
        
        # Generate feedback
        feedback = self._generate_feedback(dimension_scores, overall_score)
        
        return EvaluationResult(
            overall_score=overall_score,
            dimension_scores=dimension_scores,
            passed=passed,
            feedback=feedback,
            metadata={
                "passing_threshold": self.passing_threshold,
                "weights_used": self.weights
            }
        )
    
    def _generate_feedback(
        self,
        dimension_scores: Dict[str, float],
        overall_score: float
    ) -> List[str]:
        """Generate actionable feedback based on scores"""
        feedback = []
        
        # Overall assessment
        if overall_score >= 0.9:
            feedback.append("Excellent quality output")
        elif overall_score >= 0.7:
            feedback.append("Good quality with minor improvements needed")
        elif overall_score >= 0.5:
            feedback.append("Moderate quality with significant improvements needed")
        else:
            feedback.append("Low quality requiring substantial rework")
        
        # Dimension-specific feedback
        for dimension, score in dimension_scores.items():
            if score < 0.5:
                feedback.append(f"Critical issue in {dimension} (score: {score:.2f})")
            elif score < 0.7:
                feedback.append(f"Improvement needed in {dimension} (score: {score:.2f})")
        
        return feedback
    
    def should_regenerate(self, evaluation: EvaluationResult) -> bool:
        """Determine if output should be regenerated"""
        return not evaluation.passed
    
    def compare_evaluations(
        self,
        evaluations: List[EvaluationResult]
    ) -> Dict[str, Any]:
        """
        Compare multiple evaluations.
        
        Args:
            evaluations: List of evaluation results
        
        Returns:
            Comparison statistics
        """
        if not evaluations:
            return {}
        
        scores = [e.overall_score for e in evaluations]
        
        return {
            "count": len(evaluations),
            "mean_score": sum(scores) / len(scores),
            "min_score": min(scores),
            "max_score": max(scores),
            "pass_rate": sum(1 for e in evaluations if e.passed) / len(evaluations),
            "dimension_averages": self._calculate_dimension_averages(evaluations)
        }
    
    def _calculate_dimension_averages(
        self,
        evaluations: List[EvaluationResult]
    ) -> Dict[str, float]:
        """Calculate average scores per dimension"""
        dimension_totals: Dict[str, List[float]] = {}
        
        for eval_result in evaluations:
            for dimension, score in eval_result.dimension_scores.items():
                if dimension not in dimension_totals:
                    dimension_totals[dimension] = []
                dimension_totals[dimension].append(score)
        
        return {
            dimension: sum(scores) / len(scores)
            for dimension, scores in dimension_totals.items()
        }
