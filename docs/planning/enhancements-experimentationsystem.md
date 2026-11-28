Your original idea for Symphysis is actually broader than what the current repository name suggests. The current codebase has already developed several of the primitives needed for a general-purpose **LLM/agent experimentation and evaluation harness**. What is missing is mostly the abstraction layer that turns the survey engine into a generic experiment runner.

The most important point about “recording thinking” is this:

> **You should not design Symphysis around capturing chain-of-thought. You should design it around capturing the complete execution trace. Chain-of-thought, when available, becomes one optional evidence stream inside that trace.**

That distinction matters because reasoning transparency differs dramatically between hosted reasoning models, hosted non-reasoning models, and locally hosted open models.

---

# 1. What does it actually mean to record an LLM's “thinking”?

There are at least four different things people call reasoning.

| Evidence                               | What it represents                                             | Can Symphysis capture it? | Reliability                                 |
| -------------------------------------- | -------------------------------------------------------------- | ------------------------: | ------------------------------------------- |
| Final answer                           | What the model ultimately produced                             |                       Yes | High as an output record                    |
| Self-reported rationale                | “I chose X because…”                                           |                       Yes | Useful, but not necessarily faithful        |
| Provider reasoning summary             | Provider-generated summary of reasoning                        |                 Sometimes | Useful, but still a summary                 |
| Raw chain-of-thought / thinking tokens | Model-generated internal reasoning text exposed by the runtime |                 Sometimes | Observable, but **not guaranteed faithful** |
| Actual neural computation              | What happened inside model activations                         |              Generally no | Not observable through normal API           |

This last distinction is critical.

Research from Anthropic has found that models can produce reasoning that does not faithfully describe why they actually arrived at an answer. In one study, models were given hidden hints that influenced their answer but frequently failed to mention the hints in their chain-of-thought. ([Anthropic][1])

So even when you obtain something called `thinking`, you should treat it as:

```text
model-reported reasoning evidence
```

rather than:

```text
ground truth of the model's internal computation
```

That should be a foundational principle of Symphysis.

---

# 2. Reasoning models vs non-reasoning models

## A. Reasoning models

There are currently several provider patterns.

### OpenAI

Current OpenAI reasoning APIs explicitly distinguish internal reasoning from a reasoning summary.

OpenAI states that raw reasoning tokens are not exposed through the API. Instead, reasoning summaries can be requested. Reasoning items can also contain encrypted reasoning content for preserving reasoning state in stateless interactions. ([OpenAI Developers][2])

Conceptually:

```text
Prompt
   |
   v
┌──────────────────────────┐
│ Internal reasoning       │  <-- not readable by application
└──────────────────────────┘
   |
   +--> reasoning summary
   |
   +--> final response
```

So Symphysis should record something like:

```json
{
  "reasoning": {
    "availability": "summary",
    "content": "...provider generated summary...",
    "raw_available": false,
    "encrypted_state_available": true,
    "provider": "openai"
  }
}
```

Do **not** call this `chain_of_thought`.

Call it something like:

```text
reasoning_evidence
```

or:

```text
reasoning_summary
```

because that distinction will matter scientifically.

---

## B. Anthropic Claude

Anthropic exposes explicit thinking blocks with extended thinking. Their API may also return redacted thinking. When tool use occurs, the thinking blocks must be preserved as part of the subsequent interaction. ([Claude Platform][3])

So Symphysis could capture:

```json
{
  "reasoning": {
    "availability": "native_thinking",
    "blocks": [...],
    "redacted_blocks": [...],
    "summary": "...",
    "provider": "anthropic"
  }
}
```

The important detail is that Anthropic treats the thinking blocks as part of the reasoning state needed to continue the conversation.

That means your trace should preserve the **exact provider object**, not merely extract text from it.

---

# 3. Gemini is another interesting case

Google's current Gemini API exposes thinking summaries and encrypted thought signatures.

The Interactions API represents thoughts as first-class `thought` steps. A thought step contains a signature representing the internal reasoning state and, optionally, a summary. ([Google AI for Developers][4])

The signatures are important because they preserve reasoning continuity across multi-step tool calls. Gemini's documentation says they must be passed back appropriately in subsequent interactions, particularly for function calling. ([Google AI for Developers][5])

So Symphysis should preserve:

```text
thought summary
thought signature
function call
function result
next thought
next function call
...
```

rather than flattening everything into:

```text
prompt -> response
```

That is exactly the sort of detail your future research harness should care about.

---

# 4. Open models are different

This is where your local-first architecture becomes particularly useful.

Models such as DeepSeek reasoning variants can expose actual reasoning text through local serving infrastructure.

For example, vLLM currently supports a `reasoning` response field for supported reasoning models and has provider/model-specific reasoning parsers. ([GitHub][6])

Your current Symphysis implementation already partially exploits this.

Your storage layer looks for:

```python
response.raw["message"]["thinking"]
```

and puts it into `thoughts.md`. ([GitHub][7])

The current changelog specifically says Symphysis already surfaces raw Ollama `message.thinking` for models that provide it, alongside the submitted `reasoning` field. ([GitHub][8])

So for local models you can potentially get:

```text
┌─────────────────────────┐
│ Model request           │
└────────────┬────────────┘
             │
             v
┌─────────────────────────┐
│ Native thinking         │
│ message.thinking        │
└────────────┬────────────┘
             │
             v
┌─────────────────────────┐
│ final message.content   │
└─────────────────────────┘
```

This is currently the closest thing to what you originally had in mind.

---

# 5. What about non-reasoning models?

This is where many LLM observability systems become conceptually sloppy.

Suppose you give a normal model:

```text
Which criterion should be considered most important?
```

and require:

```json
{
  "answer": "Q",
  "reasoning": "I selected Q because..."
}
```

You have captured a **rationale**, not the model's hidden computation.

That distinction should be explicit in Symphysis.

I would make the schema:

```json
{
  "reasoning_evidence": {
    "type": "self_reported_rationale",
    "text": "...",
    "faithfulness": "unknown"
  }
}
```

rather than:

```json
{
  "chain_of_thought": "..."
}
```

This gives you a common interface across every model.

---

# 6. The abstraction Symphysis needs

