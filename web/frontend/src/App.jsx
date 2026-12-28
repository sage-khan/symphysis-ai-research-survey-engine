import { useEffect, useState } from "react";
import AgentLibraryPage from "./pages/AgentLibraryPage.jsx";
import NewSurveyPage from "./pages/NewSurveyPage.jsx";
import SettingsPage from "./pages/SettingsPage.jsx";
import SurveyDetailPage from "./pages/SurveyDetailPage.jsx";
import SurveysPage from "./pages/SurveysPage.jsx";

const NAV = [["surveys", "Surveys"], ["agents", "Agents"], ["settings", "Settings"]];
const route = () => window.location.hash.replace(/^#\/?/, "").split("/").filter(Boolean).map(decodeURIComponent);

export default function App() {
  const [[page = "surveys", id, tab], setPath] = useState(route);
  useEffect(() => {
    const update = () => setPath(route());
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  const section = page === "new" ? "surveys" : page;

  return (
    <div className="app-shell">
      <aside className="app-side">
        <a className="app-brand" href="#/surveys">Symphysis</a>
        <nav aria-label="Main">
          {NAV.map(([key, label]) => <a key={key} href={`#/${key}`} aria-current={section === key ? "page" : undefined}>{label}</a>)}
        </nav>
      </aside>
      <main className="app-main">
        {page === "settings" ? <SettingsPage />
          : page === "agents" ? <AgentLibraryPage />
          : page === "new" ? <NewSurveyPage />
          : id ? <SurveyDetailPage key={id} surveyId={id} tab={tab} />
          : <SurveysPage />}
      </main>
    </div>
  );
}
