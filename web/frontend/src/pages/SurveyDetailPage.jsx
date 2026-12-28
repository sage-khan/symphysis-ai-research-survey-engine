import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";
import KnowledgeTab from "../components/KnowledgeTab.jsx";
import PanelTab from "../components/PanelTab.jsx";
import QuestionEditor, { cleaned } from "../components/QuestionEditor.jsx";
import ResultsTab from "../components/ResultsTab.jsx";
import RunTab from "../components/RunTab.jsx";
import StatusDot from "../components/StatusDot.jsx";
import { Notice } from "../components/ui.jsx";
import { INSTRUMENT } from "./SurveysPage.jsx";

function QuestionsTab({ survey, onSaved }) {
  const [draft, setDraft] = useState(null);
  const [error, setError] = useState(null);
  const params = survey.instrument_params || {};
  const levels = params.levels || [params];
  if (survey.instrument !== "questionnaire") {
    return (
      <div className="stack">
        {levels.filter((l) => l.dimensions).map((l, i) => (
          <div key={i} className="stack">
            {l.name && <h4>{l.name}</h4>}
            <div className="panel scroll-x"><table>
              <thead><tr><th>Code</th><th>Criterion</th></tr></thead>
              <tbody>{l.dimensions.map((d) => <tr key={d}><td className="mono">{d}</td><td>{l.dimension_labels?.[d] || d}</td></tr>)}</tbody>
            </table></div>
          </div>
        ))}
      </div>
    );
  }
  const save = () => api.saveQuestionnaire(survey.id, cleaned(draft)).then((s) => { onSaved(s); setDraft(null); setError(null); }, (e) => setError(e.message));
  return (
    <div className="stack">
      <div className="row">
        {draft ? <><button className="btn btn-primary" onClick={save}>Save</button><button className="btn" onClick={() => { setDraft(null); setError(null); }}>Cancel</button></>
          : <button className="btn" onClick={() => setDraft(structuredClone(params.questionnaire))}>Edit</button>}
      </div>
      {error && <Notice kind="bad">{error}</Notice>}
      <QuestionEditor value={draft || params.questionnaire} onChange={setDraft} readOnly={!draft} />
    </div>
  );
}

const TABS = { questions: "Questions", panel: "Panel", knowledge: "Knowledge", run: "Run", results: "Results" };

export default function SurveyDetailPage({ surveyId, tab }) {
  const [survey, setSurvey] = useState(null);
  const [status, setStatus] = useState({ status: "idle" });
  const [title, setTitle] = useState(null); // text while renaming
  const [error, setError] = useState(null);
  const [resultsKey, setResultsKey] = useState(0);
  const was = useRef("idle");
  const running = status.status === "running";
  const current = TABS[tab] ? tab : "questions";

  useEffect(() => {
    api.getSurvey(surveyId).then((s) => { setSurvey(s); setStatus(s.run_status); }, (e) => setError(e.message));
  }, [surveyId]);
  useEffect(() => {
    if (!running) return undefined;
    const timer = setInterval(() => api.runStatus(surveyId).then((s) => { setStatus(s); setError(null); }, (e) => setError(e.message)), 1500);
    return () => clearInterval(timer);
  }, [running, surveyId]);
  useEffect(() => {
    if (was.current === "running" && !running) setResultsKey((k) => k + 1);
    was.current = status.status;
  }, [running, status.status]);

  if (!survey) return error ? <Notice kind="bad">{error}</Notice> : <div className="dim">Loading</div>;
  const rename = (e) => {
    e.preventDefault();
    api.renameSurvey(surveyId, title).then((s) => { setSurvey(s); setTitle(null); }, (err) => setError(err.message));
  };

  return (
    <div className="stack-lg">
      <div>
        {title === null ? (
          <div className="between">
            <h1>{survey.title}</h1>
            <span className="row">
              {status.status !== "idle" && <StatusDot status={status.status} />}
              <button className="btn btn-quiet" onClick={() => setTitle(survey.title)}>Rename</button>
            </span>
          </div>
        ) : (
          <form className="row" onSubmit={rename}>
            <input aria-label="Title" autoFocus value={title} onChange={(e) => setTitle(e.target.value)} style={{ flex: 1, fontSize: 18 }} />
            <button className="btn btn-primary" disabled={!title.trim()}>Save</button>
            <button type="button" className="btn" onClick={() => setTitle(null)}>Cancel</button>
          </form>
        )}
        <div className="dim prose" style={{ marginTop: 6 }}>{INSTRUMENT[survey.instrument] || survey.instrument}{survey.description && `. ${survey.description}`}</div>
      </div>
      {error && <Notice kind="bad">{error}</Notice>}
      <nav className="tabs" aria-label="Survey">
        {Object.entries(TABS).map(([k, l]) => <a key={k} href={`#/surveys/${surveyId}/${k}`} aria-current={current === k ? "page" : undefined}>{l}</a>)}
      </nav>
      {current === "questions" && <QuestionsTab survey={survey} onSaved={setSurvey} />}
      {current === "panel" && <PanelTab surveyId={surveyId} locked={running} />}
      {current === "knowledge" && <KnowledgeTab surveyId={surveyId} />}
      {current === "run" && <>
        {status.status === "complete" && <Notice kind="good">The run is finished. <a href={`#/surveys/${surveyId}/results`}>See the results</a></Notice>}
        <RunTab surveyId={surveyId} status={status} onStatus={setStatus} />
      </>}
      {current === "results" && <ResultsTab survey={survey} refreshKey={resultsKey} />}
    </div>
  );
}
