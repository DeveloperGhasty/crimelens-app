import { useState } from "react";
import {
  AlertCircle,
  BookOpen,
  Check,
  Copy,
  EyeOff,
  FileText,
  Gavel,
  Info,
  Scale,
} from "lucide-react";

function formatPunishmentForCopy(analysis) {
  const practical = analysis.practical_punishment_analysis || {};
  const lines = [
    "Practical Punishment:",
    `Recommended Sentence: ${practical.recommended_sentence_range || "Refer statutory punishment"}`,
  ];
  if (practical.statutory_fine) {
    lines.push(`Statutory Fine Rule: ${practical.statutory_fine}`);
  }
  if (practical.estimated_fine_or_compensation) {
    lines.push(`Estimated Fine / Compensation: ${practical.estimated_fine_or_compensation}`);
  }
  if (practical.sentencing_and_constitutional_reasoning) {
    lines.push(`Reasoning: ${practical.sentencing_and_constitutional_reasoning}`);
  }
  lines.push(
    `Aggravating Factors: ${
      practical.aggravating_factors?.length ? practical.aggravating_factors.join("; ") : "None noted"
    }`
  );
  lines.push(
    `Mitigating Factors: ${
      practical.mitigating_factors?.length ? practical.mitigating_factors.join("; ") : "None noted"
    }`
  );
  return lines.join("\n");
}

function formatAssessmentForCopy(analysis) {
  const intensity = analysis.crime_intensity || {};
  const lines = [
    "Case Assessment:",
    `Intensity: ${intensity.level || "Moderate"} Intensity${
      intensity.score_out_of_10 ? ` (${intensity.score_out_of_10}/10)` : ""
    }`,
  ];
  if (analysis.case_summary) lines.push(`Summary: ${analysis.case_summary}`);
  if (intensity.reasoning) lines.push(`Basis: ${intensity.reasoning}`);
  return lines.join("\n");
}

function formatSectionsForCopy(analysis) {
  const sections = analysis.applicable_sections || [];
  const lines = [`Sections Involved (${sections.length}):`];
  sections.forEach((sec, idx) => {
    const ipc = sec.legacy_ipc_equivalent ? ` [${sec.legacy_ipc_equivalent}]` : "";
    lines.push(`${idx + 1}. ${sec.provision_name}${ipc}`);
    if (sec.why_it_applies) lines.push(`   Applies because: ${sec.why_it_applies}`);
    if (sec.procedural_status) lines.push(`   Procedure: ${sec.procedural_status}`);
    if (sec.statutory_punishment) lines.push(`   Statutory Punishment: ${sec.statutory_punishment}`);
  });
  return lines.join("\n");
}

function SectionCopyButton({ id, copiedId, onCopy, label }) {
  const isCopied = copiedId === id;
  return (
    <button
      type="button"
      className="section-copy-btn"
      onClick={() => onCopy(id)}
      aria-label={label}
      title={label}
    >
      {isCopied ? (
        <>
          <Check size={13} color="#15803d" aria-hidden="true" />
          Copied
        </>
      ) : (
        <>
          <Copy size={13} aria-hidden="true" />
          Copy
        </>
      )}
    </button>
  );
}

function AnonymizationStrip({ anonymization }) {
  if (!anonymization) return null;
  return (
    <div className="anon-strip">
      <strong>
        <EyeOff size={14} style={{ verticalAlign: "-2px", marginRight: 6 }} aria-hidden="true" />
        Auto-Anonymized Input ({anonymization.redactions_count} masked):
      </strong>
      <p className="anon-quote">{anonymization.anonymized_statement}</p>
    </div>
  );
}

function SourcesDrawer({ matchedSources }) {
  if (!matchedSources?.length) return null;
  return (
    <section className="card" aria-labelledby="sources-heading">
      <h3 id="sources-heading" className="card-title">
        <span className="orb orb-blue" aria-hidden="true">
          <FileText size={15} />
        </span>
        Matched Law Markdown Files ({matchedSources.length})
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
  );
}