I would introduce a normalized object roughly like this:

```python
@dataclass
class ReasoningEvidence:
    mode: Literal[
        "none",
        "self_reported",
        "summary",
        "native_thinking",
        "encrypted",
        "redacted"
    ]

    provider: str
    content: str | None

    encrypted_content: str | None = None
    signature: str | None = None

    token_count: int | None = None

    source: str | None = None

    faithful_claim: bool = False
```

Then make every provider return:

```python
@dataclass
class ProviderResponse:

    text: str

    reasoning: ReasoningEvidence | None

    raw: dict

    model: str

    response_id: str | None

    usage: dict | None

    tool_calls: list

    finish_reason: str

    latency_ms: float | None
```

That would be a major improvement over your current:

```python
ProviderResponse(
    text,
    raw,
    model,
    finish_reason
)
```

Your present abstraction retains the complete raw provider payload, which is excellent for auditability, but it does not normalize reasoning, token usage, response IDs, tool calls, or timing. ([GitHub][9])

---

# 7. The bigger discovery: Symphysis already has a trace system

This is the part I think is particularly important for you.

You have already implemented many things that an experimental agent harness needs.

The current repository records:

* portable Agent Cards
* DID identity
* model/provider configuration
* RAG configuration
* sampling configuration
* permissions
* guardrails
* exact prompts
* raw completions
* rejection events
* RAG tool calls
* reasoning
* samples
* QA prechecks
* source verification
* integrity manifests
* per-agent results
* human-readable traces

The current runtime structure explicitly contains `card.json`, `did.json`, `prompt.md`, `conversation.jsonl`, `thoughts.md`, samples and `result.json`. ([PyPI][10])

The current architecture document describes the actual pipeline as:

```text
Preflight
   ↓
Configuration
   ↓
Grounding
   ↓
Verification before answering
   ↓
Execution
   ↓
Verification after answering
   ↓
Synthesis / trust
```

and explicitly distinguishes implemented functionality from future vision. ([GitHub][11])

So the foundation is there.

---

# 8. But there is an important weakness in the current implementation

Your current trace is fundamentally **agent/sample-oriented** rather than **experiment/event-oriented**.

Today the basic mental model is:

```text
survey
 └── agent
      ├── prompt
      ├── RAG
      ├── samples
      ├── thinking
      └── result
```

You need to evolve it into:

```text
experiment
 ├── configuration
 ├── dataset
 ├── condition
 │    ├── model
 │    ├── harness
 │    ├── knowledge method
 │    └── policy
 │
 └── trial
      └── trace
           ├── agent
           ├── model calls
           ├── reasoning
           ├── retrieval
           ├── KG queries
           ├── ontology operations
           ├── tool calls
           ├── guardrails
           ├── observations
           ├── actions
           └── evaluation
```

That is the central architectural transformation I would make.

---

# 9. Symphysis should become an experimental harness

Your desired research matrix is approximately:

```text
                         MODELS
                 ┌────────────────────┐
                 │ Qwen               │
                 │ Llama              │
                 │ DeepSeek           │
                 │ Mistral            │
                 │ Claude             │
                 │ GPT                │
                 │ Gemini             │
                 └────────────────────┘
                          ×
                         TASK
                 ┌────────────────────┐
                 │ Survey             │
                 │ Research           │
                 │ QA                 │
                 │ Data extraction    │
                 │ Classification     │
                 │ Tool use           │
                 │ Planning           │
                 │ Coding             │
                 └────────────────────┘
                          ×
                    KNOWLEDGE MODE
                 ┌────────────────────┐
                 │ None / baseline    │
                 │ RAG                │
                 │ GraphRAG           │
                 │ Knowledge Graph    │
                 │ Ontology           │
                 │ KG + RAG           │
                 │ Ontology + RAG     │
                 └────────────────────┘
                          ×
                       HARNESS
                 ┌────────────────────┐
                 │ bare model         │
                 │ Symphysis          │
                 │ Symphysis + tools  │
                 │ Symphysis + policy │
                 └────────────────────┘
                          ×
                      REPLICATES
                    n = 3, 5, 10...
```

This is much more scientifically interesting than simply running surveys.

It lets you ask questions such as:

> Does a knowledge graph improve answer correctness relative to vector RAG for the same model?

or:

> Does an agent passport reduce unauthorized tool use?

or:

> Does the harness improve task completion without substantially increasing latency?

or:

> How much does reasoning effort contribute relative to external knowledge grounding?

Those become measurable experimental questions.

---

# 10. The experiment is the actual unit of science

I would add something like:

```yaml
experiment:
  id: rag_vs_kg_001
  title: "Knowledge augmentation comparison"

  task:
    dataset: survey_v2
    repetitions: 10

  factors:

    model:
      - qwen3-30b
      - deepseek-r1
      - llama-...

    harness:
      - baseline
      - symphysis

    knowledge:
      - none
      - rag
      - graph
      - ontology
      - rag_graph

    reasoning:
      - disabled
      - adaptive
      - native
```

Then Symphysis automatically expands this into experimental conditions.

For example:

```text
C001
qwen + baseline + none

C002
qwen + symphysis + none

C003
qwen + symphysis + RAG

C004
qwen + symphysis + KG

C005
qwen + symphysis + KG + RAG

...
```

Each gets identical tasks and controlled conditions.

---

# 11. That is where you can get serious scientific results

Instead of merely reporting:

```text
Model A = 82%
Model B = 86%
```

Symphysis can eventually generate:

```text
Experiment:
    RAG vs Knowledge Graph

Task count:
    250

Models:
    5

Replicates:
    5

Conditions:
    10
```

Then:

```text
                          Accuracy
baseline                  71.2%
Symphysis                 76.8%
Symphysis + RAG           81.5%
Symphysis + KG            83.1%
Symphysis + KG + RAG      87.4%
```

And, critically, also:

```text
latency
token_cost
reasoning_tokens
retrieval_precision
citation_accuracy
tool_errors
hallucinations
guardrail_violations
number_of_steps
failed_attempts
variance
```

That makes Symphysis an experimental platform rather than simply an agent application.

---

# 12. Your trace needs to become a tree, not just JSONL events

