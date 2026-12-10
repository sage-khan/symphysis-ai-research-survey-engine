# DGX Spark LLM Server: Read the Doc Before Using It

**Standing instruction, 2026-11-06 (Dan).** The lab's NVIDIA DGX Spark is the research-only LLM server for our experiments
and projects. Full documentation (hardware, Tailscale, SSH, Ollama, Open WebUI, vLLM, model store, memory budget, how to
call it, admin, open items): `~/ProgramFiles/project-veritas/docs/infrastructure/dgx-spark-llm-server.md`
(github.com/sage-khan/project-veritas, same path). **Read it before any run, setup step or model download on the Spark.**
Mirrored in `project-veritas`, `project-cogtwins`, `a2a-mcp-pqc`, `ontology-extraction-llm-pdf`, `VKG4SCADA-Wind`, `trustrouter`, `inverse-GNN-attack-defence`,
`fca-guided-ontology-gen-llms`, `agenticai-polyglot-dataops-security`, `symphysis-ai-research-survey-engine`, `subskill-subrules`, `ai-enhanced-nanoparticle-design-optimization`,
`aps-ontology-poisoning-review`, `aps-study5`, `SLM-wsp4sparql`, `wind-blade-damage-classifier-shapbpt` and
`wsp-unlearning-tofu` (`.claude/rules/dgx-spark-llm-server.md` in each). Change all together, and update the doc first.

- **Where:** Tailscale name `dgx-spark`, address `100.87.205.89`, SSH `ssh dgx-spark-1` (key-based, port 2222, user `cognitia_1_ipmlab`;
  alias in the laptop's `~/.ssh/config`, see doc section 4.5; Tailscale SSH browser check is the fallback and an agent never signs in). Credentials only in `project-veritas/docs/internal/spark.md` (gitignored);
  never copy them anywhere. Use `sudo docker`.
- **Endpoints, Tailscale only:** Ollama `:11434` (native and `/v1`), Open WebUI `:28417`, vLLM `:8000` and up (API key, once
  launched). Read the base URL from `SPARK_OLLAMA_URL` / `SPARK_VLLM_URL`, never hard-code it.
- **Nothing leaves the lab.** No hosted APIs and no Ollama cloud models from the Spark; models only come in. Restricted data
  (NADARA, company data) goes only through our harness to its local endpoints, never into Open WebUI and never to an API.
- **Which machine:** models above 16 GB of weights and multi-user serving go to the Spark; studies already run on
  `veritas` stay there. Spark Ollama 0.40.21 (since 2026-12-09 19:46; 0.40.15 before), Spark vLLM and `veritas` Ollama 0.35.0 are separate engine conditions, and so are the two Spark Ollama versions: never mix
  them in one comparison, never rerun a `veritas` baseline on the Spark.
- **CogTwins LLM calls go to the Spark (Dan, 2026-12-07).** Every CogTwins stack on `veritas` reads its LLM endpoint
  from `SPARK_OLLAMA_URL`, so the `veritas` GPU stays free for other experiments. Frozen `veritas` studies are not rerun
  on the Spark; to reproduce one, set `OLLAMA_HOST` to the `veritas` Ollama for that run (doc section 7.1).
- **Shared machine:** before a timed run check `/api/ps`, `sudo docker ps` and plain `nvidia-smi` (query fields show N/A on
  unified memory); never time a run while another engine or user is busy. Record the engine fingerprint (machine, engine
  and version, model tag and digest or HF revision, quantisation, context, slots, KV type) in every run row.
- **GPU check before every run (2026-11-09).** Ollama on the Spark silently ran on the CPU until a damaged CUDA library was
  replaced. Before a run, `ollama ps` must say `100% GPU`; a CPU run is a harness error (doc section 5.1 and
  `docs/infrastructure/dgx-spark/ollama-cpu-fallback-fix-2026-11-09.md`). Check bytes on disk or a test call, not a log line.
- **Fit before load (2026-12-10).** Unified memory gives no clean out-of-memory error. A model that does not fit beside
  vLLM hangs the whole Spark (mistral-large:123b did, for ten hours, vLLM users included). Before loading, the model's real footprint plus about 8 GiB must fit in
  `MemAvailable`. `ollama ps` understates it by 7 to 10 GiB on the Spark, so use the measured drop in `MemAvailable` from
  an earlier load at the same context, or ps size plus about 16 GiB; a larger `num_ctx` adds KV cache. If it does not fit,
  wait for a window with vLLM stopped (doc section 6). A run that loads several models carries a watch that stops it and
  unloads its own model when `MemAvailable` falls below about 3 GiB (llama4:scout left only 2 GiB on 2026-12-10).
- **Offline, SSH-check timeout, out-of-memory at load, Wi-Fi drop** are harness errors, never model failures.