export default function AnalysisResult({ response }) {
  const [copiedId, setCopiedId] = useState(null);
  const { anonymization, matched_sources: matchedSources, analysis } = response;

  if (!analysis || !analysis.match_found) {
    return (
      <div className="results-stack">
        <div className="alert-card alert-nomatch" role="status">
          <strong style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "1rem" }}>
            <AlertCircle size={18} aria-hidden="true" />
            {analysis?.message || "No match found"}
          </strong>
          <p style={{ margin: "0.35rem 0 0", color: "#475569", fontSize: "0.88rem" }}>
            No Indian criminal law or Constitutional provision matched this input.
          </p>
        </div>
        <AnonymizationStrip anonymization={anonymization} />
      </div>
    );
  }

  const intensity = analysis.crime_intensity || {};
  const level = (intensity.level || "Moderate").toLowerCase();
  const badgeClass =
    level === "low"
      ? "intensity-low"
      : level === "high"
      ? "intensity-high"
      : level === "heinous"
      ? "intensity-heinous"
      : "intensity-moderate";

  const practical = analysis.practical_punishment_analysis || {};
  const sections = analysis.applicable_sections || [];
  const gaps = analysis.missing_details_to_improve_accuracy || [];

  const handleCopySection = async (sectionId) => {
    const text =
      sectionId === "punishment"
        ? formatPunishmentForCopy(analysis)
        : sectionId === "assessment"
        ? formatAssessmentForCopy(analysis)
        : formatSectionsForCopy(analysis);

    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
    setCopiedId(sectionId);
    setTimeout(() => setCopiedId((prev) => (prev === sectionId ? null : prev)), 2000);
  };

  return (
    <div className="results-stack">
      {/* 1. Practical Punishment FIRST */}
      <section className="punishment-hero" aria-labelledby="punishment-heading">
        <div className="punishment-hero-head">
          <div style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
            <span className="orb orb-green" aria-hidden="true">
              <Scale size={15} />
            </span>
            <h3 id="punishment-heading" className="punishment-hero-title">
              Practical Punishment
            </h3>
          </div>
          <SectionCopyButton
            id="punishment"
            copiedId={copiedId}
            onCopy={handleCopySection}
            label="Copy Practical Punishment"
          />
        </div>
        <p className="punishment-hero-range">
          {practical.recommended_sentence_range || "Refer statutory punishment below"}
        </p>

        {(practical.statutory_fine || practical.estimated_fine_or_compensation) && (
          <div className="fine-grid">
            {practical.statutory_fine && (
              <div className="fine-box">
                <span className="fine-label">Statutory Fine Rule</span>
                <span className="fine-value">{practical.statutory_fine}</span>
              </div>
            )}
            {practical.estimated_fine_or_compensation && (
              <div className="fine-box fine-box-est">
                <span className="fine-label">Estimated Fine / Compensation</span>
                <span className="fine-value">{practical.estimated_fine_or_compensation}</span>
              </div>
            )}
          </div>
        )}

        {practical.sentencing_and_constitutional_reasoning && (
          <p className="punishment-hero-reason">
            {practical.sentencing_and_constitutional_reasoning}
          </p>
        )}

        <div className="factors-grid">
          <div className="factor-box">
            <h4 style={{ color: "#9a3412" }}>Aggravating Factors</h4>
            <ul>
              {(practical.aggravating_factors?.length
                ? practical.aggravating_factors
                : ["None noted"]
              ).map((f, i) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </div>
          <div className="factor-box">
            <h4 style={{ color: "#166534" }}>Mitigating Factors</h4>
            <ul>
              {(practical.mitigating_factors?.length
                ? practical.mitigating_factors
                : ["None noted"]
              ).map((f, i) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* 2. Case Assessment SECOND */}
      <section className="card" aria-labelledby="assessment-heading">
        <div className="intensity-row">
          <h3 id="assessment-heading" className="card-title" style={{ margin: 0 }}>
            <span className="orb orb-amber" aria-hidden="true">
              <Gavel size={15} />
            </span>
            Case Assessment
          </h3>
          <div className="card-head-actions">
            <span className={`intensity-badge ${badgeClass}`}>
              {intensity.level || "Moderate"} Intensity
              {intensity.score_out_of_10 ? ` (${intensity.score_out_of_10}/10)` : ""}
            </span>
            <SectionCopyButton
              id="assessment"
              copiedId={copiedId}
              onCopy={handleCopySection}
              label="Copy Case Assessment"
            />
          </div>
        </div>
        <p style={{ margin: "0.35rem 0 0.45rem", fontSize: "0.95rem", color: "#0f172a" }}>
          {analysis.case_summary}
        </p>
        {intensity.reasoning && (
          <p style={{ margin: 0, fontSize: "0.87rem", color: "#475569" }}>
            {intensity.reasoning}
          </p>
        )}
      </section>

      {/* 3. Sections Involved THIRD */}
      <section className="card" aria-labelledby="sections-heading">
        <div className="card-head-row">
          <h3 id="sections-heading" className="card-title" style={{ margin: 0 }}>
            <span className="orb orb-purple" aria-hidden="true">
              <BookOpen size={15} />
            </span>
            Sections Involved ({sections.length})
          </h3>
          <SectionCopyButton
            id="sections"
            copiedId={copiedId}
            onCopy={handleCopySection}
            label="Copy Sections Involved"
          />
        </div>
        {sections.map((sec, idx) => (
          <article key={idx} className="section-item">
            <div className="section-top">
              <span className="section-name">{sec.provision_name}</span>
              {sec.legacy_ipc_equivalent && (
                <span className="ipc-chip">{sec.legacy_ipc_equivalent}</span>
              )}
            </div>
            <p className="section-meta">{sec.why_it_applies}</p>
            {sec.procedural_status && (
              <p className="section-meta">
                <strong>Procedure:</strong> {sec.procedural_status}
              </p>
            )}
            <div className="statutory-box">
              <strong>Statutory Punishment:</strong> {sec.statutory_punishment}
            </div>
          </article>
        ))}
      </section>

      <AnonymizationStrip anonymization={anonymization} />

      {gaps.length > 0 && (
        <section className="card" aria-labelledby="gaps-heading">
          <h3 id="gaps-heading" className="card-title">
            <span className="orb orb-blue" aria-hidden="true">
              <Info size={15} />
            </span>
            Missing Details That Can Refine Accuracy
          </h3>
          <ul style={{ margin: 0, paddingLeft: "1.2rem", fontSize: "0.87rem", color: "#475569" }}>
            {gaps.map((g, i) => (
              <li key={i}>{g}</li>
            ))}
          </ul>
        </section>
      )}

      <SourcesDrawer matchedSources={matchedSources} />
    </div>
  );
}
