import { useEffect, useState } from "react";
import "./App.css";

const INITIAL_FORM = {
  error_code: "",
  api_type: "",
  request_payload: "",
  socket_issue: "",
  auth_issue: "",
  client_language: "",
  logs_snippet: "",
};

function Section({ title, children, badge }) {
  return (
    <section className="output-section">
      <div className="section-header">
        <h3>{title}</h3>
        {badge}
      </div>
      {children}
    </section>
  );
}

function EscalationBadge({ level }) {
  const map = {
    low: { label: "Tier 1", className: "badge-low" },
    medium: { label: "SME / Tier 2", className: "badge-medium" },
    high: { label: "Engineering", className: "badge-high" },
  };
  const info = map[level] || map.low;
  return <span className={`badge ${info.className}`}>{info.label}</span>;
}

export default function App() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [metadata, setMetadata] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [checked, setChecked] = useState({});

  useEffect(() => {
    fetch("/api/metadata")
      .then((r) => r.json())
      .then(setMetadata)
      .catch(() => setMetadata({}));
  }, []);

  const update = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);
    setChecked({});

    const body = Object.fromEntries(
      Object.entries(form).map(([k, v]) => [k, v.trim() || null])
    );

    try {
      const res = await fetch("/api/triage", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error(`Server returned ${res.status}`);
      const data = await res.json();
      setResult(data);
    } catch (err) {
      setError(
        "Could not reach the API. Start the backend: cd backend && uvicorn app.main:app --reload"
      );
    } finally {
      setLoading(false);
    }
  };

  const copyTemplate = () => {
    if (result?.response_template) {
      navigator.clipboard.writeText(result.response_template);
    }
  };

  const toggleCheck = (id) => {
    setChecked((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <p className="eyebrow">Internal tool · Knowledge standardization</p>
          <h1>API Support Troubleshooting Assistant</h1>
          <p className="subtitle">
            Standardize issue triage, documentation lookup, and escalation for
            common API integration problems.
          </p>
        </div>
      </header>

      <main className="layout">
        <form className="panel input-panel" onSubmit={handleSubmit}>
          <h2>Ticket intake</h2>
          <p className="panel-desc">Enter what the client reported. Leave fields blank if unknown.</p>

          <label>
            Error code
            <input
              type="text"
              placeholder="e.g. 401, 429, 500"
              value={form.error_code}
              onChange={(e) => update("error_code", e.target.value)}
              list="error-codes"
            />
            <datalist id="error-codes">
              {metadata?.error_codes?.map((c) => (
                <option key={c} value={c} />
              ))}
            </datalist>
          </label>

          <label>
            API type
            <select value={form.api_type} onChange={(e) => update("api_type", e.target.value)}>
              <option value="">— Select —</option>
              {metadata?.api_types?.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>

          <label>
            Client language
            <select
              value={form.client_language}
              onChange={(e) => update("client_language", e.target.value)}
            >
              <option value="">— Select —</option>
              {metadata?.languages?.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
          </label>

          <label>
            Socket issue
            <select value={form.socket_issue} onChange={(e) => update("socket_issue", e.target.value)}>
              <option value="">— None —</option>
              {metadata?.socket_issues?.map((s) => (
                <option key={s} value={s}>
                  {s.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </label>

          <label>
            Auth issue
            <select value={form.auth_issue} onChange={(e) => update("auth_issue", e.target.value)}>
              <option value="">— None —</option>
              {metadata?.auth_issues?.map((a) => (
                <option key={a} value={a}>
                  {a.replace(/_/g, " ")}
                </option>
              ))}
            </select>
          </label>

          <label>
            Request payload (redacted)
            <textarea
              rows={4}
              placeholder='{"endpoint": "/v2/orders", ...}'
              value={form.request_payload}
              onChange={(e) => update("request_payload", e.target.value)}
            />
          </label>

          <label>
            Logs / snippet
            <textarea
              rows={5}
              placeholder="Paste error logs, stack trace, or response body..."
              value={form.logs_snippet}
              onChange={(e) => update("logs_snippet", e.target.value)}
            />
          </label>

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? "Analyzing…" : "Run triage"}
          </button>
        </form>

        <div className="panel output-panel">
          <h2>Triage output</h2>

          {error && <div className="alert alert-error">{error}</div>}

          {!result && !error && (
            <p className="empty-state">
              Submit a ticket to see likely causes, steps, docs, escalation guidance,
              and a response template.
            </p>
          )}

          {result && (
            <>
              <div className="classification-bar">
                <span className="classification">{result.classification}</span>
                {result.detected_error_code && (
                  <span className="detected">Detected: HTTP {result.detected_error_code}</span>
                )}
              </div>

              <Section title="Likely causes">
                <ul>
                  {result.likely_causes.map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </Section>

              <Section title="Troubleshooting steps">
                <ol>
                  {result.troubleshooting_steps.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ol>
              </Section>

              <Section title="Documentation">
                <ul className="doc-list">
                  {result.documentation.map((d, i) => (
                    <li key={i}>
                      <a href={d.url} target="_blank" rel="noreferrer">
                        {d.title}
                      </a>
                    </li>
                  ))}
                </ul>
              </Section>

              <Section
                title="Escalation"
                badge={
                  <EscalationBadge
                    level={
                      result.escalation.action.includes("Engineering")
                        ? "high"
                        : result.escalation.action.includes("Tier 2")
                          ? "medium"
                          : "low"
                    }
                  />
                }
              >
                <p>
                  <strong>{result.escalation.action}</strong>
                </p>
                <p className="muted">{result.escalation.rationale}</p>
                <p className="muted">
                  Include in ticket: {result.escalation.ticket_fields.join(", ")}
                </p>
              </Section>

              <Section title="Support checklist">
                <ul className="checklist">
                  {result.checklist.map((item) => (
                    <li key={item.id}>
                      <label>
                        <input
                          type="checkbox"
                          checked={!!checked[item.id]}
                          onChange={() => toggleCheck(item.id)}
                        />
                        <span className={item.required ? "required" : ""}>{item.label}</span>
                      </label>
                    </li>
                  ))}
                </ul>
              </Section>

              <Section title="Response template">
                <pre className="template">{result.response_template}</pre>
                <button type="button" className="btn-secondary" onClick={copyTemplate}>
                  Copy to clipboard
                </button>
              </Section>
            </>
          )}
        </div>
      </main>
    </div>
  );
}
