"""
Prompt Registry and Versioning System
Manages prompt versions, A/B testing, and performance tracking.
"""

import json
import hashlib
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from pathlib import Path
from enum import Enum


class PromptStatus(Enum):
    """Prompt version status"""
    DRAFT = "draft"
    TESTING = "testing"
    ACTIVE = "active"
    DEPRECATED = "deprecated"


@dataclass
class PromptMetrics:
    """Performance metrics for a prompt version"""
    total_executions: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    average_quality_score: float = 0.0
    average_tokens_in: float = 0.0
    average_tokens_out: float = 0.0
    average_latency_ms: float = 0.0
    total_cost_usd: float = 0.0
    
    @property
    def success_rate(self) -> float:
        """Calculate success rate"""
        if self.total_executions == 0:
            return 0.0
        return self.successful_executions / self.total_executions
    
    @property
    def failure_rate(self) -> float:
        """Calculate failure rate"""
        return 1.0 - self.success_rate


@dataclass
class PromptVersion:
    """A versioned prompt template"""
    version_id: str
    agent_name: str
    prompt_text: str
    status: PromptStatus
    created_at: float
    updated_at: float
    description: str
    tags: List[str]
    metrics: PromptMetrics
    parent_version_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        data['status'] = self.status.value
        return data
    
    @staticmethod
    def from_dict(data: Dict[str, Any]) -> 'PromptVersion':
        """Create from dictionary"""
        data['status'] = PromptStatus(data['status'])
        data['metrics'] = PromptMetrics(**data['metrics'])
        return PromptVersion(**data)


