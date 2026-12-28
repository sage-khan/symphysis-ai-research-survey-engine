import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import { AddFromLibrary, AgentProposer } from "./AddAgents.jsx";
import AgentForm from "./AgentForm.jsx";
import TraceViewer from "./TraceViewer.jsx";
import { ConfirmButton, Notice } from "./ui.jsx";

export const RUNTIME = { expert: "Expert", direct_completion: "Direct", openmanus: "Isolated", openmanus_react: "Isolated" };

function identity(who) {
  if (!who) return ["", ""];
  if (who.problems.length) return ["bad", "Changed"];
  if (who.key === "published seed") return ["warn", "Public seed"];
  return who.card === "valid" ? ["good", "Signed"] : ["warn", "Unsigned"];
}

export default function PanelTab({ surveyId, locked }) {
  const [agents, setAgents] = useState(null);
  const [who, setWho] = useState({});
  const [open, setOpen] = useState(null); // "propose" | "library" | "form"
  const [editing, setEditing] = useState(null);
  const [trace, setTrace] = useState(null);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    try {
      setAgents(await api.listAgents(surveyId));
      setWho(Object.fromEntries((await api.getIdentities(surveyId)).map((w) => [w.agent_id, w])));
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  }, [surveyId]);
  useEffect(() => { refresh(); }, [refresh]);
  const done = () => { setOpen(null); refresh(); };

  return (
    <div className="stack">
      {!open && (
        <div className="row">
          <button className="btn btn-primary" disabled={locked} onClick={() => { setEditing(null); setOpen("form"); }}>Add agent</button>
          <button className="btn" disabled={locked} onClick={() => setOpen("library")}>From library</button>
          <button className="btn" disabled={locked} onClick={() => setOpen("propose")}>Propose</button>
          {locked && <span className="dim">The panel cannot change while the survey runs.</span>}
        </div>
      )}
      {error && <Notice kind="bad">{error}</Notice>}
      {open === "propose" && <AgentProposer surveyId={surveyId} onApproved={done} onCancel={() => setOpen(null)} />}
      {open === "library" && <AddFromLibrary surveyId={surveyId} onAdded={done} onCancel={() => setOpen(null)} />}
      {open === "form" && <AgentForm key={editing?.agent_id} surveyId={surveyId} existing={editing} onSaved={done} onCancel={() => setOpen(null)} />}

      {agents?.length === 0 && !open && <Notice>No agents yet. A useful panel has people whose work gives them different answers.</Notice>}
      {agents?.length > 0 && (
        <div className="panel scroll-x">
          <table>
            <thead><tr><th>Agent</th><th>Model</th><th>Works</th><th>Sources</th><th className="num">Repeats</th><th>Identity</th><th /></tr></thead>
            <tbody>
              {agents.map((a) => {
                const [kind, label] = identity(who[a.agent_id]);
                return (
                  <tr key={a.agent_id}>
                    <td><strong>{a.display_name || a.role}</strong>{a.display_name && a.display_name !== a.role && <div className="dim">{a.role}</div>}</td>
                    <td className="mono">{a.provider}/{a.model}</td>
                    <td>{RUNTIME[a.runtime_backend] || a.runtime_backend}</td>
                    <td>{["Shared", a.rag_enabled && "own", a.tools?.includes("web_search") && "web"].filter(Boolean).join(", ")}</td>
                    <td className="num">{a.repeats}</td>
                    <td><span className="tag" title={who[a.agent_id]?.problems.join(" ") || a.did}><span className={`dot dot-${kind}`} />{label}</span></td>
                    <td style={{ textAlign: "right", whiteSpace: "nowrap" }}>
                      <button className="btn btn-quiet" onClick={() => setTrace(a.agent_id)}>Open</button>
                      <button className="btn btn-quiet" disabled={locked} onClick={() => api.getAgent(surveyId, a.agent_id).then((c) => { setEditing(c); setOpen("form"); window.scrollTo(0, 0); }, (e) => setError(e.message))}>Edit</button>
                      <ConfirmButton disabled={locked} onConfirm={() => api.deleteAgent(surveyId, a.agent_id).then(refresh, (e) => setError(e.message))} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {trace && <TraceViewer surveyId={surveyId} agentId={trace} who={who[trace]} onChanged={refresh} onClose={() => setTrace(null)} />}
    </div>
  );
}
