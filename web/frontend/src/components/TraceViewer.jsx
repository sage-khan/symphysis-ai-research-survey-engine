import { useEffect, useState } from "react";
import { api } from "../api.js";
import { ConfirmButton, Dialog, Markdown, Notice } from "./ui.jsx";

const TABS = ["Answers", "Reasons", "Prompt", "Log", "Identity"];

const KIND_LABEL = {
  spawn_declared: "Start",
  qa_precheck: "Settings check",
  raw_completion: "Reply counted",
  rejected: "Refused",
  tool_call: "Search",
  fabricated_source_citation: "Invented source",
  model_escalated: "Model escalated",
  model_call: "Model call",
  evidence: "Evidence",
  evidence_blocked: "Source blocked",
  evidence_weighed: "Evidence weighed",
  correction: "Sent back",
  review: "Review",
  review_failed: "Review failed",
  tools_unsupported: "No tool support",
};

// Groups the flat edge list (spawning/lineage.py's lineage.json, one entry
// per declared spawn: child_did/child_agent_id/parent_did) by parent_did
// so it can be rendered as a tree, mirroring lineage.py's own tree()
// helper on the Python side rather than re-deriving different grouping
// logic here.
function groupLineageByParent(edges) {
  const grouped = {};
  for (const edge of edges) {
    const key = edge.parent_did || "root";
    (grouped[key] = grouped[key] || []).push(edge);
  }
  return grouped;
}

function LineageNode({ edge, byParent, depth }) {
  const children = byParent[edge.child_did] || [];
  return (
    <div style={{ marginLeft: depth * 20, marginTop: 6 }}>
      <div className="panel" style={{ padding: 8 }}>
        <div>{edge.child_agent_id}</div>
        <div className="mono-dim" style={{ fontSize: 11 }}>
          <code>{edge.child_did}</code>
          {edge.parent_did ? (
            <>
              {" "}
              &middot; spawned by <code>{edge.parent_did}</code>
            </>
          ) : (
            <> &middot; root spawn (orchestrator)</>
          )}
          {" "}
          &middot; {edge.declared_at}
        </div>
      </div>
      {children.map((c) => (
        <LineageNode key={c.child_did} edge={c} byParent={byParent} depth={depth + 1} />
      ))}
    </div>
  );
}

function downloadJson(filename, data) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

