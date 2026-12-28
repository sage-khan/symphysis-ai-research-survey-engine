import { useEffect, useState } from "react";
import { api } from "../api.js";
import StatusDot from "../components/StatusDot.jsx";
import { ConfirmButton, Notice } from "../components/ui.jsx";

export const INSTRUMENT = {
  questionnaire: "Questionnaire", bwm: "Best-Worst", ahp: "AHP", hierarchical_bwm: "Best-Worst, levels", bwm_delphi: "Best-Worst Delphi", choice_grid: "Choice grid",
};

export default function SurveysPage() {
  const [surveys, setSurveys] = useState(null);
  const [error, setError] = useState(null);
  const refresh = () => api.listSurveys().then((s) => { setSurveys(s); setError(null); }, (e) => setError(e.message));
  useEffect(() => { refresh(); }, []);

  return (
    <div className="stack-lg">
      <div className="between">
        <h1>Surveys</h1>
        <a className="btn btn-primary" href="#/new">New survey</a>
      </div>
      {error && <Notice kind="bad">{error}</Notice>}
      {!surveys ? !error && <div className="dim">Loading</div> : surveys.length === 0 ? (
        <Notice>No surveys yet. Start one from a document, a description, or your own questions.</Notice>
      ) : (
        <div className="panel scroll-x">
          <table>
            <thead><tr><th>Survey</th><th>Type</th><th className="num">Agents</th><th>State</th><th>Created</th><th /></tr></thead>
            <tbody>
              {surveys.map((s) => (
                <tr key={s.id}>
                  <td><a href={`#/surveys/${s.id}`} style={{ color: "var(--text)", fontWeight: 600 }}>{s.title}</a></td>
                  <td>{INSTRUMENT[s.instrument] || s.instrument}</td>
                  <td className="num">{s.agent_count}</td>
                  <td>{s.run_status === "idle" && s.has_results ? <a href={`#/surveys/${s.id}/results`}>Results</a> : <StatusDot status={s.run_status} />}</td>
                  <td className="dim" style={{ whiteSpace: "nowrap" }}>{s.created_at?.slice(0, 10)}</td>
                  <td style={{ textAlign: "right" }}>
                    <ConfirmButton confirm="Yes, delete with results" disabled={s.run_status === "running"}
                      onConfirm={() => api.deleteSurvey(s.id).then(refresh, (e) => setError(e.message))} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
