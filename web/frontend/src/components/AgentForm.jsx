import { useEffect, useState } from "react";
import { api } from "../api.js";
import { Check, Field, ModelPicker, Notice } from "./ui.jsx";

// Used only while the backend's own defaults (config/defaults.yaml) cannot be read.
const FALLBACK_DENYLIST = ["ignore (all|any|the) (previous|prior|above) instructions", "sk-[A-Za-z0-9]{20,}", "-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"];
const HARNESS = { own_view_first: true, review: true, section_size: 8, max_tool_calls: 6, max_seconds: 3600, max_total_tokens: null };

const blank = (cfg = {}) => ({
  agent_id: "", display_name: "", expertise: "", role_pack: null, rulefile: "", role: "", role_description: "", system_prompt_override: "",
  runtime_backend: "expert", qa_precheck: false, harness: HARNESS, tools: [],
  model: { provider: "ollama", name: "", temperature: 0.7, max_tokens: 4096, top_p: 1.0, seed: 42, think: null, ...cfg.model_defaults },
  rag: { enabled: false, corpus_path: "", top_k: cfg.rag_defaults?.top_k ?? 5 },
  sampling: { repeats: 3, max_retries_on_malformed: 2, agreement_threshold: 0, ...cfg.sampling_defaults },
  permissions: { data_scopes: [], allowed_providers: null, max_cost_usd: null, network: [] },
  guardrails: { denylist_patterns: cfg.guardrail_default_denylist?.length ? cfg.guardrail_default_denylist : FALLBACK_DENYLIST },
});
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "").slice(0, 60);
const RUNTIMES = [
  ["expert", "Expert", "Looks up evidence, answers section by section, corrects faulty answers and has them reviewed."],
  ["direct_completion", "Direct", "One call per section, with faulty answers corrected. No searching, no review. Fastest."],
  ["openmanus", "Isolated", "Runs in its own process through OpenManus. For Best-Worst and AHP studies set up for it."],
];

function Num({ label, hint, help, value, onChange, optional, ...input }) {
  return (
    <Field label={label} hint={hint} help={help}>
      <input type="number" value={value ?? ""} placeholder={optional ? "No limit" : undefined} {...input}
        onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))} />
    </Field>
  );
}

