import DOMPurify from "dompurify";
import { marked } from "marked";
import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import HelpTooltip from "./HelpTooltip.jsx";

export function Field({ label, hint, help, children }) {
  return (
    <label className="field">
      <span className="field-label">{label}{help && <HelpTooltip>{help}</HelpTooltip>}</span>
      {children}
      {hint && <span className="hint">{hint}</span>}
    </label>
  );
}

export function Check({ label, hint, ...input }) {
  return (
    <label className="check">
      <input type="checkbox" {...input} />
      <span>{label}{hint && <><br /><span className="hint">{hint}</span></>}</span>
    </label>
  );
}

export function Notice({ kind = "", children }) {
  return <div className={`notice ${kind}`} role={kind === "bad" ? "alert" : undefined}>{children}</div>;
}

/** Asks in place. A browser dialog would stop the page and any run view on it. */
export function ConfirmButton({ label = "Delete", confirm = "Yes, delete", onConfirm, disabled }) {
  const [armed, setArmed] = useState(false);
  if (!armed) return <button type="button" className="btn btn-quiet btn-danger" disabled={disabled} onClick={() => setArmed(true)}>{label}</button>;
  return (
    <span className="row" style={{ display: "inline-flex", flexWrap: "nowrap" }}>
      <button type="button" className="btn btn-danger armed" autoFocus onClick={() => { setArmed(false); onConfirm(); }}>{confirm}</button>
      <button type="button" className="btn btn-quiet" onClick={() => setArmed(false)}>Keep</button>
    </span>
  );
}

/** Reports and traces hold model output, so their HTML is never trusted. */
export function Markdown({ text }) {
  return <div className="markdown-body" dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(marked.parse(text || "")) }} />;
}

export function ModelPicker({ provider, model, onChange, manual = false }) {
  const [providers, setProviders] = useState([]);
  const [catalog, setCatalog] = useState(null);
  useEffect(() => { api.listProviders().then(setProviders).catch(() => {}); }, []);
  useEffect(() => {
    let current = true; // a slow list for the previous provider must not replace this one
    setCatalog(null);
    if (provider !== "manual") {
      api.listModelsForProvider(provider).then((c) => current && setCatalog(c), (e) => current && setCatalog({ models: [], error: e.message }));
    }
    return () => { current = false; };
  }, [provider]);
  const models = catalog?.models || [];
  return (
    <>
      <Field label="Provider" hint={provider === "manual" ? "You paste each prompt into a chat window and the reply back." : null}>
        <select value={provider} onChange={(e) => onChange(e.target.value, "")}>
          {providers.filter((p) => manual || p !== "manual").map((p) => <option key={p}>{p}</option>)}
        </select>
      </Field>
      <Field label="Model" hint={catalog?.error ? `The model list could not be read (${catalog.error}). A typed name is not checked.` : null}>
        {models.length ? (
          <select value={model} onChange={(e) => onChange(provider, e.target.value)}>
            <option value="">Choose a model</option>
            {model && !models.includes(model) && <option value={model}>{model} (not in the list)</option>}
            {models.map((m) => <option key={m}>{m}</option>)}
          </select>
        ) : <input value={model} onChange={(e) => onChange(provider, e.target.value)} placeholder={catalog || provider === "manual" ? "Model name" : "Reading the list"} />}
      </Field>
    </>
  );
}

/** The browser's own dialog: keeps focus inside, closes on Escape. */
export function Dialog({ label, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => { if (!ref.current.open) ref.current.showModal(); }, []);
  return <dialog ref={ref} aria-label={label} onClose={onClose} onClick={(e) => e.target === ref.current && ref.current.close()}>{children}</dialog>;
}

export const seconds = (s) => (s == null ? "" : s < 60 ? `${Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`);