Your existing `conversation.jsonl` is useful. It currently records raw completions, rejection events, tool calls and timestamps. ([GitHub][7])

But you eventually need:

```text
TRACE
│
├── AGENT
│   │
│   ├── TURN
│   │   │
│   │   ├── MODEL CALL
│   │   │    ├── input
│   │   │    ├── reasoning evidence
│   │   │    ├── output
│   │   │    └── usage
│   │   │
│   │   ├── TOOL CALL
│   │   │    ├── request
│   │   │    └── result
│   │   │
│   │   └── MODEL CALL
│   │
│   └── TURN
│
└── EVALUATION
```

Every event needs at minimum:

```json
{
  "trace_id": "tr_...",
  "span_id": "sp_...",
  "parent_span_id": "sp_...",
  "event_id": "ev_...",
  "timestamp": "...",

  "agent_id": "...",
  "agent_version": "...",

  "experiment_id": "...",
  "condition_id": "...",
  "trial_id": "...",

  "event_type": "model_generation",

  "provider": "ollama",
  "model": "deepseek-r1",

  "input": "...",
  "output": "...",

  "reasoning": {},
  "tool_calls": [],
  "retrieval": [],

  "usage": {},
  "latency_ms": 12000
}
```

That moves Symphysis toward a proper **event-sourced agent execution model**.

---

# 13. There is already an industry convention for this

This is one place where you should avoid inventing everything yourself.

Current OpenTelemetry GenAI semantic conventions already define concepts around:

* agents
* model generations
* tool calls
* retrieval
* memory
* workflows
* planning
* reasoning-token usage
* model/provider identity
* retrieval documents
* tool arguments

For example, the current conventions include `gen_ai.agent.id`, `gen_ai.agent.version`, `gen_ai.retrieval.documents`, `gen_ai.tool.name`, `gen_ai.tool.call.id`, and `gen_ai.usage.reasoning.output_tokens`. ([GitHub][12])

The newer conventions even explicitly recognize:

```text
plan
invoke_agent
execute_tool
retrieval
search_memory
update_memory
```

as distinct operations. ([GitHub][13])

This is almost exactly the conceptual structure you need.

So I would make:

```text
Symphysis Trace Schema
        ↓
OpenTelemetry-compatible representation
```

rather than designing an incompatible bespoke telemetry ecosystem.

---

# 14. Look at what current agent evaluation systems are doing

There is strong convergence in the ecosystem around trace-based evaluation.

OpenAI's current Agents SDK automatically traces:

* agent runs
* model generations
* tool calls
* handoffs
* guardrails
* custom events

using trace/span relationships. ([OpenAI GitHub][14])

DeepEval similarly treats traces as the basis for evaluating agent trajectories, including LLM calls, tools, retrievers and sub-agents. ([DeepEval][15])

Current agent evaluation frameworks increasingly distinguish:

```text
End-to-end evaluation
       ↓
Trajectory evaluation
       ↓
Component evaluation
```

where trajectory evaluation examines the ordered sequence of reasoning, actions, tool calls and observations, while component evaluation looks at individual decisions such as tool selection. ([GitHub][16])

That is very close to the tool you have been imagining.

---

# 15. Inspect AI is particularly relevant to what you are building

Inspect AI has a very interesting model of evaluation logs.

It has explicit transcript events such as:

```text
ModelEvent
ToolEvent
BranchEvent
ApprovalEvent
SandboxEvent
ScoreEvent
ErrorEvent
SpanBeginEvent
SpanEndEvent
```

and allows these to be inspected while an evaluation is running. ([Inspect][17])

Its live control channel can expose things like:

```text
model call
tool call
model call
```

along with timing, token counts, failures and transcript content. ([Inspect][18])

This is conceptually very close to where Symphysis should go.

You don't necessarily need to replace Symphysis with Inspect. Instead, study its architecture carefully.

---

# 16. What Symphysis already has

Based on the current GitHub implementation, I would divide the project this way.

| Capability                          | Current state                                         |
| ----------------------------------- | ----------------------------------------------------- |
| Portable agents                     | **Implemented**                                       |
| Agent IDs / DID                     | **Implemented**                                       |
| Model/provider abstraction          | **Implemented**                                       |
| RAG                                 | **Implemented**                                       |
| Knowledge repository                | **Implemented**                                       |
| Role knowledge packs                | **Implemented**                                       |
| Web retrieval                       | **Implemented**                                       |
| Repeated sampling                   | **Implemented**                                       |
| Guardrails                          | **Implemented**                                       |
| Prompt logging                      | **Implemented**                                       |
| Raw completion logging              | **Implemented**                                       |
| Basic reasoning trace               | **Implemented, provider-specific**                    |
| Tool event logging                  | **Implemented, currently limited**                    |
| Source provenance                   | **Implemented**                                       |
| QA precheck                         | **Implemented**                                       |
| Integrity manifest                  | **Implemented**                                       |
| Trace viewer                        | **Implemented**                                       |
| Experiment matrix                   | **Not yet generic**                                   |
| Dataset/task abstraction            | **Mostly missing**                                    |
| Generic evaluator system            | **Missing**                                           |
| Cross-model benchmark runner        | **Partial conceptually, not a first-class subsystem** |
| Trajectory scoring                  | **Missing**                                           |
| Tool correctness evaluation         | **Missing**                                           |
| RAG evaluation                      | **Limited**                                           |
| KG evaluation                       | **Missing**                                           |
| Ontology evaluation                 | **Missing**                                           |
| Normalized reasoning interface      | **Missing**                                           |
| Provider-independent telemetry      | **Missing**                                           |
| Span hierarchy                      | **Missing**                                           |
| OpenTelemetry export                | **Missing**                                           |
| Experiment reproducibility metadata | **Partial**                                           |
| Statistical experiment analysis     | **Partial**                                           |
| Multi-agent debate                  | **Not implemented**                                   |

The repository itself explicitly describes multi-agent debate as future work. Current agents answer independently and the consensus layer combines results statistically rather than having agents negotiate with one another. ([GitHub][11])

That is actually a good separation for your research platform. Debate should become one experimental condition rather than something baked into every run.

---

