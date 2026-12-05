---
paths:
  - "**/experiment-record*"
  - "**/preregistration*"
  - "**/PREREGISTRATION*"
  - "**/pre-registration*"
  - "**/experiment/**"
  - "**/experiments/**"
  - "**/results/**"
  - "**/runs/**"
  - "**/harness/**"
  - "**/configs/**"
  - "**/agentic-experiment-design.md"
  - "**/paired_gate.py"
---

# Agentic Experiment Design: Run and Implementation (path-scoped part, split 2026-12-05)

Part of `agentic-experiment-design.md`, whose always-on core holds rules 1 to 13, the terminology and
the limits. This part holds Run and Reliability (rules 14 to 18 and 25 to 28). Rule numbers continue from the core. Mirrored with the core in
every repo that holds it; change all four files together, and keep the design document and the skill
in step as the core's header says.

## Run

14. **Hardware disclosed** with every number: CPU, RAM, GPU and VRAM, driver, engine and version, model tag,
    digest, quantisation, context, parallel slots. The run row carries an engine fingerprint.
15. **Hosted APIs are allowed** when the model does not fit or local is too slow, budget at most 100 EUR per year
    unless the user says otherwise. Label every hosted run (provider, model, date, reason) and say it was not
    local. Never send NADARA or any secret or restricted data to an API.
16. **Prefer the veritas server** for heavy or long work (see gitops.md 6.7). Check the GPU is free first, since
    other jobs share it. Never mix engines inside one comparison.
17. **Do not buy memory first.** Before recommending more VRAM or RAM, try in order: fewer tokens and prefix reuse,
    fewer slots or smaller context, MoE expert offload (`llama-server --n-cpu-moe`), CPU/GPU hybrid runtimes
    (Colibri, KTransformers) after a measured check, hosted API for public data. Lossy KV eviction is not a default
    on extraction tasks. Quantisation changes the model: each one is its own row.
18. **Do not start Docker or install vLLM or SGLang** for a study unless a measured bottleneck needs it.

## Reliability, noise and disclosure (2026-10-14, Dan; from the review batch of that date)

25. **pass^k and state-based grading.** Run each task k times (k at least 3). Report pass@1 (mean success over the
    repeats) and pass^k (share of tasks that succeed in all k repeats): an agent that is right two times in three is
    not reliable. When an agent changes a store or files, grade the final state (expected result present, nothing else
    changed), not the agent's own account of what it did.
26. **Noise band first.** Before comparing conditions, rerun the frozen system at least three times on the evaluation
    set (seeds or repeats). The spread is the noise band. A difference between conditions inside the band is reported
    as no difference. The band goes in the record.
27. **Ten-field harness disclosure** (extends 13). Every result states: (1) loop and stop conditions (step, turn,
    time limits); (2) tools and how they are offered (all in the prompt or on demand); (3) providers and routing;
    (4) prompt construction (rules, skills, cards, retrieved text, order, hashes); (5) memory and session (what
    persists, compaction); (6) planning and reasoning mode (planner, thinking budget); (7) extension points used
    (hooks, MCP, plugins); (8) interface (API, CLI, client and version); (9) failure handling (retries, repair, what
    happens on a format error, whether a failed run still emits an artefact); (10) security model (sandbox,
    permissions, network).
28. **Go or no-go before adding an LLM step.** Where deterministic code already does a job, write down before the run:
    the baseline score, the minimum gain that justifies the LLM step, and the latency and cost ceilings. Check that
    the baseline in the comparison is the real code, not a simplified copy. Decide by the pre-written threshold.

