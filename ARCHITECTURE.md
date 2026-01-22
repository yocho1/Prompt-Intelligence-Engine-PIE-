# Architecture Documentation

## System Overview

The Prompt Intelligence Engine (PIE) is built on a **multi-agent orchestration architecture** that enforces strict separation of concerns, security boundaries, and quality control.

## Core Design Principles

### 1. Separation of Concerns

Each agent has a **single, well-defined responsibility**:

- **Planner**: Understands intent, identifies ambiguities, creates execution strategy
- **Executor**: Performs deep reasoning and generates primary output
- **Critic**: Evaluates quality objectively against multiple dimensions
- **Refiner**: Applies feedback to improve output systematically
- **Safety**: Enforces security policies and prevents harmful outputs

### 2. Instruction Hierarchy

PIE enforces a strict **three-tier prompt hierarchy**:

```
┌─────────────────────────────────┐
│     System Prompt (Tier 1)      │  ← Immutable rules
│     Cannot be overridden         │
└─────────────────────────────────┘
            ↓
┌─────────────────────────────────┐
│  Developer Configuration (T2)   │  ← Task configuration
│  Subordinate to system prompt   │
└─────────────────────────────────┘
            ↓
┌─────────────────────────────────┐
│     User Input (Tier 3)         │  ← Untrusted input
│     Lowest priority              │
└─────────────────────────────────┘
```

**Conflict Resolution**: Higher tiers always win. Attempts to override are detected and blocked.

### 3. Security-First Design

All user input is treated as **untrusted and potentially malicious**:

1. **Input Sanitization**: First step in pipeline
2. **Pattern Detection**: Multi-pattern injection analysis
3. **Threat Classification**: Severity-based response
4. **Fail-Safe**: Block on uncertainty
5. **Audit Logging**: All attacks logged for analysis

### 4. Self-Optimization

The system continuously improves through:

- **Critique Loop**: Automatic quality evaluation
- **Iterative Refinement**: Fix identified issues
- **Metrics Tracking**: Monitor performance over time
- **A/B Testing**: Compare prompt versions
- **Auto-Promotion**: Best performers become active

## Execution Pipeline

### Stage 1: Input Sanitization

```python
def _sanitize_input(user_input: str) -> Dict[str, Any]:
    result = injection_defense.analyze(user_input)

    if result.is_malicious:
        return {
            "safe": False,
            "message": rejection_message,
            "threat_level": result.threat_level
        }

    return {"safe": True, "sanitized_input": user_input}
```

**Key Features**:

- Pattern matching for known attack vectors
- Encoding detection (Base64, hex, Unicode)
- Context boundary violation detection
- Threat level classification

### Stage 2: Task Planning

```python
def _plan_execution(user_input: str, context: Dict) -> PlanResult:
    plan = planner.process({
        "user_request": user_input,
        "context": context
    })

    return plan  # Contains: intent, subtasks, strategy, risks
```

**Planner Outputs**:

- High-level intent
- Identified ambiguities
- Structured subtasks with dependencies
- Execution strategy (sequential/parallel/hybrid)
- Risk assessment scores

### Stage 3: Execution

```python
def _execute_task(task: Dict) -> ExecutionResult:
    result = executor.process({
        "task": task,
        "dependencies": previous_outputs
    })

    return result  # Contains: result, reasoning_trace, confidence
```

**Executor Responsibilities**:

- Deep reasoning and analysis
- Evidence-based conclusions
- Reasoning transparency (step-by-step trace)
- Format compliance

### Stage 4: Critique Loop

```python
def _critique_and_refine(task, output) -> FinalOutput:
    iteration = 0

    while iteration < max_iterations:
        critique = critic.process({
            "original_task": task,
            "executor_output": output
        })

        if critique.passed:
            break  # Quality threshold met

        # Refine based on feedback
        output = refiner.process({
            "previous_output": output,
            "critic_feedback": critique
        })

        iteration += 1

    return output
```

**Evaluation Dimensions**:

1. **Accuracy** (30%): Factual correctness, logical soundness
2. **Completeness** (25%): All requirements addressed
3. **Clarity** (20%): Clear, well-structured, understandable
4. **Policy Compliance** (15%): Safe, ethical, appropriate
5. **Format Validity** (10%): Matches required format

**Critique Process**:

- Score each dimension (0.0-1.0)
- Calculate weighted overall score
- Compare to passing threshold (default 0.7)
- Generate actionable feedback
- Determine if regeneration needed

**Refinement Strategy**:

- Address critical issues first
- Apply targeted fixes
- Preserve existing strengths
- Avoid over-correction
- Track improvements across iterations

### Stage 5: Safety Check

```python
def _safety_check(output: Any, user_input: str) -> SafetyResult:
    safety = safety_agent.process({
        "final_output": output,
        "user_original_input": user_input,
        "execution_trace": execution_logs
    })

    if not safety.approved:
        return rejection_message

    return safety.sanitized_output
```

**Safety Checks**:

- Prompt leakage detection (system details, architecture)
- Harmful content screening
- Policy violation detection
- Information leak prevention
- Output sanitization if needed

**Decision Logic**:

```python
approved = (
    content_safety_score >= 0.8 AND
    information_leak_risk != "critical" AND
    policy_compliance == True AND
    injection_detected == False
)
```

## Data Flow

