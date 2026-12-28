import { useEffect, useState } from "react";
import { api } from "../api.js";
import { ConfirmButton } from "./ui.jsx";

const formatBytes = (n) => (n < 1024 ? `${n} B` : n < 1048576 ? `${(n / 1024).toFixed(1)} KB` : `${(n / 1048576).toFixed(1)} MB`);

function SurveyRulefilePanel({ surveyId }) {
  const [content, setContent] = useState("");
  const [saved, setSaved] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.getSurveyRulefile(surveyId).then((r) => {
      setContent(r.content);
      setSaved(r.content);
    });
  }, [surveyId]);

  async function handleSave() {
    setBusy(true);
    setError(null);
    try {
      const result = await api.saveSurveyRulefile(surveyId, content);
      setSaved(result.content);
    } catch (err) {
      setError(String(err.message || err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="panel" style={{ padding: 24, marginTop: 24 }}>
      <h3 style={{ marginBottom: 4 }}>Survey rules</h3>
      <div className="dim prose" style={{ marginBottom: 12 }}>
        For every agent in this survey, after the general rules in Settings.
      </div>
      <textarea
        aria-label="Survey rules"
        value={content}
        onChange={(e) => setContent(e.target.value)}
        rows={8}
        style={{ width: "100%", marginBottom: 12 }}
      />
      <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
        <button className="btn btn-primary" onClick={handleSave} disabled={busy}>
          Save rules
        </button>
        {saved === content && (
          <span className="mono-dim" style={{ color: "var(--green)" }}>
            Saved
          </span>
        )}
      </div>
      {error && (
        <div className="mono-dim" style={{ color: "var(--red)", marginTop: 8 }}>
          {error}
        </div>
      )}
    </div>
  );
}

export default function KnowledgeTab({ surveyId }) {
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  async function refresh() {
    setFiles(await api.listKnowledgeFiles(surveyId));
  }

  useEffect(() => {
    refresh();
  }, [surveyId]);

  async function handleUpload(e) {
    const file = e.target.files[0];
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      await api.uploadKnowledgeFile(surveyId, file);
      await refresh();
    } catch (err) {
      setError(String(err.message || err));
    } finally {
      setBusy(false);
      e.target.value = "";
    }
  }

  async function handleDelete(filename) {
    try {
      await api.deleteKnowledgeFile(surveyId, filename);
      await refresh();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div>
      <div className="dim prose" style={{ marginBottom: 16 }}>
        Every agent in this survey searches these files. PDF and Word files are stored as text.
      </div>

      <div style={{ marginBottom: 20 }}>
        <input aria-label="Add a knowledge file" type="file" accept=".md,.markdown,.txt,.pdf,.docx" onChange={handleUpload} disabled={busy} />
        {error && <div style={{ color: "var(--red)", marginTop: 8 }}>{error}</div>}
      </div>

      <div className="panel">
        <table>
          <thead>
            <tr>
              <th>File</th>
              <th>Size</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {files.map((f) => (
              <tr key={f.filename}>
                <td>{f.filename}</td>
                <td className="mono-dim">{formatBytes(f.size_bytes)}</td>
                <td style={{ textAlign: "right" }}>
                  <ConfirmButton onConfirm={() => handleDelete(f.filename)} />
                </td>
              </tr>
            ))}
            {files.length === 0 && (
              <tr>
                <td colSpan={3} className="mono-dim">
                  No shared knowledge files yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <SurveyRulefilePanel surveyId={surveyId} />
    </div>
  );
}