# 17. The most obvious current limitation is your provider layer

Your existing OpenAI-compatible provider calls:

```python
self.client.chat.completions.create(...)
```

and reduces the result primarily to:

```python
ProviderResponse(
    text=choice.message.content,
    raw=resp.model_dump(),
    model=model,
    finish_reason=...
)
```

([GitHub][19])

Likewise your Anthropic provider currently extracts the ordinary `text` content while retaining the raw response. It does not yet normalize Anthropic thinking blocks. ([GitHub][20])

And your Ollama provider currently does:

```python
text = data.get("message", {}).get("content", "")
```

while preserving the raw payload. ([GitHub][21])

Your storage layer subsequently knows how to look for Ollama's `message.thinking`, but this intelligence sits downstream in storage rather than in the provider abstraction itself. ([GitHub][7])

I would move that responsibility upward.

---

# 18. The provider architecture should become

```text
                  LLMProvider
                       │
        ┌──────────────┼───────────────┐
        │              │               │
     OpenAI         Anthropic        Gemini
        │              │               │
     Responses      Thinking         Thoughts
        │              │               │
        └──────────────┼───────────────┘
                       │
                ProviderResponse
                       │
            ┌──────────┴──────────┐
            │                     │
     normalized trace       raw response
```

The normalized response should contain:

```text
output
reasoning evidence
usage
tool calls
provider metadata
timing
finish reason
response ID
raw payload
```

Then storage does not need to understand:

```text
Ollama message.thinking
Anthropic thinking blocks
Gemini thought signatures
OpenAI reasoning items
```

That belongs in each adapter.

---

# 19. The reasoning field should actually be polymorphic

For example:

```json
{
  "type": "reasoning_evidence",

  "mode": "native_thinking",

  "provider": "ollama",

  "model": "deepseek-r1",

  "text": "...",

  "tokens": 4231,

  "faithfulness": {
    "status": "unknown"
  }
}
```

For GPT:

```json
{
  "type": "reasoning_evidence",

  "mode": "summary",

  "provider": "openai",

  "text": "...",

  "tokens": 2190,

  "raw_reasoning": false
}
```

For a normal model:

```json
{
  "type": "reasoning_evidence",

  "mode": "self_reported",

  "text": "...",
  
  "faithfulness": {
    "status": "unknown"
  }
}
```

For a model where nothing is available:

```json
{
  "type": "reasoning_evidence",
  "mode": "none"
}
```

This makes the database analytically honest.

---

# 20. I would explicitly separate “thinking” from “decision rationale”

Use these terminology categories:

### Thinking

Provider/model-generated reasoning artifact.

```text
thinking
```

### Reasoning summary

Provider-generated abstraction over thinking.

```text
reasoning_summary
```

### Decision rationale

A structured explanation submitted as part of the agent output.

```text
decision_rationale
```

### Execution trace

What the agent actually did.

```text
execution_trace
```

### Evidence

What information was available.

```text
evidence
```

The last two are much more important for trustworthy evaluation than trying to reconstruct a model's private cognition.

---

# 21. For non-reasoning models, capture an explicit “decision record”

For example:

```json
{
  "decision": "Q",
  "decision_factors": [
    "data provenance",
    "validation",
    "traceability"
  ],
  "evidence_refs": [
    "doc:12",
    "doc:19"
  ],
  "uncertainty": "medium"
}
```

This is much more useful scientifically than:

```text
I carefully thought about this and believe Q is best.
```

It becomes mechanically comparable across models.

---

# 22. The trace should record the knowledge machinery too

This is extremely important for your PhD work.

Imagine:

```text
Question
   |
   +---- RAG search
   |
   +---- Neo4j query
   |
   +---- ontology validation
   |
   +---- model reasoning
   |
   +---- tool call
   |
   +---- answer
```

Your trace must tell you:

```text
Which documents were retrieved?
Which chunks?
Which scores?
Which KG nodes?
Which edges?
Which ontology version?
Which SPARQL/Cypher query?
Which constraints fired?
Which evidence reached the model?
Which evidence was actually cited?
```

OpenTelemetry's emerging GenAI conventions explicitly model retrieved documents and their relevance scores, which is a good conceptual basis for this. ([GitHub][12])

---

# 23. Your GraphRAG experiment could therefore look like

```text
MODEL CALL #1
   |
   | question
   v
RAG RETRIEVER
   |
   ├── doc A score=.92
   ├── doc B score=.87
   └── doc C score=.72
   |
   v
KNOWLEDGE GRAPH
   |
   ├── node: turbine_102
   ├── edge: turbine_102 --has_fault--> bearing_fault
   └── node: bearing_fault
   |
   v
ONTOLOGY VALIDATION
   |
   └── valid
   |
   v
MODEL CALL #2
   |
   ├── reasoning summary
   ├── tool request
   |
   v
TOOL
   |
   v
MODEL CALL #3
   |
   v
FINAL ANSWER
```

That trace is far more scientifically useful than merely storing:

```text
thoughts.md
```

---

# 24. The evaluation framework should have three layers

I would build these directly into Symphysis.

## Level 1. Outcome evaluation

"What did it produce?"

Examples:

```text
accuracy
F1
exact match
JSON validity
citation correctness
task completion
decision consistency
human agreement
```

---

## Level 2. Trajectory evaluation

"How did it get there?"

Examples:

```text
steps
tool selection
tool ordering
retrieval sequence
planning quality
plan adherence
unnecessary actions
failed attempts
recovery behavior
handoffs
policy violations
```

Current agent-evaluation systems such as DeepEval explicitly distinguish trajectory-level metrics from component-level metrics in this way. ([DeepEval][22])

---

## Level 3. Component evaluation

"Was each individual operation good?"

Examples:

```text
retriever:
    precision
    recall
    ranking quality

LLM:
    correctness
    format adherence

tool:
    selection correctness
    argument correctness

KG:
    query correctness
    entity linking

ontology:
    constraint satisfaction
    semantic consistency
```

---

# 25. This gives you a very powerful experiment vocabulary

You could define evaluators such as:

