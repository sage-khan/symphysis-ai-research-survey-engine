import { useState } from "react";
import { TYPE } from "./QuestionEditor.jsx";

const pct = (x) => `${Math.round(100 * x)}%`;
const round = (x) => (Number.isInteger(x) ? x : Number(x.toFixed(2)));

/** items: {label, share, value, tip}; share 0..1 is the length, or the position when `dots`. */
function Bars({ items, dots, ends }) {
  return (
    <div className="bars">
      {items.map((it) => (
        <div key={it.label} style={{ display: "contents" }}>
          <span>{it.label}</span>
          <span className="track" style={dots ? { borderLeft: 0 } : undefined} data-tip={it.tip} tabIndex={0}>
            {dots ? <><span className="axis" /><span className="mark" style={{ left: pct(it.share) }} /></> : <span className="bar" style={{ width: `${100 * it.share}%` }} />}
          </span>
          <span className="val">{it.value}</span>
        </div>
      ))}
      {ends && <><span /><span className="ends"><span>{ends[0]}</span><span>{ends[1]}</span></span><span /></>}
    </div>
  );
}

function answerText(q, v) {
  const label = Object.fromEntries((q.options || []).map((o) => [o.code, o.label]));
  if (v == null) return "Cannot judge";
  if (Array.isArray(v)) return v.map((c) => label[c] ?? c).join(q.type === "rank" ? " › " : ", ") || "None";
  if (typeof v === "object") return q.rows.filter((r) => v[r.code] != null).map((r) => `${r.label}: ${label[v[r.code]]}`).join("; ");
  return label[v] ?? String(v);
}

function agentMeans(r) {
  const by = {};
  r.answers.forEach((a) => a.answer != null && (by[a.agent_id] ||= []).push(a.answer));
  return Object.entries(by).map(([id, v]) => [id, v.reduce((x, y) => x + y, 0) / v.length]);
}

function Chart({ q, r, name }) {
  const s = r.summary;
  if (q.type === "single" || q.type === "multi") {
    return <Bars items={q.options.map((o) => ({ label: o.label, share: s.distribution[o.code], value: pct(s.distribution[o.code]), tip: `${pct(s.distribution[o.code])} of ${r.n_agents} agents` }))} />;
  }
  if (q.type === "scale") {
    const end = { [q.min]: q.min_label, [q.max]: q.max_label };
    return (
      <>
        <div><strong style={{ fontSize: 20 }}>{round(s.mean)}</strong> <span className="dim">mean on {q.min} to {q.max}, median {round(s.median)}{s.sd_between_agents != null && `, spread between agents ${round(s.sd_between_agents)}`}</span></div>
        <Bars items={Object.entries(s.distribution).map(([k, v]) => ({ label: end[k] ? `${k}, ${end[k]}` : k, share: v, value: pct(v), tip: `${pct(v)} of ${r.n_agents} agents` }))} />
      </>
    );
  }
  if (q.type === "number") {
    const means = agentMeans(r);
    const lo = q.min ?? Math.min(0, s.lowest_agent), hi = q.max ?? Math.max(s.highest_agent, lo + 1);
    return (
      <>
        <div><strong style={{ fontSize: 20 }}>{round(s.mean)}</strong> <span className="dim">mean, median {round(s.median)}</span></div>
        <Bars dots ends={[round(lo), round(hi)]} items={means.map(([id, m]) => ({ label: name(id), share: (m - lo) / (hi - lo), value: round(m), tip: `${name(id)}: ${round(m)} on average` }))} />
      </>
    );
  }
  if (q.type === "rank") {
    const n = q.options.length;
    const items = q.options.map((o) => [o.label, s.mean_rank[o.code]]).sort((a, b) => a[1] - b[1]);
    return (
      <>
        <Bars dots ends={["First", "Last"]} items={items.map(([label, m]) => ({ label, share: (m - 1) / (n - 1), value: round(m), tip: `Mean place ${round(m)} of ${n}` }))} />
        {s.agreement_w != null && <div className="dim">Agreement between agents (Kendall's W, 0 to 1): {round(s.agreement_w)}</div>}
      </>
    );
  }
  if (q.type === "matrix") {
    return (
      <div className="scroll-x"><table>
        <thead><tr><th />{q.options.map((o) => <th key={o.code} className="num">{o.label}</th>)}</tr></thead>
        <tbody>{q.rows.filter((row) => s.rows[row.code]).map((row) => (
          <tr key={row.code}><td>{row.label}</td>{q.options.map((o) => {
            const v = s.rows[row.code].distribution[o.code];
            return <td key={o.code} className="num" style={{ background: `color-mix(in srgb, var(--data) ${Math.round(v * 45)}%, transparent)` }}>{pct(v)}</td>;
          })}</tr>
        ))}</tbody>
      </table></div>
    );
  }
  return null;
}

function Answers({ q, r, name }) {
  return (
    <div className="scroll-x"><table>
      <thead><tr><th>Agent</th><th>Answer</th><th>Reason</th><th>Sure</th><th>Sources</th></tr></thead>
      <tbody>{r.answers.map((a, i) => (
        <tr key={i}>
          <td>{name(a.agent_id)}<div className="dim">Repeat {a.sample + 1}</div></td>
          <td style={{ minWidth: 160 }}>{answerText(q, a.answer)}</td>
          <td style={{ minWidth: 300 }}>{a.reason}</td>
          <td>{a.confidence}</td>
          <td className="mono">{(a.sources || []).join(", ")}</td>
        </tr>
      ))}</tbody>
    </table></div>
  );
}

export default function QuestionnaireResults({ result, questionnaire }) {
  const [all, setAll] = useState(false);
  const meta = Object.fromEntries(result.agent_panel.per_agent_meta.map((m) => [m.agent_id, m]));
  const name = (id) => meta[id]?.display_name || meta[id]?.role || id;
  const byId = Object.fromEntries(result.questions.map((r) => [r.id, r]));
  return (
    <div className="stack-lg">
      <div className="between">
        <div className="prose">
          {result.agent_panel.num_agents} agents, {result.agent_panel.num_samples} completed questionnaires. Each agent counts once.
          <div className="dim">These are answers of AI models in a role, not of people.</div>
        </div>
        <button className="btn" onClick={() => setAll((v) => !v)}>{all ? "Hide answers" : "Show all answers"}</button>
      </div>
      {questionnaire.sections.map((s) => (
        <section key={s.id} className="stack">
          {questionnaire.sections.length > 1 && <h3>{s.title}</h3>}
          <div className="panel">
            {questionnaire.questions.filter((q) => q.section === s.id).map((q) => {
              const r = byId[q.id];
              const notes = [[r.n_cannot_judge, "could not judge it"], [r.n_no_valid_answer, "gave no valid answer"], [r.n_not_asked, "not asked"]].filter(([n]) => n);
              const stable = r.summary?.stability;
              return (
                <div className="question" key={q.id}>
                  <div className="between" style={{ flexWrap: "nowrap" }}><strong className="prose">{q.text}</strong><span className="tag">{TYPE[q.type]}</span></div>
                  <div className="dim">
                    {[`${r.n_agents} agents answered`, ...notes.map(([n, w]) => `${n} ${w}`), stable != null && q.type !== "text" && `same answer in ${pct(stable)} of repeats`].filter(Boolean).join(" · ")}
                  </div>
                  {r.summary && <Chart q={q} r={r} name={name} />}
                  {r.answers.length > 0 && (
                    <details key={String(all)} open={all || q.type === "text"}><summary>Answers and reasons ({r.answers.length})</summary><Answers q={q} r={r} name={name} /></details>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      ))}
    </div>
  );
}
