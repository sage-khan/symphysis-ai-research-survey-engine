import { useEffect, useState } from "react";
import { api } from "../api.js";
import AgentForm from "../components/AgentForm.jsx";
import KnowledgeBasesTab from "../components/KnowledgeBasesTab.jsx";
import { RUNTIME } from "../components/PanelTab.jsx";
import { ConfirmButton } from "../components/ui.jsx";

export default function AgentLibraryPage() {
  const [tab, setTab] = useState("agents"); // "agents" | "knowledge-bases"
  const [agents, setAgents] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);

  async function refresh() {
    setLoading(true);
    try {
      setAgents(await api.listLibraryAgents());
      setLoadError(null);
    } catch (err) {
      setLoadError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function handleDelete(agentId) {
    try {
      await api.deleteLibraryAgent(agentId);
    } catch (err) {
      setLoadError(err.message);
      return;
    }
    refresh();
  }

  return (
    <div>
      <div style={{ marginBottom: 20 }}>
        <h1>Agents</h1>
      </div>

      <div className="tabs" role="tablist" style={{ marginBottom: 24 }}>
        {[["agents", "Library"], ["knowledge-bases", "Knowledge"]].map(([k, l]) => <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}>{l}</button>)}
      </div>

      {tab === "knowledge-bases" ? (
        <KnowledgeBasesTab />
      ) : (
        <>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 28 }}>
        {loadError ? <div style={{ color: "var(--red)" }} role="alert">{loadError}</div> : (
        <div className="mono-dim">
          Agents you can add to any survey, from its Panel tab.
        </div>)}
        <button
          className="btn btn-primary"
          onClick={() => {
            setEditing(null);
            setShowForm(true);
          }}
        >
          New agent
        </button>
      </div>

      {showForm && (
        <AgentForm
          key={editing?.agent_id}
          scope="library"
          existing={editing}
          onSaved={() => {
            setShowForm(false);
            refresh();
          }}
          onCancel={() => setShowForm(false)}
        />
      )}

      <div className="panel">
        <table>
          <thead>
            <tr>
<th>Agent</th><th>Model</th><th>Works</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {agents.map((a) => (
              <tr key={a.agent_id}>
                <td><strong>{a.display_name || a.role}</strong>{a.expertise && <div className="dim">{a.expertise}</div>}</td>
                <td className="mono">{a.provider}/{a.model}</td>
                <td>{RUNTIME[a.runtime_backend] || a.runtime_backend}</td>
                <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                  <button
                    className="btn btn-quiet"
                    onClick={async () => {
                      setEditing(await api.getLibraryAgent(a.agent_id));
                      setShowForm(true);
                    }}
                    style={{ marginRight: 6 }}
                  >
                    Edit
                  </button>
                  <ConfirmButton onConfirm={() => handleDelete(a.agent_id)} />
                </td>
              </tr>
            ))}
            {!loading && !loadError && agents.length === 0 && (
              <tr>
                <td colSpan={4} className="dim">No agents yet.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
        </>
      )}
    </div>
  );
}