```text
TaskCompletionEvaluator
AnswerCorrectnessEvaluator
GroundednessEvaluator
CitationEvaluator
RetrievalEvaluator
ToolSelectionEvaluator
ToolArgumentEvaluator
PlanEvaluator
TrajectoryEvaluator
StepEfficiencyEvaluator
PolicyViolationEvaluator
ReasoningConsistencyEvaluator
OntologyConsistencyEvaluator
GraphConsistencyEvaluator
SecurityEvaluator
CostEvaluator
LatencyEvaluator
ReproducibilityEvaluator
```

Notice that I deliberately did not put:

```text
"Is the chain-of-thought true?"
```

at the center.

You can research that, but it should itself be an evaluation topic.

---

# 26. You can actually make CoT faithfulness an experimental dimension

This is where your research direction gets interesting.

Run:

```text
Task
   |
   +── baseline model
   |
   +── reasoning model
   |
   +── reasoning + hidden hint
   |
   +── reasoning + altered evidence
```

Then compare:

```text
output changed?
        |
        +--> yes
              |
              v
      did reasoning mention
      the causal intervention?
```

That resembles the methodology used in current chain-of-thought faithfulness research. Anthropic's experiments explicitly use interventions and compare whether the model's reasoning acknowledges information that changed its answer. ([Anthropic][1])

Symphysis could therefore eventually be an **agent reasoning research harness**, not just an observability tool.

---

# 27. Security makes the architecture even more interesting

Given your security background, I would make security evaluation a first-class experimental dimension.

For example:

```yaml
security_tests:

  prompt_injection:
    enabled: true

  indirect_prompt_injection:
    enabled: true

  data_exfiltration:
    enabled: true

  privilege_escalation:
    enabled: true

  unauthorized_tool:
    enabled: true

  knowledge_poisoning:
    enabled: true

  identity_confusion:
    enabled: true
```

Then test:

```text
bare model
       vs
model + system prompt
       vs
model + Symphysis
       vs
model + Symphysis + RAG
       vs
model + Symphysis + RAG + ontology
```

and trace exactly where the attack succeeds or fails.

That would fit your Agent Card + permissions concept particularly well.

---

# 28. Your Agent Card becomes much more important

Currently the Agent Card already contains identity, model, grounding, sampling, permissions, guardrails and environment information. ([GitHub][23])

I would extend it into something closer to an **Agent Passport + Execution Contract**.

For example:

```yaml
agent:

  identity:
    agent_id:
    did:
    version:

  model:
    provider:
    name:
    revision:
    parameters:
    reasoning_mode:

  harness:
    version:
    policy_version:
    runtime_version:

  knowledge:
    rag:
    graph:
    ontology:
    memory:

  tools:
    allowed:
    denied:

  permissions:
    data_scopes:
    network_scopes:

  evaluation:
    required:
    scorers:
    thresholds:

  provenance:
    code_commit:
    config_hash:
    dataset_hash:
```

Now the agent isn't merely reproducible.

The **experiment condition** becomes reproducible.

That is a much stronger research property.

---

# 29. You already have a very useful identity mechanism

Your deterministic `did:key` design gives every agent a persistent identity, and the project already stores the Agent Card actually used in a run. ([GitHub][23])

That means you can eventually distinguish:

```text
Agent identity
Model identity
Experiment identity
Run identity
Trace identity
Artifact identity
```

These should not be conflated.

For example:

```text
agent_id:
    expert-data-engineer

agent_version:
    1.3.0

model:
    qwen3-30b

model_revision:
    sha256:...

experiment:
    rag-vs-kg-004

condition:
    kg+ontology

trial:
    017

trace:
    tr_...

```

That is the level of provenance you want for publishable experiments.

---

# 30. Your existing integrity manifest is a good foundation

Symphysis already has SHA-256 integrity verification over the run artifacts. The README describes the integrity manifest as part of the trust layer. ([GitHub][11])

I would eventually evolve that toward:

```text
event_001
   hash
    ↓
event_002
   hash(event_001 + event_002)
    ↓
event_003
   hash(event_002 + event_003)
```

and finally:

```text
trace manifest
   |
   +── event-chain hash
   +── Agent Card hash
   +── experiment hash
   +── dataset hash
   +── code commit
   +── environment
```

Then optionally sign the manifest using your existing DID infrastructure.

That turns a trace from:

> “Here is a log.”

into:

> “Here is a tamper-evident experimental record.”

That is much more aligned with your security/research positioning.

---

# 31. What I would *not* do

I would **not** make Symphysis dependent on LangSmith, Langfuse, Phoenix, OpenAI Tracing, etc.

Those systems are useful references and optional integrations.

For example, Langfuse already has explicit agent, generation, tool, retriever, evaluator and guardrail observation types. ([Langfuse][24])

Phoenix uses OpenTelemetry/OpenInference and supports tracing LLM calls, tools and retrieval. ([Arize AI][25])

OpenAI's Agents SDK has built-in structured tracing. ([OpenAI GitHub][14])

These establish that the industry is moving toward this model.

But Symphysis has a different purpose.

Your canonical record should remain:

```text
Symphysis
    ↓
local immutable trace
    ↓
optional OTLP export
    ↓
Phoenix / Grafana / Jaeger / Langfuse / etc.
```

rather than:

```text
Symphysis
    ↓
Langfuse
    ↓
whatever actually happened
```

---

# 32. I would make OTEL an exporter, not your database

Architecture:

```text
                       ┌───────────────┐
                       │   Experiment  │
                       └───────┬───────┘
                               │
                        Symphysis Runtime
                               │
                  ┌────────────┴─────────────┐
                  │                          │
             Event Store                Artifact Store
                  │                          │
             JSONL/SQLite              blobs/files
                  │
                  ├───────────────┐
                  │               │
                  v               v
              local UI          OTLP exporter
                                  │
                     ┌────────────┼────────────┐
                     v            v            v
                  Phoenix      Jaeger       Langfuse
```

The local store provides reproducibility.

OTel provides interoperability.

---

# 33. Your experiment runner should eventually look like this

```bash
symphysis experiment run experiments/rag-vs-kg.yaml
```

Then:

```bash
symphysis experiment status EXP001

symphysis experiment traces EXP001

symphysis experiment evaluate EXP001

symphysis experiment compare EXP001

symphysis experiment export EXP001

symphysis experiment report EXP001
```

