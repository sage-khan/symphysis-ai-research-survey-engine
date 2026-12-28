import { Field } from "./ui.jsx";

export const TYPE = {
  single: "One option", multi: "Several options", scale: "Scale", matrix: "Table", rank: "Ranking", number: "Number", text: "Open answer",
};
const HAS_OPTIONS = ["single", "multi", "rank", "matrix"];

/** Codes stay with their label, since conditions of later questions point at them. */
function toItems(text, old = [], letter) {
  const labels = text.split("\n");
  const sameLength = labels.length === old.length;
  const used = new Set();
  return labels.map((label, i) => {
    let code = old.find((o) => o.label === label && !used.has(o.code))?.code ?? (sameLength ? old[i].code : null);
    for (let n = 1; !code || used.has(code) || (!sameLength && old.some((o) => o.code === code && o.label !== label)); n++) code = `${letter}${n}`;
    used.add(code);
    return { code, label };
  });
}

/** Drops the empty lines that exist only while someone is typing. */
export function cleaned({ sections, questions }) {
  const full = (items) => items?.filter((i) => i.label.trim());
  return { sections, questions: questions.map((q) => ({ ...q, options: full(q.options), rows: full(q.rows) })) };
}

function Lines({ label, items, letter, onChange }) {
  return (
    <Field label={label} hint="One per line">
      <textarea rows={Math.max(3, (items || []).length + 1)} value={(items || []).map((o) => o.label).join("\n")}
        onChange={(e) => onChange(toItems(e.target.value, items, letter))} />
    </Field>
  );
}

function View({ q, n }) {
  return (
    <div className="question">
      <div className="between" style={{ flexWrap: "nowrap" }}>
        <div className="prose"><strong>{n}. {q.text}</strong>{q.help && <div className="dim">{q.help}</div>}</div>
        <span className="tag">{TYPE[q.type]}</span>
      </div>
      {q.rows && <div className="dim">Rows: {q.rows.map((r) => r.label).join(" · ")}</div>}
      {q.options && <div className="dim">{q.options.map((o) => o.label).join(" · ")}</div>}
      {q.type === "scale" && <div className="dim">{q.min} {q.min_label && `(${q.min_label})`} to {q.max} {q.max_label && `(${q.max_label})`}</div>}
      {q.show_if && <div className="dim">Asked only if {q.show_if.question} is {q.show_if.in.join(" or ")}</div>}
    </div>
  );
}

export default function QuestionEditor({ value, onChange, readOnly = false }) {
  const { sections, questions } = value;
  if (readOnly) return <div className="panel">{questions.map((q, i) => <View key={q.id} q={q} n={i + 1} />)}</div>;

  const put = (next) => onChange({ ...value, questions: next });
  const set = (i, change) => put(questions.map((q, k) => (k === i ? { ...q, ...change } : q)));
  const move = (i, by) => { const next = [...questions]; next.splice(i + by, 0, next.splice(i, 1)[0]); put(next); };
  const add = () => {
    let n = questions.length + 1;
    while (questions.some((q) => q.id === `q${n}`)) n++;
    put([...questions, { id: `q${n}`, section: questions.at(-1)?.section || sections[0]?.id, type: "single", text: "", options: [] }]);
  };

  return (
    <div className="stack">
      <div className="panel">
        {questions.map((q, i) => (
          <div className="question" key={q.id}>
            <div style={{ display: "grid", gridTemplateColumns: "minmax(0, 1fr) 150px", gap: 12 }}>
              <Field label={`Question ${i + 1}`}><textarea rows={2} value={q.text} onChange={(e) => set(i, { text: e.target.value })} /></Field>
              <Field label="Answer">
                <select value={q.type} onChange={(e) => set(i, { type: e.target.value })}>
                  {Object.entries(TYPE).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </Field>
            </div>
            {q.type === "matrix" && <Lines label="Rows" items={q.rows} letter="R" onChange={(rows) => set(i, { rows })} />}
            {HAS_OPTIONS.includes(q.type) && <Lines label="Options" items={q.options} letter="A" onChange={(options) => set(i, { options })} />}
            {q.type === "scale" && (
              <div style={{ display: "grid", gridTemplateColumns: "70px minmax(0, 1fr) 70px minmax(0, 1fr)", gap: 12 }}>
                {["min", "max"].flatMap((k) => [
                  <Field key={k} label={k === "min" ? "From" : "To"}><input type="number" value={q[k] ?? (k === "min" ? 1 : 5)} onChange={(e) => set(i, { [k]: Number(e.target.value) })} /></Field>,
                  <Field key={`${k}l`} label="Means"><input value={q[`${k}_label`] || ""} onChange={(e) => set(i, { [`${k}_label`]: e.target.value })} /></Field>,
                ])}
              </div>
            )}
            <div className="between">
              <span className="row">
                {sections.length > 1 && (
                  <select aria-label="Section" value={q.section} onChange={(e) => set(i, { section: e.target.value })}>
                    {sections.map((s) => <option key={s.id} value={s.id}>{s.title}</option>)}
                  </select>
                )}
                {q.show_if && <span className="dim">Only if {q.show_if.question} is {q.show_if.in.join(" or ")}{" "}
                  <button type="button" className="btn btn-quiet" onClick={() => set(i, { show_if: undefined })}>Always ask</button></span>}
              </span>
              <span className="row">
                <button type="button" className="btn btn-quiet" aria-label={`Move question ${i + 1} up`} disabled={i === 0} onClick={() => move(i, -1)}>↑</button>
                <button type="button" className="btn btn-quiet" aria-label={`Move question ${i + 1} down`} disabled={i === questions.length - 1} onClick={() => move(i, 1)}>↓</button>
                <button type="button" className="btn btn-quiet btn-danger" onClick={() => put(questions.filter((_, k) => k !== i))}>Remove</button>
              </span>
            </div>
          </div>
        ))}
        {!questions.length && <div className="question dim">No questions yet.</div>}
      </div>
      <div><button type="button" className="btn" onClick={add}>Add question</button></div>
    </div>
  );
}