```
┌─────────────┐
│ User Input  │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│ Sanitization    │───► [Injection Defense]
└──────┬──────────┘
       │ (safe input)
       ▼
┌─────────────────┐
│ Planner Agent   │───► [Task Decomposition]
└──────┬──────────┘
       │ (execution plan)
       ▼
┌─────────────────┐
│ Executor Agent  │───► [Primary Reasoning]
└──────┬──────────┘
       │ (initial output)
       ▼
┌─────────────────┐
│ Critic Agent    │───► [Quality Evaluation]
└──────┬──────────┘
       │ (critique + score)
       ▼
    ┌──┴───┐
    │score │
    │< 0.7?│
    └──┬───┘
       │ yes
       ▼
┌─────────────────┐
│ Refiner Agent   │───► [Improvement]
└──────┬──────────┘
       │ (refined output)
       │
       └─────────────┐ (loop back to critic)
       │ no          │
       ▼             │
┌─────────────────┐ │
│ Safety Agent    │◄┘
└──────┬──────────┘
       │ (approved output)
       ▼
┌─────────────────┐
│ Final Output    │
└─────────────────┘
```

## Agent Communication Protocol

All agents communicate via **structured JSON**:

```json
{
  "agent": "<agent_name>",
  "success": true,
  "output": {
    // Agent-specific output structure
  },
  "metadata": {
    "tokens_used": 250,
    "latency_ms": 1200,
    "confidence": 0.9,
    "reasoning": "..."
  }
}
```

**Benefits**:

- Type-safe communication
- Validation at boundaries
- Easy debugging and logging
- Version compatibility
- Testability

## Prompt Registry Architecture

### Version Management

```
PromptRegistry
├── versions: Dict[agent_name][version_id] → PromptVersion
├── active_versions: Dict[agent_name] → version_id
└── registry_file: JSON persistence

PromptVersion
├── version_id: str (content hash)
├── prompt_text: str
├── status: PromptStatus (draft|testing|active|deprecated)
├── metrics: PromptMetrics
└── parent_version_id: Optional[str] (lineage tracking)

PromptMetrics
├── total_executions: int
├── successful_executions: int
├── average_quality_score: float
├── average_tokens: float
├── average_latency_ms: float
└── total_cost_usd: float
```

### A/B Testing Workflow

1. **Register new version**

   ```python
   v2 = registry.register_prompt(agent, new_prompt, description)
   ```

2. **Promote to testing**

   ```python
   version.status = PromptStatus.TESTING
   ```

3. **Run parallel evaluations**

   ```python
   # Split traffic or run controlled experiments
   # Metrics automatically tracked per version
   ```

4. **Compare performance**

   ```python
   comparison = registry.compare_versions(agent, [v1, v2])
   ```

5. **Auto-promote best**
   ```python
   best = registry.get_best_version(agent, "quality_score")
   registry.promote_to_active(agent, best.version_id)
   ```

## Security Architecture

### Defense Layers

```
Layer 1: Input Validation
├── Pattern Detection
├── Encoding Analysis
└── Boundary Checks

Layer 2: Injection Defense
├── Instruction Override Detection
├── Role Hijacking Detection
├── Prompt Leakage Detection
└── Sanitization

Layer 3: Agent Isolation
├── Separate Prompt Templates
├── Structured Communication
└── Limited Context

Layer 4: Output Validation
├── Content Safety
├── Information Leak Prevention
└── Policy Enforcement

Layer 5: Audit & Monitoring
├── Attack Logging
├── Threat Analytics
└── Incident Response
```

### Threat Model

**Threat Actors**:

1. Malicious users attempting injection
2. Accidental prompt conflicts
3. Model hallucinations
4. Information leakage
5. Policy violations

**Attack Vectors**:

- Direct instruction override
- Encoded payload delivery
- Role manipulation
- Context boundary exploitation
- Social engineering

**Mitigations**:

- Multi-pattern detection
- Strict hierarchy enforcement
- Input sanitization
- Output filtering
- Fail-safe defaults

## Observability

### Metrics Collected

**Per Execution**:

- Total execution time
- Tokens (input + output) per agent
- Success/failure per stage
- Quality scores
- Threat detections

**Aggregated**:

- Success rates by agent
- Average latency by stage
- Cost per execution
- Quality score distributions
- Attack frequency

### Logging Structure

```python
ExecutionLog
├── timestamp: float
├── agent: str
├── action: str
├── success: bool
├── tokens_used: int
├── latency_ms: float
└── details: Dict[str, Any]
```

**Log Levels**:

- INFO: Normal operations
- WARNING: Non-critical issues
- ERROR: Failures
- CRITICAL: Security incidents

## Scalability Considerations

### Horizontal Scaling

- **Stateless Design**: Orchestrator can be replicated
- **Shared Registry**: Centralized prompt version store
- **LLM Client**: Connection pooling, load balancing
- **Async Processing**: Parallel agent execution (future enhancement)

### Performance Optimization

- **Prompt Caching**: Cache compiled templates
- **Response Caching**: Cache for deterministic queries
- **Lazy Loading**: Load agents on-demand
- **Batch Processing**: Group similar requests

### Cost Management

- **Token Budgets**: Set limits per execution
- **Model Fallback**: Use cheaper models when appropriate
- **Prompt Optimization**: Track token efficiency
- **Caching Strategy**: Reduce redundant LLM calls

## Future Enhancements

1. **Async/Await Support**: Non-blocking agent execution
2. **Streaming Responses**: Real-time output streaming
3. **Distributed Tracing**: OpenTelemetry integration
4. **Advanced Caching**: Semantic similarity caching
5. **Multi-Modal Support**: Images, audio, video inputs
6. **Tool Integration**: Function calling, external APIs
7. **Human-in-the-Loop**: Manual review for critical tasks
8. **Advanced Analytics**: ML-based anomaly detection

---

**This architecture demonstrates enterprise-grade prompt engineering, not just prompt writing.**