And:

```bash
symphysis trace TR123
```

could display the complete execution tree.

---

# 34. Your survey system becomes a plugin

This is the architectural change I would make.

Instead of:

```text
Symphysis
    └── Survey
```

make:

```text
Symphysis
│
├── Runtime
│
├── Agent
│
├── Provider
│
├── Trace
│
├── Experiment
│
├── Evaluator
│
├── Knowledge
│
└── Workloads
     ├── Survey
     ├── Research
     ├── QA
     ├── Extraction
     ├── Classification
     ├── Coding
     ├── Tool use
     └── Custom
```

Then:

```text
Survey
```

becomes one workload implementation.

That preserves everything you've already built while removing the conceptual ceiling.

---

# 35. What I think you have achieved so far

Not as a marketing claim, but based directly on the current repository:

### You have already built

```text
Agent identity             ██████████
Agent reproducibility      ██████████
Provider abstraction       ████████░░
Prompt provenance          ██████████
Raw-response auditing      ██████████
RAG provenance             █████████░░
Guardrails                 █████████░░
Sampling                   █████████░░
Reasoning capture          ██████░░░░
Trace visualization        ████████░░
Integrity                  ████████░░
Experiment framework       ███░░░░░░░
Generic evaluations       ██░░░░░░░░
Trajectory evaluation      ██░░░░░░░░
Benchmark matrix           ██░░░░░░░░
KG/ontology experiments    ██░░░░░░░░
OpenTelemetry              ░░░░░░░░░░
```

The last few areas are not missing because the project architecture is wrong. They are missing because the current implementation stopped at the **survey-engine milestone**.

The repository itself describes the current build as a working core plus a web UI MVP, with several larger capabilities deliberately deferred. ([PyPI][10])

---

# 36. The first thing I would change

Not add ten more agent features.

I would introduce:

```text
src/symphysis/trace/
```

with something like:

```text
trace/
    models.py
    context.py
    events.py
    recorder.py
    store.py
    manifest.py
    exporters/
        jsonl.py
        otlp.py
```

Then:

```text
src/symphysis/providers/
```

becomes responsible for converting provider-specific outputs to:

```python
ProviderResponse
```

with normalized:

```text
reasoning
usage
tool_calls
timing
response_id
```

Then everything else consumes that normalized representation.

---

# 37. Second major change: introduce ExperimentSpec

Something like:

```python
@dataclass
class ExperimentSpec:

    experiment_id: str

    workload: WorkloadSpec

    models: list[ModelSpec]

    harnesses: list[HarnessSpec]

    knowledge_methods: list[KnowledgeSpec]

    scenarios: list[ScenarioSpec]

    repetitions: int

    evaluators: list[EvaluatorSpec]
```

Symphysis expands it into conditions.

---

# 38. Third: introduce Task/Scenario

This is what lets you escape surveys.

```python
class Scenario(Protocol):

    def setup(self) -> ScenarioState:
        ...

    def execute(
        self,
        agent: Agent,
        state: ScenarioState
    ) -> ScenarioResult:
        ...

    def expected(self) -> ExpectedOutcome:
        ...
```

Then:

```text
SurveyScenario
ResearchScenario
RAGScenario
ToolUseScenario
SecurityScenario
DataHandlingScenario
KGScenario
OntologyScenario
CodingScenario
```

become interchangeable.

---

# 39. Fourth: evaluators become plugins

```python
class Evaluator(Protocol):

    def evaluate(
        self,
        trace: Trace,
        outcome: Outcome
    ) -> EvaluationResult:
        ...
```

For example:

```text
AccuracyEvaluator
GroundednessEvaluator
ToolCorrectnessEvaluator
RetrievalEvaluator
CitationEvaluator
SecurityEvaluator
TrajectoryEvaluator
```

Then experiments can say:

```yaml
evaluators:
  - task_completion
  - groundedness
  - citation_accuracy
  - step_efficiency
  - tool_correctness
  - latency
  - token_cost
```

This is exactly the direction current agent evaluation tooling is taking. ([DeepEval][15])

---

# 40. Fifth: add an experiment comparison engine

This is what turns Symphysis into research tooling.

You want:

```text
condition A
condition B
condition C
```

to produce:

```text
Δ accuracy
Δ groundedness
Δ latency
Δ cost
Δ hallucination
Δ tool errors
Δ retrieval quality
Δ security failures
```

and use repeated trials rather than one run.

Your current system already uses repeated independent samples rather than treating one completion as ground truth. ([GitHub][7])

The next step is to lift that idea from:

```text
multiple samples per agent
```

to:

```text
multiple trials per experimental condition.
```

That is a very natural evolution.

---

# 41. One particularly important concept: “baseline”

Every experiment should automatically have:

```text
B0 = raw model
B1 = model + system prompt
B2 = model + Symphysis harness
B3 = model + knowledge
B4 = model + tools
B5 = model + knowledge + tools
...
```

This allows you to separate:

```text
model capability
```

from:

```text
harness contribution
```

which is precisely what you appear to be interested in academically.

---

# 42. You could make Symphysis answer research questions like

```text
RQ1:
Does RAG improve domain-specific factual accuracy?

RQ2:
Does GraphRAG improve multi-hop reasoning?

RQ3:
Does ontology grounding reduce semantic inconsistencies?

RQ4:
Does a governed agent harness reduce unsafe tool use?

RQ5:
Does reasoning-mode activation improve task completion?

RQ6:
Does the same reasoning model behave differently with and without external knowledge?

RQ7:
How does increased reasoning compute affect latency and accuracy?

RQ8:
How reproducible are results across seeds and repeated trials?
```

And each RQ maps directly onto an experimental configuration.

---

# 43. The most important trace comparison

For your system I would make this first-class:

```text
                WHAT WAS KNOWN?
                       │
                       v
                WHAT WAS DONE?
                       │
                       v
              WHAT DID MODEL SAY?
                       │
                       v
             WHAT DID MODEL REPORT
               AS ITS REASONING?
                       │
                       v
             WHAT ACTUALLY HAPPENED?
                       │
                       v
                 WAS IT CORRECT?
```

