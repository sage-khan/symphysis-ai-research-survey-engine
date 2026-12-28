import { useEffect, useState } from "react";
import { api } from "../api.js";
import HelpTooltip from "./HelpTooltip.jsx";

export function WeightTable({ title, bayesian }) {
  if (!bayesian) return null;
  return (
    <div style={{ marginBottom: 24 }}>
      <div className="mono-dim" style={{ marginBottom: 8 }}>
        {title} · {bayesian.num_experts} contributing · {bayesian.method}
      </div>
      <div className="scroll-x"><table>
        <thead>
          <tr>
            <th>Criterion</th>
            <th>
              Mean
              <HelpTooltip>
                This criterion's weight, on average across every agent's accepted answers. All
                the weights in one table add up to 1 (or 100%): a higher number means the panel,
                on the whole, judged this criterion more important than the others.
              </HelpTooltip>
            </th>
            <th>
              95% CI lower
              <HelpTooltip>
                CI means confidence interval: the range this criterion's true weight most likely
                falls in, based on how much the agents actually agreed or disagreed. A narrow
                range (lower and upper close together) means strong agreement; a wide range means
                the panel was split on how important this criterion really is.
              </HelpTooltip>
            </th>
            <th>95% CI upper</th>
          </tr>
        </thead>
        <tbody>
          {bayesian.criteria.map((c, i) => (
            <tr key={c}>
              <td>{c}</td>
              <td>{bayesian.agg_mean[i].toFixed(4)}</td>
              <td>{bayesian.agg_ci_lower[i].toFixed(4)}</td>
              <td>{bayesian.agg_ci_upper[i].toFixed(4)}</td>
            </tr>
          ))}
        </tbody>
      </table></div>
    </div>
  );
}

export function IntegrityPanel({ surveyId, refreshKey }) {
  const [manifest, setManifest] = useState(null);
  const [verification, setVerification] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    setManifest(null);
    setVerification(null);
    api.getIntegrityManifest(surveyId).then(setManifest).catch(() => setManifest(null));
  }, [surveyId, refreshKey]);

  async function handleVerify() {
    setBusy(true);
    setError(null);
    try {
      setVerification(await api.verifyIntegrity(surveyId));
    } catch (err) {
      setError(String(err.message || err));
    } finally {
      setBusy(false);
    }
  }

  if (!manifest) return null;

  return (
    <div className="panel" style={{ padding: 24, marginBottom: 24 }}>
      <h3 style={{ marginBottom: 4 }}>File hashes</h3>
      <div className="dim prose" style={{ marginBottom: 12 }}>
        A SHA-256 hash of every file, taken right after the run. Anyone can check the folder with <code>sha256sum -c SHA256SUMS</code>.
      </div>
      <div style={{ fontFamily: "var(--font-mono, monospace)", fontSize: 12, wordBreak: "break-all", marginBottom: 12 }}>
        Root hash: <strong>{manifest.root_hash}</strong>
        <div className="mono-dim" style={{ marginTop: 4 }}>
          {manifest.file_count} files, generated {manifest.generated_at}
        </div>
      </div>
      <button className="btn" onClick={handleVerify} disabled={busy}>
        Check
      </button>
      {verification && (
        <div
          className="mono-dim"
          style={{
            marginTop: 12,
            padding: 12,
            border: `1px solid ${verification.ok ? "var(--green)" : "var(--red)"}`,
            borderRadius: "var(--radius)",
          }}
        >
          {verification.ok ? (
            <div style={{ color: "var(--green)" }}>
              Verified: every file matches the manifest exactly. Nothing changed, added, or
              removed since it was generated.
            </div>
          ) : (
            <div style={{ color: "var(--red)" }}>
              FAILED: this folder no longer matches its manifest.
              {verification.changed.length > 0 && <div>Changed: {verification.changed.join(", ")}</div>}
              {verification.added.length > 0 && <div>Added: {verification.added.join(", ")}</div>}
              {verification.removed.length > 0 && <div>Removed: {verification.removed.join(", ")}</div>}
            </div>
          )}
        </div>
      )}
      {error && (
        <div className="mono-dim" style={{ color: "var(--red)", marginTop: 8 }}>
          {error}
        </div>
      )}
    </div>
  );
}
