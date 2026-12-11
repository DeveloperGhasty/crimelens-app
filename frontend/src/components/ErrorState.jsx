import { AlertTriangle, EyeOff, FileText } from "lucide-react";

export default function ErrorState({ errorData }) {
  const { user_message, details, anonymization, matched_sources: matchedSources } = errorData;

  return (
    <div className="results-stack">
      <div className="alert-card alert-error" role="alert">
        <strong style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "1rem" }}>
          <AlertTriangle size={18} aria-hidden="true" />
          AI Request Handled Safely
        </strong>
        <p style={{ margin: "0.4rem 0 0", fontSize: "0.9rem" }}>
          {user_message || "Could not complete the AI request right now. Please retry."}
        </p>
        {details?.length > 0 && (
          <ul style={{ margin: "0.5rem 0 0", paddingLeft: "1.15rem", fontSize: "0.82rem" }}>
            {details.map((d, idx) => (
              <li key={idx}>{d}</li>
            ))}
          </ul>
        )}
      </div>

      {anonymization && (
        <div className="anon-strip">
          <strong>
            <EyeOff size={14} style={{ verticalAlign: "-2px", marginRight: 5 }} aria-hidden="true" />
            Auto-Anonymized Input:
          </strong>
          <p className="anon-quote">{anonymization.anonymized_statement}</p>
        </div>
      )}

      {matchedSources?.length > 0 && (
        <section className="card">
          <h3 className="card-title">
            <FileText size={18} aria-hidden="true" />
            Locally Matched Law Files ({matchedSources.length})
          </h3>
          {matchedSources.map((src) => (
            <details key={src.doc_id} className="source-details">
              <summary>
                <span>
                  {src.doc_id} — {src.title}
                </span>
                <span className="ipc-chip">{src.rel_path}</span>
              </summary>
              <pre className="source-pre">{src.markdown}</pre>
            </details>
          ))}
        </section>
      )}
    </div>
  );
}