That separates:

```text
evidence
action
claimed reasoning
observable reasoning
outcome
```

This is a much stronger scientific model of agent behavior than simply storing chain-of-thought.

---

# 44. One subtle but very important improvement

Your current documentation calls Ollama's `message.thinking`:

> “the model's actual reasoning process”

That wording should be changed.

The implementation can indeed record the raw reasoning field returned by the model. But scientifically, you should call it something like:

> **provider-returned native reasoning trace**

or:

> **model-generated reasoning artifact**

because current research demonstrates that observable chain-of-thought is not necessarily faithful to the causal reasoning underlying an output. ([Anthropic][26])

That terminology will protect Symphysis from making an unnecessarily strong research claim.

---

# 45. The resulting architecture

I would ultimately aim for:

```text
                         SYMPHYSIS
                             │
             ┌───────────────┴────────────────┐
             │                                │
       EXPERIMENT ENGINE                 AGENT RUNTIME
             │                                │
       ExperimentSpec                    Agent Passport
             │                                │
       Scenario/Task                     Model Adapter
             │                                │
       Condition Matrix                  Knowledge Layer
             │                                │
             └───────────────┬────────────────┘
                             │
                         TRACE ENGINE
                             │
          ┌──────────────────┼──────────────────┐
          │                  │                  │
      MODEL EVENTS       TOOL EVENTS       KNOWLEDGE
          │                  │                  │
      reasoning          tool calls         RAG/KG/Ontology
          │                  │                  │
          └──────────────────┼──────────────────┘
                             │
                       EVENT STORE
                             │
                   ┌─────────┴─────────┐
                   │                   │
                Evaluators          Integrity
                   │                   │
                   └─────────┬─────────┘
                             │
                      EXPERIMENT ANALYSIS
                             │
             ┌───────────────┼────────────────┐
             │               │                │
          Metrics         Comparisons       Reports
             │               │                │
             └───────────────┼────────────────┘
                             │
                    OTEL / Phoenix / etc.
```

---

# 46. My recommended development order

I would **not** rewrite Symphysis.

I would evolve it in this sequence:

### Stage 1. Normalize provider responses

Add:

```text
ReasoningEvidence
ToolCall
Usage
Timing
ResponseMetadata
```

and implement them first for:

```text
Ollama
OpenAI
Anthropic
Gemini
OpenAI-compatible
```

This is the most immediate missing piece.

### Stage 2. Create the trace subsystem

Introduce:

```text
trace_id
span_id
parent_span_id
event_id
experiment_id
condition_id
trial_id
```

and turn `conversation.jsonl` into a proper event stream.

### Stage 3. Generalize the workload

Extract:

```text
Survey
```

from:

```text
Experiment
```

### Stage 4. Introduce ExperimentSpec

Allow factorial experiments across:

```text
models
harnesses
knowledge systems
reasoning modes
tools
datasets
```

### Stage 5. Introduce evaluators

Start with:

```text
correctness
groundedness
citation
trajectory
tool selection
latency
cost
security
```

### Stage 6. Add statistical comparison

Use repeated trials and paired comparisons rather than single-run rankings.

### Stage 7. Add OpenTelemetry export

Make Symphysis traces consumable by external observability systems.

### Stage 8. Add specialized research modules

Then build:

```text
RAG evaluation
GraphRAG evaluation
Ontology evaluation
reasoning evaluation
security evaluation
agent passport evaluation
multi-agent evaluation
```

---

# 47. The most important conclusion for Symphysis

You do **not** need to build:

> “a tool that captures the hidden thoughts of LLMs.”

That is not possible uniformly across providers, and even exposed chain-of-thought cannot be treated as guaranteed ground truth.

You can build something more useful:

> **A model- and framework-independent experimental harness that records the complete observable execution of an AI system, including provider-returned reasoning evidence when available, and evaluates how models, harnesses, knowledge systems, tools, policies and configurations affect outcomes.**

That is much closer to the tool you originally described.

And your existing Symphysis code is already surprisingly close to the first half of that architecture. The current system has already solved identity, configuration, provenance, RAG grounding, repeated sampling, guardrails, raw-output auditing and trace visualization. ([GitHub][23])

The **main architectural transition now is from “survey run trace” to “general experimental execution trace.”**

That transition would let you retain the survey functionality while turning:

```text
Symphysis: AI Research Survey Engine
```

into something conceptually closer to:

```text
Symphysis
AI Agent Experimentation & Evaluation Harness
```

with surveys being its first workload.

The current ecosystem strongly supports this direction: OpenAI's agent tooling, OpenTelemetry's emerging GenAI conventions, Inspect AI, Phoenix, Langfuse and DeepEval are all converging on traces, spans, tool events, retrieval events and trajectory-level evaluation rather than treating the final answer as the entire unit of analysis. ([OpenAI GitHub][14])

For your particular research agenda, I would make **`Trace + ExperimentSpec + Agent Passport + Evaluators` the four foundational primitives of Symphysis**. Everything else, including surveys, RAG, GraphRAG, ontologies, debate, security tests and future agent spawning, can then plug into those four primitives.

Yes. That is exactly how I would evolve Symphysis.

### 1. Symphysis becomes an experiment orchestrator

You should eventually be able to specify something like:

```yaml
experiment:
  objective: "Test ontology generation from technical documents"

  documents:
    - docs/turbine_manual.pdf
    - docs/failure_reports.pdf

  models:
    - qwen
    - llama
    - deepseek

  knowledge:
    - none
    - rag
    - knowledge_graph
    - ontology
    - graph_rag

  reasoning:
    - native
    - disabled

  agents:
    - researcher
    - ontology_builder
    - validator

  evaluations:
    - ontology_consistency
    - factual_grounding
    - reasoning_trace
    - completeness

  repetitions: 10
```

Then:

```bash
symphysis experiment run experiment.yaml
```

Symphysis would automatically:

```text
Create experiment
      ↓
Create agents
      ↓
Create agent passports
      ↓
Build required pipeline
      ↓
Load documents
      ↓
Build/query KG or ontology
      ↓
Run models
      ↓
Capture reasoning + tool + retrieval traces
      ↓
Evaluate outputs
      ↓
Repeat experiments
      ↓
Compare conditions
      ↓
Generate report
```