class PromptRegistry:
    """
    Central registry for prompt versions with A/B testing support.
    
    Features:
    - Version management
    - Performance tracking
    - A/B testing
    - Automatic promotion of best prompts
    """
    
    def __init__(self, registry_path: str = "prompt_registry.json"):
        """
        Initialize prompt registry.
        
        Args:
            registry_path: Path to registry persistence file. If set to
                ":memory:", the registry will operate fully in-memory without
                filesystem reads/writes.
        """
        self._in_memory = registry_path == ":memory:"
        self.registry_path = None if self._in_memory else Path(registry_path)
        self.versions: Dict[str, Dict[str, PromptVersion]] = {}  # agent_name -> version_id -> version
        self.active_versions: Dict[str, str] = {}  # agent_name -> active version_id
        if not self._in_memory:
            self._load_registry()
    
    def register_prompt(
        self,
        agent_name: str,
        prompt_text: str,
        description: str = "",
        tags: Optional[List[str]] = None,
        parent_version_id: Optional[str] = None
    ) -> str:
        """
        Register a new prompt version.
        
        Args:
            agent_name: Name of agent this prompt is for
            prompt_text: The prompt template text
            description: Human-readable description
            tags: Optional tags for categorization
            parent_version_id: Optional parent version for tracking lineage
        
        Returns:
            Version ID of newly registered prompt
        """
        # Generate version ID from content hash
        version_id = self._generate_version_id(prompt_text)
        
        # Check if version already exists
        if agent_name in self.versions and version_id in self.versions[agent_name]:
            return version_id  # Already registered
        
        # Create new version
        version = PromptVersion(
            version_id=version_id,
            agent_name=agent_name,
            prompt_text=prompt_text,
            status=PromptStatus.DRAFT,
            created_at=time.time(),
            updated_at=time.time(),
            description=description,
            tags=tags or [],
            metrics=PromptMetrics(),
            parent_version_id=parent_version_id
        )
        
        # Store version
        if agent_name not in self.versions:
            self.versions[agent_name] = {}
        
        self.versions[agent_name][version_id] = version
        
        # If this is the first version for this agent, make it active
        if agent_name not in self.active_versions:
            self.active_versions[agent_name] = version_id
            version.status = PromptStatus.ACTIVE
        
        self._save_registry()
        return version_id
    
    def get_prompt(self, agent_name: str, version_id: Optional[str] = None) -> Optional[PromptVersion]:
        """
        Get a specific prompt version.
        
        Args:
            agent_name: Agent name
            version_id: Specific version ID, or None for active version
        
        Returns:
            PromptVersion or None if not found
        """
        if agent_name not in self.versions:
            return None
        
        if version_id is None:
            # Get active version
            version_id = self.active_versions.get(agent_name)
            if version_id is None:
                return None
        
        return self.versions[agent_name].get(version_id)
    
    def list_versions(
        self,
        agent_name: str,
        status_filter: Optional[PromptStatus] = None
    ) -> List[PromptVersion]:
        """
        List all versions for an agent.
        
        Args:
            agent_name: Agent name
            status_filter: Optional filter by status
        
        Returns:
            List of prompt versions
        """
        if agent_name not in self.versions:
            return []
        
        versions = list(self.versions[agent_name].values())
        
        if status_filter:
            versions = [v for v in versions if v.status == status_filter]
        
        # Sort by creation time (newest first)
        versions.sort(key=lambda v: v.created_at, reverse=True)
        
        return versions
    
    def update_metrics(
        self,
        agent_name: str,
        version_id: str,
        quality_score: Optional[float] = None,
        tokens_in: int = 0,
        tokens_out: int = 0,
        latency_ms: float = 0.0,
        success: bool = True,
        cost_usd: float = 0.0
    ) -> None:
        """
        Update metrics for a prompt version.
        
        Args:
            agent_name: Agent name
            version_id: Version ID
            quality_score: Quality score (0.0-1.0)
            tokens_in: Input tokens
            tokens_out: Output tokens
            latency_ms: Execution latency
            success: Whether execution succeeded
            cost_usd: Execution cost
        """
        version = self.get_prompt(agent_name, version_id)
        if not version:
            return
        
        metrics = version.metrics
        
        # Update execution counts
        metrics.total_executions += 1
        if success:
            metrics.successful_executions += 1
        else:
            metrics.failed_executions += 1
        
        # Update running averages
        n = metrics.total_executions
        
        if quality_score is not None:
            metrics.average_quality_score = (
                (metrics.average_quality_score * (n - 1) + quality_score) / n
            )
        
        metrics.average_tokens_in = (
            (metrics.average_tokens_in * (n - 1) + tokens_in) / n
        )
        
        metrics.average_tokens_out = (
            (metrics.average_tokens_out * (n - 1) + tokens_out) / n
        )
        
        metrics.average_latency_ms = (
            (metrics.average_latency_ms * (n - 1) + latency_ms) / n
        )
        
        metrics.total_cost_usd += cost_usd
        
        version.updated_at = time.time()
        
        self._save_registry()
    
    def promote_to_active(self, agent_name: str, version_id: str) -> bool:
        """
        Promote a version to active status.
        
        Args:
            agent_name: Agent name
            version_id: Version ID to promote
        
        Returns:
            True if successful
        """
        version = self.get_prompt(agent_name, version_id)
        if not version:
            return False
        
        # Demote current active version
        if agent_name in self.active_versions:
            old_active_id = self.active_versions[agent_name]
            old_active = self.versions[agent_name].get(old_active_id)
            if old_active:
                old_active.status = PromptStatus.DEPRECATED
        
        # Promote new version
        version.status = PromptStatus.ACTIVE
        self.active_versions[agent_name] = version_id
        version.updated_at = time.time()
        
        self._save_registry()
        return True
    
    def compare_versions(
        self,
        agent_name: str,
        version_ids: List[str]
    ) -> Dict[str, Dict[str, Any]]:
        """
        Compare metrics across multiple versions.
        
        Args:
            agent_name: Agent name
            version_ids: List of version IDs to compare
        
        Returns:
            Comparison data for each version
        """
        comparison = {}
        
        for version_id in version_ids:
            version = self.get_prompt(agent_name, version_id)
            if not version:
                continue
            
            metrics = version.metrics
            comparison[version_id] = {
                "description": version.description,
                "status": version.status.value,
                "quality_score": metrics.average_quality_score,
                "success_rate": metrics.success_rate,
                "avg_tokens": metrics.average_tokens_in + metrics.average_tokens_out,
                "avg_latency_ms": metrics.average_latency_ms,
                "total_executions": metrics.total_executions,
                "total_cost_usd": metrics.total_cost_usd
            }
        
        return comparison
    
    def get_best_version(
        self,
        agent_name: str,
        metric: str = "quality_score",
        min_executions: int = 10
    ) -> Optional[PromptVersion]:
        """
        Get best performing version by specified metric.
        
        Args:
            agent_name: Agent name
            metric: Metric to optimize ("quality_score", "success_rate", "latency_ms")
            min_executions: Minimum executions required for consideration
        
        Returns:
            Best performing version or None
        """
        versions = self.list_versions(agent_name)
        
        # Filter by minimum executions
        candidates = [v for v in versions if v.metrics.total_executions >= min_executions]
        
        if not candidates:
            return None
        
        # Sort by metric
        if metric == "quality_score":
            candidates.sort(key=lambda v: v.metrics.average_quality_score, reverse=True)
        elif metric == "success_rate":
            candidates.sort(key=lambda v: v.metrics.success_rate, reverse=True)
        elif metric == "latency_ms":
            candidates.sort(key=lambda v: v.metrics.average_latency_ms)
        else:
            return None
        
        return candidates[0]
    
    def _generate_version_id(self, prompt_text: str) -> str:
        """Generate version ID from prompt content hash"""
        content_hash = hashlib.sha256(prompt_text.encode()).hexdigest()
        return f"v_{content_hash[:12]}"
    
    def _save_registry(self) -> None:
        """Persist registry to disk"""
        if self._in_memory:
            return

        data = {
            "versions": {
                agent_name: {
                    version_id: version.to_dict()
                    for version_id, version in versions.items()
                }
                for agent_name, versions in self.versions.items()
            },
            "active_versions": self.active_versions
        }
        
        with open(self.registry_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    def _load_registry(self) -> None:
        """Load registry from disk"""
        if self._in_memory or self.registry_path is None:
            return

        if not self.registry_path.exists():
            return
        
        try:
            with open(self.registry_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Load versions
            self.versions = {}
            for agent_name, versions_dict in data.get("versions", {}).items():
                self.versions[agent_name] = {}
                for version_id, version_data in versions_dict.items():
                    self.versions[agent_name][version_id] = PromptVersion.from_dict(version_data)
            
            # Load active versions
            self.active_versions = data.get("active_versions", {})
        
        except Exception as e:
            print(f"Warning: Failed to load registry: {e}")
            # Start with empty registry
            self.versions = {}
            self.active_versions = {}
