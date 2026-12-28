import { useEffect, useState } from "react";
import { api } from "../api.js";
import { ModelPicker } from "./ui.jsx";

export function AddFromLibrary({ surveyId, onAdded, onCancel }) {
  const [libraryAgents, setLibraryAgents] = useState([]);
  const [selected, setSelected] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.listLibraryAgents().then(setLibraryAgents);
  }, []);

  async function handleAssign() {
    if (!selected) return;
    setBusy(true);
    setError(null);
    try {
      await api.assignLibraryAgentToSurvey(selected, surveyId);
      onAdded();
    } catch (err) {
      setError(String(err.message || err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel" style={{ padding: 24, marginBottom: 24, display: "flex", gap: 12, alignItems: "flex-end" }}>
      <label style={{ flex: 1 }}>
        <div className="mono-dim">Library agent</div>
        <select value={selected} onChange={(e) => setSelected(e.target.value)} style={{ width: "100%" }}>
          <option value="">select an agent from the library...</option>
          {libraryAgents.map((a) => (
            <option key={a.agent_id} value={a.agent_id}>
              {a.agent_id}: {a.display_name || a.role} ({a.provider}/{a.model})
            </option>
          ))}
        </select>
        {libraryAgents.length === 0 && (
          <div className="mono-dim" style={{ marginTop: 4 }}>
            No library agents yet. Create one on the Agent Library page first.
          </div>
        )}
      </label>
      <button className="btn btn-primary" onClick={handleAssign} disabled={busy || !selected}>
        Add to survey
      </button>
      <button className="btn" onClick={onCancel}>
        Cancel
      </button>
      {error && <div style={{ color: "var(--red)" }}>{error}</div>}
    </div>
  );
}

export function AgentProposer({ surveyId, onApproved, onCancel }) {
  const [requirement, setRequirement] = useState("");
  const [provider, setProvider] = useState("ollama");
  const [model, setModel] = useState("");
  const [proposals, setProposals] = useState(null);
  const [results, setResults] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function handlePropose() {
    setBusy(true);
    setError(null);
    setResults(null);
    try {
      const proposed = await api.proposeAgents(surveyId, { requirement, provider, model });
      setProposals(proposed);
    } catch (err) {
      setError(String(err.message || err));
    } finally {
      setBusy(false);
    }
  }

  function updateProposal(i, field, value) {
    setProposals((prev) => prev.map((p, idx) => (idx === i ? { ...p, [field]: value } : p)));
  }

  function removeProposal(i) {
    setProposals((prev) => prev.filter((_, idx) => idx !== i));
  }

  async function handleApprove() {
    setBusy(true);
    setError(null);
    try {
      const outcome = await api.approveAgents(surveyId, proposals);
      setResults(outcome);
      if (outcome.every((r) => r.status !== "error")) {
        setTimeout(onApproved, 800);
      }
    } catch (err) {
      setError(String(err.message || err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel" style={{ padding: 24, marginBottom: 24 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <h3>Propose a panel</h3>
        <button className="btn" onClick={onCancel}>
          Close
        </button>
      </div>
      <div className="dim prose" style={{ marginBottom: 16 }}>
        A model proposes people, reusing library agents where they fit. Nothing is added until you approve the list.
      </div>

      <label style={{ display: "block", marginBottom: 16 }}>
        <div className="mono-dim">Requirement</div>
        <textarea
          value={requirement}
          onChange={(e) => setRequirement(e.target.value)}
          rows={3}
          placeholder="e.g. I need a panel covering structural engineering, blockchain/DLT, and GDPR compliance for a construction data-trust survey."
          style={{ width: "100%" }}
        />
      </label>

      <div className="grid-2">
        <ModelPicker provider={provider} model={model} onChange={(pr, m) => { setProvider(pr); setModel(m); }} />
      </div>
      <div style={{ margin: "16px 0" }}>
        <button className="btn btn-primary" onClick={handlePropose} disabled={busy || !requirement.trim() || !model}>
          {busy ? "Working" : "Propose"}
        </button>
      </div>

      {error && <div style={{ color: "var(--red)", marginBottom: 16 }}>{error}</div>}

      {proposals && (
        <div>
          <div className="mono-dim" style={{ marginBottom: 8 }}>
            Proposed agents: review and edit before approving
          </div>
          <div className="scroll-x"><table style={{ marginBottom: 16 }}>
            <thead>
              <tr>
                <th>Source</th>
                <th>Agent ID</th>
                <th>Display name</th>
                <th>Role</th>
                <th>Model</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {proposals.map((p, i) => (
                <tr key={i}>
                  <td>{p.source === "library" ? "library (reuse)" : "new"}</td>
                  <td className="mono-dim">{p.agent_id}</td>
                  <td>
                    {p.source === "new" ? (
                      <input
                        value={p.display_name || ""}
                        onChange={(e) => updateProposal(i, "display_name", e.target.value)}
                        style={{ width: "100%" }}
                      />
                    ) : (
                      "-"
                    )}
                  </td>
                  <td>
                    {p.source === "new" ? (
                      <div className="stack" style={{ gap: 6, minWidth: 260 }}>
                        <input aria-label="Role" value={p.role || ""} onChange={(e) => updateProposal(i, "role", e.target.value)} />
                        <textarea aria-label="Description" rows={4} value={p.role_description || ""} onChange={(e) => updateProposal(i, "role_description", e.target.value)} />
                      </div>
                    ) : (
                      "-"
                    )}
                  </td>
                  <td>
                    {p.source === "new" ? (
                      <div>
                        <input
                          value={p.model?.name || ""}
                          onChange={(e) => updateProposal(i, "model", { ...p.model, name: e.target.value })}
                          style={{ width: "100%" }}
                        />
                        {p.model_available === false && (
                          <div style={{ color: "var(--amber)", fontSize: 12 }}>
                            This provider does not list it. Choose another model.
                          </div>
                        )}
                      </div>
                    ) : (
                      "-"
                    )}
                  </td>
                  <td>
                    <button className="btn btn-danger" onClick={() => removeProposal(i)}>
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table></div>
          <button className="btn btn-primary" onClick={handleApprove} disabled={busy || proposals.length === 0}>
            Add to survey
          </button>
        </div>
      )}

      {results && (
        <div style={{ marginTop: 16 }}>
          {results.map((r, i) => (
            <div key={i} className="mono-dim" style={{ color: r.status === "error" ? "var(--red)" : "var(--green)" }}>
              {r.agent_id}: {r.status === "error" ? r.detail : r.status}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