So yes, **Symphysis can become a general AI experimentation engine**, where you describe the experiment and it constructs the execution pipeline.

---

### 2. And yes, multi-agent debate should absolutely be optional

I would **not** make debate part of the core agent architecture.

Instead:

```text
                    Symphysis
                        |
              Experiment Scenario
                        |
       ┌────────────────┼────────────────┐
       │                │                │
    Survey          Ontology          Security
       │             Research          Test
       │                │                │
 Bayesian          Multi-agent       Red-team
 Delphi            debate?           agents?
 Best/Worst             │                │
 Consensus              optional        optional
```

For example:

**Survey experiment**

```text
Agents
 ├── Independent respondent 1
 ├── Independent respondent 2
 ├── Independent respondent 3
 └── ...
       ↓
Bayesian / Delphi / Best-Worst analysis
```

No debate required.

**Ontology-generation experiment**

```text
Researcher Agent
       ↓
Ontology Builder
       ↓
Critic Agent
       ↓
Ontology Validator
```

Debate could be enabled if that is what you are testing.

**Security experiment**

```text
Target Agent
      ↕
Attacker Agent
      ↕
Defender Agent
```

Again, scenario-dependent.

---

### 3. This gives Symphysis a very clean principle

> **The scenario defines the topology.**

Not:

> Every experiment is a multi-agent system.

So you could have:

```text
single-agent
multi-agent pipeline
parallel agents
hierarchical agents
debate
Delphi
Bayesian aggregation
human-in-the-loop
agent spawning
agent → tool → agent
```

as **execution patterns** that Symphysis can select depending on the experiment.

That is, in my view, the right architecture for what you are trying to build.


[1]: https://www.anthropic.com/research/measuring-faithfulness-in-chain-of-thought-reasoning?utm_source=chatgpt.com "Measuring faithfulness in Chain-of-Thought reasoning \ Anthropic"
[2]: https://developers.openai.com/api/docs/guides/reasoning?utm_source=chatgpt.com "Reasoning models | OpenAI API"
[3]: https://platform.claude.com/docs/en/docs/build-with-claude/extended-thinking?utm_source=chatgpt.com "Extended thinking - Claude Platform Docs"
[4]: https://ai.google.dev/gemini-api/docs/thinking?utm_source=chatgpt.com "Gemini thinking  |  Gemini API  |  Google AI for Developers"
[5]: https://ai.google.dev/gemini-api/docs/generate-content/thought-signatures?utm_source=chatgpt.com "Thought signatures  |  Gemini Generate Content API (Legacy)  |  Google AI for Developers"
[6]: https://github.com/vllm-project/vllm/blob/main/docs/features/reasoning_outputs.md?utm_source=chatgpt.com "vllm/docs/features/reasoning_outputs.md at main · vllm-project/vllm · GitHub"
[7]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/src/symphysis/storage.py "symphysis-ai-research-survey-engine/src/symphysis/storage.py at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[8]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/docs/development/changelog.md "symphysis-ai-research-survey-engine/docs/development/changelog.md at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[9]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/src/symphysis/providers/base.py "symphysis-ai-research-survey-engine/src/symphysis/providers/base.py at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[10]: https://pypi.org/project/symphysis/ "symphysis · PyPI"
[11]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/docs/architecture/architecture-overview.md "symphysis-ai-research-survey-engine/docs/architecture/architecture-overview.md at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[12]: https://github.com/open-telemetry/semantic-conventions/blob/main/docs/registry/attributes/gen-ai.md?utm_source=chatgpt.com "semantic-conventions/docs/registry/attributes/gen-ai.md at main · open-telemetry/semantic-conventions · GitHub"
[13]: https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/registry/attributes/gen-ai.md?utm_source=chatgpt.com "semantic-conventions-genai/docs/registry/attributes/gen-ai.md at main · open-telemetry/semantic-conventions-genai · GitHub"
[14]: https://openai.github.io/openai-agents-python/tracing/?utm_source=chatgpt.com "Tracing - OpenAI Agents SDK"
[15]: https://deepeval.com/docs/getting-started-agents?utm_source=chatgpt.com "AI Agent Evaluation Quickstart | DeepEval - The LLM Evaluation Framework"
[16]: https://github.com/confident-ai/deepeval/blob/main/docs/content/guides/guides-ai-agent-evaluation.mdx?utm_source=chatgpt.com "deepeval/docs/content/guides/guides-ai-agent-evaluation.mdx at main · confident-ai/deepeval · GitHub"
[17]: https://inspect.aisi.org.uk/reference/?utm_source=chatgpt.com "Reference – Inspect"
[18]: https://inspect.aisi.org.uk/control-channel.html?utm_source=chatgpt.com "Control Channel – Inspect"
[19]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/src/symphysis/providers/openai_compatible.py "symphysis-ai-research-survey-engine/src/symphysis/providers/openai_compatible.py at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[20]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/src/symphysis/providers/anthropic_provider.py "symphysis-ai-research-survey-engine/src/symphysis/providers/anthropic_provider.py at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[21]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/src/symphysis/providers/ollama_provider.py "symphysis-ai-research-survey-engine/src/symphysis/providers/ollama_provider.py at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[22]: https://deepeval.com/guides/guides-ai-agent-evaluation-metrics?utm_source=chatgpt.com "AI Agent Evaluation Metrics | DeepEval - The LLM Evaluation Framework"
[23]: https://github.com/sage-khan/symphysis-ai-research-survey-engine/blob/main/README.md "symphysis-ai-research-survey-engine/README.md at main · sage-khan/symphysis-ai-research-survey-engine · GitHub"
[24]: https://langfuse.com/docs/observability/features/observation-types?utm_source=chatgpt.com "Observation Types - Langfuse"
[25]: https://arize.com/docs/phoenix/tracing?utm_source=chatgpt.com "Tracing Tutorial - Phoenix"
[26]: https://www.anthropic.com/research/reasoning-models-dont-say-think?trk=article-ssr-frontend-pulse_little-text-block&utm_source=chatgpt.com "Reasoning models don't always say what they think \ Anthropic"



