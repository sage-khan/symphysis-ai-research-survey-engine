const LABEL = { idle: "Not running", running: "Running", complete: "Finished", error: "Failed", pending_manual: "Waiting for paste", stopped: "Stopped" };

export default function StatusDot({ status, label }) {
  return <span className="tag"><span className={`dot dot-${status}`} />{label || LABEL[status] || status}</span>;
}
