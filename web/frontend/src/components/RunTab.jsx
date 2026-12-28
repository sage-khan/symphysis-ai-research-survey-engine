import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import StatusDot from "./StatusDot.jsx";
import TraceViewer from "./TraceViewer.jsx";
import { Notice, seconds } from "./ui.jsx";

const DOING = {
  start: "starts", "look up": "looks up evidence", answer: "answers with the evidence", "first view": "gives its own view", correct: "corrects an answer", review: "has its answers checked", revise: "reconsiders",
};
const STATE = {
  contributed: ["complete", "Answered"], zero_accepted: ["error", "No valid answer"], pending_manual: ["pending_manual", "Waiting for paste"],
  skipped: ["error", "Skipped"], in_progress: ["idle", "Waiting"], not_run: ["idle", "Not run"],
};

export default function RunTab({ surveyId, status, onStatus }) {
  const [preflight, setPreflight] = useState(null);
  const [data, setData] = useState(null);
  const [trace, setTrace] = useState(null);
  const [error, setError] = useState(null);
  const running = status.status === "running";

  const check = useCallback(() => {
    setPreflight(null);
    api.preflight(surveyId).then(setPreflight, (e) => setError(e.message));
  }, [surveyId]);
  useEffect(() => { check(); }, [check]);
  useEffect(() => { api.getAnalytics(surveyId).then(setData, (e) => setError(e.message)); }, [surveyId, running]);

  const act = (promise) => promise.then((s) => { onStatus(s); setError(null); }, (e) => setError(e.message));
  const agents = data?.per_agent || [];
  const live = status.agents || {};
  const over = agents.filter((a) => ["done", "skipped", "waiting for a person"].includes(live[a.agent_id]?.activity)).length;
  const finished = agents.filter((a) => a.complete).length;
  const answered = agents.some((a) => a.status === "contributed");
  const spent = agents.map((a) => a.usage?.cost_usd).filter((c) => c != null).reduce((x, y) => x + y, 0);

  return (
    <div className="stack">
      <div className="between">
        <div className="row">
          {running ? (
            <button className="btn" disabled={status.stopping} onClick={() => act(api.stopSurvey(surveyId))}>{status.stopping ? "Stopping" : "Stop"}</button>
          ) : (
            <>
              <button className="btn btn-primary" disabled={!agents.length} onClick={() => act(api.runSurvey(surveyId))}>{answered ? "Run all again" : "Run"}</button>
              {finished > 0 && finished < agents.length && <button className="btn" onClick={() => act(api.runSurvey(surveyId, true))}>Continue</button>}
            </>
          )}
          {running && <span>{over} of {agents.length} agents finished{status.stopping && ". Calls in progress are completed first."}</span>}
        </div>
        {!running && spent > 0 && <span className="dim">Last run: ${spent.toFixed(spent < 1 ? 4 : 2)}</span>}
      </div>
      {!running && answered && <div className="hint">{finished > 0 && finished < agents.length ? "Continue keeps agents that finished with the same questions, card and sources. " : ""}Running again replaces the earlier answers.</div>}
      {data && !agents.length && <Notice>Add agents under Panel first.</Notice>}
      {error && <Notice kind="bad">{error}</Notice>}
      {["error", "stopped", "pending_manual"].includes(status.status) && <Notice kind={status.status === "error" ? "bad" : "warn"}>{status.message}</Notice>}

      {!running && preflight?.providers.filter((p) => !p.ok).map((p) => (
        <Notice key={p.provider} kind="bad">{p.provider} is not ready: {p.detail} <button className="btn btn-quiet" onClick={check}>Check again</button></Notice>
      ))}

      {agents.length > 0 && (
        <div className="panel scroll-x">
          <table>
            <thead><tr><th>Agent</th><th>State</th><th>Now</th><th className="num">Time</th><th className="num">Tokens</th><th /></tr></thead>
            <tbody>
              {agents.map((a) => {
                const now = live[a.agent_id];
                const busy = running && now && DOING[now.activity];
                const partly = a.status === "contributed" && !a.complete;
                const [dot, label] = busy ? ["running", "Working"] : running ? (!now ? ["idle", "Waiting"] : now.activity === "skipped" ? STATE.skipped : ["complete", "Finished"]) : partly ? ["stopped", "In part"] : STATE[a.status];
                return (
                  <tr key={a.agent_id}>
                    <td><strong>{a.display_name || a.role}</strong><div className="dim mono">{a.model}</div></td>
                    <td><StatusDot status={dot} label={label} /></td>
                    <td className="dim">{busy ? <>{DOING[now.activity]}{now.detail && <>: {now.detail}</>}</> : running ? now?.detail : a.detail}</td>
                    <td className="num">{busy ? seconds(Date.now() / 1000 - now.started_at) : !running && a.usage ? seconds(a.usage.seconds) : running && now ? seconds(now.at - now.started_at) : ""}</td>
                    <td className="num">{!running && a.usage?.tokens?.toLocaleString("en")}</td>
                    <td style={{ textAlign: "right" }}><button className="btn btn-quiet" onClick={() => setTrace(a.agent_id)}>Open</button></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {trace && <TraceViewer surveyId={surveyId} agentId={trace} onClose={() => setTrace(null)} />}
    </div>
  );
}
