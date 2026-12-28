import { useState } from "react";
import { api } from "../api.js";
import QuestionEditor, { cleaned } from "../components/QuestionEditor.jsx";
import { Field, ModelPicker, Notice } from "../components/ui.jsx";

const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/(^-|-$)/g, "").slice(0, 60);
const EMPTY = { sections: [{ id: "s1", title: "Questions" }], questions: [] };
const TYPES = [
  ["questionnaire", "Questionnaire", "Choices, scales, rankings, numbers and open answers."],
  ["bwm", "Best-Worst Method", "Weights for 3 to 10 criteria, from each agent's best and worst."],
  ["ahp", "Analytic Hierarchy Process", "Weights from comparing every pair. Best below 8 criteria."],
];

function Criteria({ value, onChange }) {
  const set = (i, k, v) => onChange(value.map((c, n) => (n === i ? { ...c, [k]: v } : c)));
  return (
    <div className="stack">
      {value.map((c, i) => (
        <div key={i} style={{ display: "grid", gridTemplateColumns: "90px minmax(0, 1fr) auto", gap: 8 }}>
          <input aria-label={`Code of criterion ${i + 1}`} value={c.code} placeholder="Code" onChange={(e) => set(i, "code", e.target.value)} />
          <input aria-label={`Criterion ${i + 1}`} value={c.label} placeholder="Name: what it means" onChange={(e) => set(i, "label", e.target.value)} />
          <button type="button" className="btn btn-quiet btn-danger" onClick={() => onChange(value.filter((_, n) => n !== i))}>Remove</button>
        </div>
      ))}
      <div><button type="button" className="btn" onClick={() => onChange([...value, { code: "", label: "" }])}>Add criterion</button></div>
    </div>
  );
}

export default function NewSurveyPage() {
  const [source, setSource] = useState("file");
  const [draft, setDraft] = useState(null);
  const [document, setDocument] = useState(null); // text of the uploaded file, for a second reading by a model
  const [warnings, setWarnings] = useState([]);
  const [concept, setConcept] = useState("");
  const [llm, setLlm] = useState({ provider: "ollama", model: "" });
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null);
  const set = (change) => setDraft((d) => ({ ...d, ...change }));

  async function work(label, fn) {
    setBusy(label);
    setError(null);
    try { await fn(); } catch (e) { setError(e.message); } finally { setBusy(null); }
  }
  const blank = { title: "", description: "", instrument: "questionnaire", questionnaire: EMPTY, criteria: [] };

  const readFile = (file) => file && work("Reading the document", async () => {
    const r = await api.parseDocument(file);
    const asked = r.questionnaire.questions.length > 0;
    setDraft({ ...blank, title: r.title || file.name.replace(/\.[^.]+$/, ""), questionnaire: asked ? r.questionnaire : EMPTY, criteria: r.criteria,
      instrument: r.instrument || (asked ? "questionnaire" : r.criteria.length ? "bwm" : "questionnaire") });
    setWarnings(r.warnings);
    setDocument(r.text || null);
  });
  const readAgain = () => work("The model reads the document", async () => {
    const r = await api.parseWithModel(document, llm.provider, llm.model);
    set({ questionnaire: r.questionnaire, instrument: "questionnaire" });
    setWarnings(r.warnings);
  });
  const propose = () => work("The model drafts the survey", async () => {
    const r = await api.proposeSurveyConcept(concept, llm.provider, llm.model);
    setDraft({ ...blank, ...r, questionnaire: r.questionnaire || EMPTY, criteria: r.criteria || [] });
    setWarnings([`Drafted by a model. ${r.instrument_justification}`]);
  });
  const create = () => work("Creating", async () => {
    const id = slug(draft.title);
    if (!id) throw new Error("Give the survey a title.");
    const { title, description, instrument } = draft;
    await api.createSurvey({ id, title, description, instrument, ...(instrument === "questionnaire" ? { questionnaire: cleaned(draft.questionnaire) }
      : { criteria: draft.criteria.filter((c) => c.code.trim() && c.label.trim()) }) });
    window.location.hash = `#/surveys/${id}/panel`;
  });

  return (
    <div className="stack-lg">
      <div className="between"><h1>New survey</h1><a className="btn" href="#/surveys">Cancel</a></div>

      <div className="tabs" role="tablist">
        {[["file", "Document"], ["describe", "Description"], ["write", "By hand"]].map(([k, l]) => (
          <button key={k} role="tab" aria-selected={source === k} onClick={() => { setSource(k); if (k === "write" && !draft) setDraft(blank); }}>{l}</button>
        ))}
      </div>

      {source === "file" && (
        <Field label="Survey document" hint="PDF, Word, Markdown, plain text or LimeSurvey .lss, up to 20 MB. Nothing is saved until you create the survey.">
          <input type="file" accept=".pdf,.docx,.md,.markdown,.txt,.lss,.xml" disabled={Boolean(busy)} onChange={(e) => readFile(e.target.files[0])} />
        </Field>
      )}
      {source === "describe" && (
        <div className="stack">
          <Field label="What do you want to find out?" hint="A model drafts the survey. You edit it before anything is created.">
            <textarea rows={4} value={concept} onChange={(e) => setConcept(e.target.value)} />
          </Field>
          <div className="grid-2"><ModelPicker {...llm} onChange={(provider, model) => setLlm({ provider, model })} /></div>
          <div><button className="btn" disabled={Boolean(busy) || !concept.trim() || !llm.model} onClick={propose}>Draft</button></div>
        </div>
      )}

      {busy && <Notice>{busy}…</Notice>}
      {error && <Notice kind="bad">{error}</Notice>}
      {draft && warnings.length > 0 && <Notice kind="warn">{warnings.join("\n")}</Notice>}

      {draft && (
        <>
          {source === "file" && document && draft.instrument === "questionnaire" && (
            <details>
              <summary>Questions missing or mixed up? Let a model read it</summary>
              <div className="stack">
                <div className="hint prose">It can only mark text that is in the document. Anything else it returns is left out and listed. With a hosted provider, the document is sent there.</div>
                <div className="grid-2"><ModelPicker {...llm} onChange={(provider, model) => setLlm({ provider, model })} /></div>
                <div><button className="btn" disabled={Boolean(busy) || !llm.model} onClick={readAgain}>Read again</button></div>
              </div>
            </details>
          )}
          <Field label="Title"><input value={draft.title} onChange={(e) => set({ title: e.target.value })} /></Field>
          <Field label="About the survey" hint="Agents read this before they answer.">
            <textarea rows={2} value={draft.description} onChange={(e) => set({ description: e.target.value })} />
          </Field>
          <div className="grid-3" role="radiogroup" aria-label="Type">
            {TYPES.map(([k, name, what]) => (
              <label key={k} className="panel check" style={{ padding: 14, borderColor: draft.instrument === k ? "var(--amber)" : undefined }}>
                <input type="radio" name="type" checked={draft.instrument === k} onChange={() => set({ instrument: k })} />
                <span><strong>{name}</strong><br /><span className="hint">{what}</span></span>
              </label>
            ))}
          </div>
          {draft.instrument === "questionnaire"
            ? <QuestionEditor value={draft.questionnaire} onChange={(questionnaire) => set({ questionnaire })} />
            : <Criteria value={draft.criteria} onChange={(criteria) => set({ criteria })} />}
          <div><button className="btn btn-primary" disabled={Boolean(busy)} onClick={create}>Create survey</button></div>
        </>
      )}
    </div>
  );
}
