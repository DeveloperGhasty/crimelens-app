import { ShieldAlert, FileEdit, ListChecks, CheckCircle2, Info } from "lucide-react";

export default function NoticeBanners() {
  return (
    <>
      <div className="disclaimer-wrap">
        <div className="disclaimer-pill" role="note">
          <Info size={16} style={{ flexShrink: 0 }} aria-hidden="true" />
          <span>
            Educational legal research aid grounded in BNS 2023 &amp; Indian Constitution — not
            legal advice.
          </span>
        </div>
      </div>

      <section className="notes-card" aria-label="Privacy Notes and Input Instructions">
        <p className="notes-header">Important Notes &amp; Guidelines</p>
        <ul className="notes-list">
          <li className="notes-item">
            <span className="orb orb-amber" aria-hidden="true">
              <ShieldAlert size={15} />
            </span>
            <span>
              <strong>Privacy Note:</strong> Do not enter real names or places (auto-masked to{" "}
              <code>Person_A</code> if entered).
            </span>
          </li>
          <li className="notes-item">
            <span className="orb orb-blue" aria-hidden="true">
              <FileEdit size={15} />
            </span>
            <span>
              <strong>Detail Tip:</strong> Write the incident in as much detail as possible for
              accurate section matching.
            </span>
          </li>
          <li className="notes-item">
            <span className="orb orb-purple" aria-hidden="true">
              <ListChecks size={15} />
            </span>
            <span>
              <strong>Try to include:</strong> Exact actions, injury or money loss, weapon used, and
              offender&apos;s intention.
            </span>
          </li>
          <li className="notes-item">
            <span className="orb orb-green" aria-hidden="true">
              <CheckCircle2 size={15} />
            </span>
            <span>
              <strong>Strict Grounding:</strong> Outputs &ldquo;No match found&rdquo; when no Indian
              criminal law applies.
            </span>
          </li>
        </ul>
      </section>
    </>
  );
}