export default function AgentForm({ surveyId, scope = "survey", existing, onSaved, onCancel }) {
  const [form, setForm] = useState(() => existing
    ? { ...existing, runtime_backend: existing.runtime_backend || "direct_completion", harness: { ...HARNESS, ...existing.harness } } : blank());
  const [rolePacks, setRolePacks] = useState([]);
  const [bases, setBases] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const isEdit = Boolean(existing);

  useEffect(() => {
    api.listRolePacks().then(setRolePacks).catch(() => {});
    api.listKnowledgeBases().then(setBases).catch(() => {});
    if (!isEdit) api.getAppConfig().then((cfg) => setForm((f) => ({ ...blank(cfg), role: f.role, role_description: f.role_description }))).catch(() => {});
  }, [isEdit]);

  function set(path, value) {
    setForm((prev) => {
      const next = structuredClone(prev);
      const keys = path.split(".");
      const last = keys.pop();
      keys.reduce((o, k) => o[k], next)[last] = value;
      return next;
    });
  }
  const text = (path, value) => ({ value: value ?? "", onChange: (e) => set(path, e.target.value) });

  async function save() {
    setBusy(true);
    setError(null);
    try {
      const agent_id = isEdit ? form.agent_id : form.agent_id || slug(form.role);
      if (!agent_id || !form.role_description.trim() || !form.model.name) throw new Error("A role, a description and a model are needed.");
      const corpus_path = form.rag.enabled ? form.rag.corpus_path : null;
      if (form.rag.enabled && !corpus_path) throw new Error("Choose the documents this agent may read, or turn them off.");
      // The run refuses a corpus outside the agent's data scopes, so the chosen one is added to them.
      const scopes = form.permissions.data_scopes;
      const data_scopes = corpus_path && !scopes.some((s) => s === corpus_path || s === `${corpus_path}/**`) ? [...scopes, `${corpus_path}/**`] : scopes;
      const body = { ...form, agent_id, system_prompt_override: form.system_prompt_override || null, rag: { ...form.rag, corpus_path }, permissions: { ...form.permissions, data_scopes } };
      if (scope === "library") await (isEdit ? api.updateLibraryAgent(agent_id, body) : api.createLibraryAgent(body));
      else await (isEdit ? api.updateAgent(surveyId, agent_id, body) : api.createAgent(surveyId, body));
      onSaved();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  const web = form.tools.includes("web_search");
  const expert = form.runtime_backend === "expert";
  return (
    <form className="panel pad stack-lg" onSubmit={(e) => { e.preventDefault(); save(); }}>
      <div className="between">
        <h2>{isEdit ? form.display_name || form.role : "New agent"}</h2>
        <button type="button" className="btn" onClick={onCancel}>Cancel</button>
      </div>

      <fieldset>
        <legend>Person</legend>
        <div className="grid-2">
          <Field label="Role"><input {...text("role", form.role)} required placeholder="Quantity surveyor" /></Field>
          <Field label="Name shown"><input {...text("display_name", form.display_name)} placeholder={form.role} /></Field>
        </div>
        <Field label="Description" hint="What this person decides or signs, on what kind of project, what goes wrong for them, and what they distrust. Concrete work makes better answers than praise.">
          <textarea rows={4} required {...text("role_description", form.role_description)} />
        </Field>
        <div className="grid-2">
          <Field label="Expertise"><input {...text("expertise", form.expertise)} placeholder="Contract claims, cost control" /></Field>
          <Field label="Field primer" hint={rolePacks.find((p) => p.id === form.role_pack)?.summary || "A short text on standards and common failures in one field."}>
            <select value={form.role_pack || ""} onChange={(e) => set("role_pack", e.target.value || null)}>
              <option value="">None</option>
              {rolePacks.map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
            </select>
          </Field>
        </div>
      </fieldset>

      <fieldset>
        <legend>Model</legend>
        <div className="grid-2">
          <ModelPicker manual provider={form.model.provider} model={form.model.name} onChange={(provider, name) => setForm((f) => ({
            ...f, model: { ...f.model, provider, name },
            permissions: { ...f.permissions, allowed_providers: f.permissions.allowed_providers && [...new Set([...f.permissions.allowed_providers, provider])] } }))} />
        </div>
        <div className="grid-3">
          <Num label="Repeats" min={1} value={form.sampling.repeats} onChange={(v) => set("sampling.repeats", v ?? 1)} hint="Every second repeat shows the options in reverse order." />
          <Num label="Temperature" min={0} max={2} step={0.1} value={form.model.temperature} onChange={(v) => set("model.temperature", v ?? 0)} hint="0 repeats itself, 1 varies." />
          <Num label="Longest reply, tokens" min={256} value={form.model.max_tokens} onChange={(v) => set("model.max_tokens", v ?? 4096)} hint="Raise it if replies are cut off." />
        </div>
      </fieldset>

      <fieldset>
        <legend>Way of working</legend>
        <div className="grid-3" role="radiogroup" aria-label="Way of working">
          {RUNTIMES.map(([k, name, what]) => (
            <label key={k} className="check"><input type="radio" name="runtime" checked={form.runtime_backend === k} onChange={() => set("runtime_backend", k)} />
              <span><strong>{name}</strong><br /><span className="hint">{what}</span></span></label>
          ))}
        </div>
        {expert && <Check label="Own view first" hint="The agent answers from its field before it sees any evidence, then decides what the evidence changes. One more call per section."
          checked={form.harness.own_view_first} onChange={(e) => set("harness.own_view_first", e.target.checked)} />}
        {expert && <Check label="Review the answers" hint="A second conversation looks for reasons that do not support the answer. One or two more calls per section."
          checked={form.harness.review} onChange={(e) => set("harness.review", e.target.checked)} />}
      </fieldset>

      <fieldset>
        <legend>Sources</legend>
        <div className="hint">The survey's own Knowledge files are always available.</div>
        <Check label="Own documents" checked={form.rag.enabled} onChange={(e) => set("rag.enabled", e.target.checked)} hint="A knowledge base only this agent reads." />
        {form.rag.enabled && (
          <div className="grid-2">
            <Field label="Knowledge base" hint="Made under Agents, Knowledge.">
              <select value={bases.some((b) => b.corpus_path === form.rag.corpus_path) ? form.rag.corpus_path : ""} onChange={(e) => set("rag.corpus_path", e.target.value)}>
                <option value="">A folder instead</option>
                {bases.map((b) => <option key={b.id} value={b.corpus_path}>{b.name} ({b.file_count})</option>)}
              </select>
            </Field>
            <Field label="Folder" hint="With .md or .txt files, from the project folder."><input className="mono" {...text("rag.corpus_path", form.rag.corpus_path)} /></Field>
          </div>
        )}
        <Check label="Web search" checked={web} hint="Through your own SearXNG server. Without one, the agent is told that the search failed."
          onChange={(e) => set("tools", e.target.checked ? [...form.tools, "web_search"] : form.tools.filter((t) => t !== "web_search"))} />
        {web && (
          <Field label="Only these sites" hint="One per line, such as iso.org. Empty allows every site.">
            <textarea rows={2} value={(form.permissions.network || []).join("\n")} onChange={(e) => set("permissions.network", e.target.value.split("\n"))}
              onBlur={() => set("permissions.network", form.permissions.network.map((h) => h.trim().replace(/^https?:\/\//, "").replace(/\/.*$/, "")).filter(Boolean))} />
          </Field>
        )}
      </fieldset>

      <fieldset>
        <legend>Limits</legend>
        <div className="grid-3">
          <Num label="Cost, USD" optional min={0.01} step={0.01} value={form.permissions.max_cost_usd} onChange={(v) => set("permissions.max_cost_usd", v)}
            hint="The agent stops at this sum. Hosted providers other than OpenRouter need a price in config/defaults.yaml first." />
          {expert && <Num label="Time, minutes" optional min={1} value={form.harness.max_seconds && form.harness.max_seconds / 60} onChange={(v) => set("harness.max_seconds", v && v * 60)} hint="For all repeats together." />}
          <Num label="Tokens" optional min={1000} value={form.harness.max_total_tokens} onChange={(v) => set("harness.max_total_tokens", v)} hint="For all repeats together." />
        </div>
      </fieldset>

      <details>
        <summary>More</summary>
        <div className="stack">
          <Field label="Rules for this agent" hint="Added after the general rules and the survey's rules."><textarea rows={3} {...text("rulefile", form.rulefile)} /></Field>
          <Field label="System prompt" hint="Replaces the standard prompt, role included. Leave empty to use the standard one."><textarea rows={4} {...text("system_prompt_override", form.system_prompt_override)} /></Field>
          <Field label="Blocked patterns" hint="One regular expression per line. A reply or a source that matches is not used.">
            <textarea className="mono" rows={3} value={form.guardrails.denylist_patterns.join("\n")} onChange={(e) => set("guardrails.denylist_patterns", e.target.value.split("\n"))}
              onBlur={() => set("guardrails.denylist_patterns", form.guardrails.denylist_patterns.filter(Boolean))} />
          </Field>
          <div className="grid-3">
            <Num label="Corrections" min={0} value={form.sampling.max_retries_on_malformed} onChange={(v) => set("sampling.max_retries_on_malformed", v ?? 0)} hint="How often faulty answers go back." />
            <Num label="Searches per section" min={0} value={form.harness.max_tool_calls} onChange={(v) => set("harness.max_tool_calls", v ?? 0)} />
            <Num label="Questions per call" min={1} value={form.harness.section_size} onChange={(v) => set("harness.section_size", v ?? 8)} hint="Fewer helps small models." />
            <Num label="Seed" value={form.model.seed} onChange={(v) => set("model.seed", v)} />
            <Num label="Flag below agreement" min={0} max={1} step={0.05} value={form.sampling.agreement_threshold} onChange={(v) => set("sampling.agreement_threshold", v ?? 0)} hint="Share of equal answers across repeats. 0 never flags." />
            <Field label="Thinking" hint="Ollama only. Off is faster.">
              <select value={String(form.model.think ?? "")} onChange={(e) => set("model.think", e.target.value === "" ? null : e.target.value === "true")}>
                <option value="">As the model does</option><option value="true">On</option><option value="false">Off</option>
              </select>
            </Field>
          </div>
          {!isEdit && <Field label="Agent id" hint="Used in file names. Made from the role when empty."><input className="mono" value={form.agent_id} onChange={(e) => set("agent_id", slug(e.target.value))} placeholder={slug(form.role)} /></Field>}
        </div>
      </details>

      {error && <Notice kind="bad">{error}</Notice>}
      <div><button className="btn btn-primary" disabled={busy}>{isEdit ? "Save" : "Add agent"}</button></div>
    </form>
  );
}