function downloadJsonl(filename, entries) {
  const blob = new Blob([entries.map((e) => JSON.stringify(e)).join("\n") + "\n"], { type: "application/x-ndjson" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

const CARD = { valid: "signed and unchanged", unsigned: "not signed", changed: "changed after it was signed" };
const ANSWERS = { valid: "signed and unchanged", unsigned: "not signed", changed: "changed after they were signed", none: "none yet" };

export default function TraceViewer({ surveyId, agentId, who: given, onChanged, onClose }) {
  const [who, setWho] = useState(given);
  const [error2, setError2] = useState(null);
  const readWho = () => api.getIdentities(surveyId).then((all) => setWho(all.find((w) => w.agent_id === agentId)));
  const act = (promise) => promise.then(() => { setError2(null); onChanged?.(); return readWho(); }).catch((e) => setError2(e.message));
  const [trace, setTrace] = useState(null);
  const [lineage, setLineage] = useState(null);
  const [tab, setTab] = useState(TABS[0]);
  const [error, setError] = useState(null);

  useEffect(() => {
    api
      .getTrace(surveyId, agentId)
      .then(setTrace)
      .catch((err) => setError(String(err.message || err)));
    // Lineage is survey-wide (the full parent-to-child spawn tree, not just
    // this one agent's own edge), so it's fetched once per survey, not
    // re-fetched when only agentId changes within the same survey.
    readWho().catch(() => {});
    api.getLineage(surveyId).then((data) => setLineage(data.edges || [])).catch(() => setLineage([]));
  }, [surveyId, agentId]);

  async function handleDownloadCard() {
    const card = await api.getAgent(surveyId, agentId);
    downloadJson(`${agentId}.card.json`, card);
  }

  function handleDownloadLog() {
    if (trace) downloadJsonl(`${agentId}.conversation.jsonl`, trace.conversation);
  }

  return (
    <Dialog label={`Agent ${agentId}`} onClose={onClose}>
        <div style={{ padding: "18px 24px", borderBottom: "1px solid var(--border)", display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12, flexWrap: "wrap" }}>
          <h3>{agentId}</h3>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="btn" onClick={handleDownloadCard}>
              Card
            </button>
            <button className="btn" onClick={handleDownloadLog} disabled={!trace}>
              Log
            </button>
            <button className="btn" onClick={onClose}>
              Close
            </button>
          </div>
        </div>

        <div className="tabs" role="tablist" style={{ padding: "4px 16px 0" }}>
          {TABS.map((t) => <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>{t}</button>)}
        </div>

        <div style={{ padding: 24, overflowY: "auto", flex: 1 }}>
          {error && tab !== "Identity" && <Notice>{error}</Notice>}
          {!trace && !error && tab !== "Identity" && <div className="mono-dim">Loading...</div>}

          {trace && trace.manual_pending && trace.manual_pending.length > 0 && (
            <div style={{ marginBottom: 16, padding: 12, border: "1px solid var(--amber-dim)", borderRadius: "var(--radius)" }}>
              <span style={{ color: "var(--amber)" }}>⚠ Waiting on a manually-pasted response</span>
              <div className="mono-dim" style={{ marginTop: 4 }}>
                {trace.manual_pending.join(", ")} written under this agent's manual_input/ folder.
              </div>
            </div>
          )}

          {trace && tab === "Answers" && (
            <Markdown text={trace.filled_survey || "_No filled survey yet._"} />
          )}
          {trace && tab === "Reasons" && (
            <Markdown text={trace.thoughts || "_No reasoning trace yet._"} />
          )}
          {trace && tab === "Prompt" && (
            <pre style={{ whiteSpace: "pre-wrap", fontSize: 12.5 }}>{trace.prompt || "Not sent yet."}</pre>
          )}
          {trace && tab === "Log" && (
            <div>
              <div className="dim" style={{ marginBottom: 16 }}>Everything this agent did, in order, over all runs.</div>
              {trace.conversation.length === 0 && <div className="mono-dim">No events logged yet.</div>}
              {trace.conversation.map((entry, i) => (
                <div key={i} className="panel" style={{ padding: 12, marginBottom: 10 }}>
                  <div style={{ display: "flex", justifyContent: "space-between" }}>
                    <span className="tag">{KIND_LABEL[entry.kind] || entry.kind}</span>
                    <span className="mono-dim">{new Date(entry.logged_at).toLocaleString("en-GB")}</span>
                  </div>

                  {entry.kind === "spawn_declared" && (
                    <div style={{ marginTop: 8 }}>
                      <div className="mono-dim">
                        DID: <code>{entry.did}</code>
                        {entry.parent_did ? (
                          <>
                            {" "}
                            &middot; spawned by <code>{entry.parent_did}</code>
                          </>
                        ) : (
                          <> &middot; root spawn (orchestrator)</>
                        )}
                        {" "}
                        &middot; runtime: {entry.runtime_backend}
                      </div>
                      <div className="mono-dim" style={{ marginTop: 4 }}>
                        Model: {entry.model?.provider}/{entry.model?.name} (temperature{" "}
                        {entry.model?.temperature})
                      </div>
                      <div className="mono-dim" style={{ marginTop: 4 }}>
                        Capabilities granted: {(entry.capabilities_granted || []).join(", ") || "(none)"}
                        {(entry.capabilities_requested || []).length !== (entry.capabilities_granted || []).length && (
                          <span style={{ color: "var(--amber)" }}>
                            {" "}
                            (requested {(entry.capabilities_requested || []).join(", ")}; attenuated to parent's own
                            authority)
                          </span>
                        )}
                      </div>
                    </div>
                  )}

                  {entry.kind === "qa_precheck" && (
                    <div style={{ marginTop: 8 }}>
                      <div
                        style={{
                          color: entry.verification?.all_match ? "var(--green)" : "var(--red)",
                          marginBottom: 6,
                        }}
                      >
                        {entry.verification?.all_match
                          ? "Passed: every field matches its real configuration."
                          : "FAILED: at least one field does not match this agent's real configuration."}
                      </div>
                      <table style={{ width: "100%", fontSize: 12, marginBottom: 8 }}>
                        <thead>
                          <tr>
                            <th style={{ textAlign: "left" }}>Field</th>
                            <th style={{ textAlign: "left" }}>Match</th>
                          </tr>
                        </thead>
                        <tbody>
                          {entry.verification?.field_matches &&
                            Object.entries(entry.verification.field_matches).map(([field, ok]) => (
                              <tr key={field}>
                                <td>{field}</td>
                                <td style={{ color: ok ? "var(--green)" : "var(--red)" }}>{ok ? "match" : "MISMATCH"}</td>
                              </tr>
                            ))}
                        </tbody>
                      </table>
                      <details>
                        <summary className="mono-dim" style={{ cursor: "pointer" }}>
                          Ground truth vs. what the agent claimed (click to expand)
                        </summary>
                        <pre style={{ whiteSpace: "pre-wrap", fontSize: 11, marginTop: 6 }}>
                          {JSON.stringify({ ground_truth: entry.ground_truth, claimed: entry.claimed }, null, 2)}
                        </pre>
                      </details>
                    </div>
                  )}

                  {entry.kind === "fabricated_source_citation" && (
                    <div style={{ marginTop: 8, color: "var(--red)" }}>
                      Sample {entry.sample_index}: claimed {(entry.fabricated || []).join(", ")}, which
                      was not among the sources actually available in that prompt (
                      {(entry.available_tags || []).join(", ")}).
                    </div>
                  )}

                  {entry.kind === "raw_completion" && (
                    <div style={{ marginTop: 8 }}>
                      {(entry.response?.thinking || entry.response?.raw?.message?.thinking) && (
                        <details style={{ marginBottom: 8 }}>
                          <summary className="mono-dim" style={{ cursor: "pointer" }}>
                            Model's internal "thinking" trace (click to expand)
                          </summary>
                          <div style={{ whiteSpace: "pre-wrap", marginTop: 6 }}>{entry.response.thinking || entry.response.raw.message.thinking}</div>
                        </details>
                      )}
                      <div className="mono-dim">Final answer:</div>
                      <pre style={{ whiteSpace: "pre-wrap", fontSize: 12, marginTop: 4 }}>{entry.response?.text || "(empty, see finish_reason)"}</pre>
                      {entry.response?.finish_reason && (
                        <div className="mono-dim">finish_reason: {entry.response.finish_reason}</div>
                      )}
                    </div>
                  )}

                  {entry.kind === "rejected" && (
                    <div style={{ marginTop: 8 }}>
                      <div style={{ color: "var(--red)" }}>{(entry.errors || []).join("; ")}</div>
                      <pre style={{ whiteSpace: "pre-wrap", fontSize: 12, marginTop: 6 }}>{entry.raw_text || "(no text returned)"}</pre>
                    </div>
                  )}

                  {entry.kind === "model_call" && (
                    <details style={{ marginTop: 8 }}>
                      <summary>{entry.phase}: {entry.step}{entry.usage?.output_tokens != null && `, ${entry.usage.output_tokens} tokens`}</summary>
                      <pre>{JSON.stringify(entry.response ?? entry, null, 2)}</pre>
                      <details style={{ marginTop: 8 }}><summary>What was sent</summary><pre>{(entry.request?.messages || []).map((m) => `[${m.role}]\n${typeof m.content === "string" ? m.content : JSON.stringify(m.content, null, 2)}`).join("\n\n")}</pre></details>
                    </details>
                  )}

                  {entry.kind === "evidence" && (
                    <div style={{ marginTop: 8 }}>
                      {entry.items.length === 0 && <span className="dim">Nothing was found for {entry.step}.</span>}
                      {entry.items.map((e) => <details key={e.id}><summary><code>{e.id}</code> {e.source}</summary><pre>{e.text}</pre></details>)}
                    </div>
                  )}

                  {entry.kind === "correction" && (
                    <ul style={{ margin: "8px 0 0", paddingLeft: 20 }}>
                      {Object.entries(entry.problems).map(([q, p]) => <li key={q}>{q && <strong>{q}: </strong>}{p.join(" ")}</li>)}
                    </ul>
                  )}

                  {["review", "evidence_weighed"].includes(entry.kind) && (
                    <div className="stack" style={{ marginTop: 8, gap: 8 }}>
                      {entry.issues?.map((x, n) => <div key={n}><strong>{x.question}:</strong> {x.fault}</div>)}
                      <div className="dim">{entry.answers_changed?.length ? `Changed after it: ${entry.answers_changed.join(", ")}` : "No answer changed."}</div>
                      <details><summary>Before and after</summary><pre>{JSON.stringify({ before: entry.before, after: entry.after }, null, 2)}</pre></details>
                    </div>
                  )}

                  {["evidence_blocked", "review_failed", "tools_unsupported"].includes(entry.kind) && (
                    <div className="dim" style={{ marginTop: 8 }}>{entry.detail || `${entry.source} matched a blocked pattern and was not shown to the model.`}</div>
                  )}

                  {entry.kind === "tool_call" && (
                    <div style={{ marginTop: 8 }}>
                      {entry.query} <span className="dim">found {entry.retrieved_sources?.join(", ") || "nothing"}</span>
                      <details><summary>Details</summary><pre>{JSON.stringify(entry, null, 2)}</pre></details>
                    </div>
                  )}

                  {entry.kind === "model_escalated" && (
                    <div style={{ marginTop: 8, color: "var(--amber)" }}>
                      {entry.from_model} &rarr; {entry.to_model}
                      <div className="mono-dim" style={{ marginTop: 4, color: "inherit" }}>
                        {entry.reason} (levels: {(entry.levels || []).join(", ")})
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {tab === "Identity" && (
            <div className="stack">
              {who?.problems.map((p) => <Notice key={p} kind="bad">{p}</Notice>)}
              {error2 && <Notice kind="bad">{error2}</Notice>}
              {who && (
                <>
                  <code style={{ overflowWrap: "anywhere" }}>{who.did}</code>
                  <div>Card: {CARD[who.card]}. Answers: {ANSWERS[who.answers]}.</div>
                  <div className="dim prose">
                    {who.key === "private" ? "The private key is kept on the machine that made this agent, never in the card. A signature shows that the holder of the key issued the card and these answers. It does not prove which model wrote them."
                      : "This identity comes from a seed that is written in the card, so anyone with the card can sign as this agent. A new key fixes that."}
                  </div>
                  <div className="row">
                    {who.card === "changed" && <ConfirmButton label="Accept the change" confirm="Yes, sign it" onConfirm={() => act(api.signAgent(surveyId, agentId))} />}
                    <ConfirmButton label="New key" confirm="Yes, replace the DID" onConfirm={() => act(api.rotateKey(surveyId, agentId))} />
                  </div>
                </>
              )}
              <h4>Agents started in this survey</h4>
              {lineage === null && <div className="mono-dim">Loading...</div>}
              {lineage && lineage.length === 0 && <div className="mono-dim">No spawns recorded yet.</div>}
              {lineage && lineage.length > 0 && (() => {
                const byParent = groupLineageByParent(lineage);
                return (byParent.root || []).map((edge) => (
                  <LineageNode key={edge.child_did} edge={edge} byParent={byParent} depth={0} />
                ));
              })()}
            </div>
          )}
        </div>
    </Dialog>
  );
}
