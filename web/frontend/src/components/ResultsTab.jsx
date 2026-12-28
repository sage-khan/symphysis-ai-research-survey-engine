import { useEffect, useState } from "react";
import { api } from "../api.js";
import QuestionnaireResults from "./QuestionnaireResults.jsx";
import { IntegrityPanel, WeightTable } from "./WeightResults.jsx";
import { Markdown, Notice } from "./ui.jsx";

function Picks({ surveyId }) {
  const [data, setData] = useState(null);
  useEffect(() => { api.getAnalytics(surveyId).then(setData).catch(() => {}); }, [surveyId]);
  const rows = data?.per_agent.flatMap((a) => a.samples.map((s) => ({ a, s }))) || [];
  if (!rows.length || !rows.some(({ s }) => s.best)) return null;
  return (
    <details><summary>Who chose what ({rows.length})</summary>
      <div className="panel scroll-x"><table>
        <thead><tr><th>Agent</th><th>Best</th><th>Worst</th><th>Reason</th></tr></thead>
        <tbody>{rows.map(({ a, s }) => (
          <tr key={`${a.agent_id}-${s.index}`}><td>{a.display_name || a.role}<div className="dim">Repeat {s.index + 1}</div></td><td>{s.best}</td><td>{s.worst}</td><td style={{ minWidth: 320 }}>{s.reasoning}</td></tr>
        ))}</tbody>
      </table></div>
    </details>
  );
}

export default function ResultsTab({ survey, refreshKey }) {
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  useEffect(() => {
    api.getResults(survey.id).then((r) => { setResults(r); setError(null); }, (e) => setError(e.message));
  }, [survey.id, refreshKey]);

  if (error) return <Notice>{error}</Notice>;
  if (!results) return <div className="dim">Loading</div>;
  const cr = results.combined_results;
  const asked = cr.instrument === "questionnaire";
  return (
    <div className="stack-lg">
      <div className="row">
        {asked && <a className="btn" href={api.csvUrl(survey.id)}>Answers, CSV</a>}
        <a className="btn" href={api.downloadUrl(survey.id)}>Everything, ZIP</a>
      </div>
      {asked ? <QuestionnaireResults result={cr} questionnaire={survey.instrument_params.questionnaire} /> : (
        <>
          <WeightTable title="Agent panel" bayesian={cr.agent_panel?.bayesian} />
          <WeightTable title="Human panel" bayesian={cr.human_panel?.bayesian} />
          {cr.hawc_bwm && <div>Weight of the human panel in the combined result (alpha): <strong>{cr.hawc_bwm.headline_alpha}</strong></div>}
          {results.charts.length > 0 && <div className="grid-2">{results.charts.map((c) => <img key={c} src={api.chartUrl(survey.id, c)} alt={c.replace(/[_-]/g, " ").replace(".png", "")} style={{ width: "100%", border: "1px solid var(--border)" }} />)}</div>}
          <Picks surveyId={survey.id} />
          <details><summary>Full report</summary><div className="panel pad"><Markdown text={results.report_markdown} /></div></details>
        </>
      )}
      <IntegrityPanel surveyId={survey.id} refreshKey={refreshKey} />
    </div>
  );
}
