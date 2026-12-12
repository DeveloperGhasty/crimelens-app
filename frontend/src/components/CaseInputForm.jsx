import { FileText, Loader2, Sparkles } from "lucide-react";

export const INITIAL_CONDITIONS = {
  intent: "unspecified",
  weapon_used: "none",
  injury_severity: "none",
  victim_category: "adult_civilian",
  offender_history: "first_time",
  property_value: "not_applicable",
  group_size: "individual",
  additional_context: "",
};

const SHORT_SAMPLE_TITLES = {
  petty_theft: "Petty Theft (<₹5k)",
  grievous_weapon: "Rod Assault (Fracture)",
  hit_and_run: "Hit & Run (Fatal)",
  upi_scam: "UPI Bank Scam",
};

export default function CaseInputForm({
  statement,
  setStatement,
  conditions,
  setConditions,
  samples,
  activeSampleId,
  loading,
  onSubmit,
  onReset,
  onApplySample,
}) {
  const updateCond = (key, value) => {
    setConditions((prev) => ({ ...prev, [key]: value }));
  };

  return (
    <section aria-labelledby="statement-label">
      {samples.length > 0 && (
        <div className="examples-section">
          <p className="examples-caption">Try a Sample Case</p>
          <div className="examples-row" role="group" aria-label="Example crime statements">
            {samples.map((s) => (
              <button
                key={s.id}
                type="button"
                className={`example-btn ${activeSampleId === s.id ? "example-btn-active" : ""}`}
                onClick={() => onApplySample(s)}
              >
                <FileText size={14} style={{ flexShrink: 0, opacity: 0.7 }} aria-hidden="true" />
                <span>{SHORT_SAMPLE_TITLES[s.id] || s.label}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      <label id="statement-label" htmlFor="crime-statement" className="statement-heading">
        Enter Incident Statement
      </label>

      <div className="ai-halo-wrapper">
        <div className="input-card">
          <form onSubmit={onSubmit}>
            <textarea
              id="crime-statement"
              name="statement"
              required
              minLength={10}
              maxLength={4000}
              value={statement}
              onChange={(e) => setStatement(e.target.value)}
              placeholder="Describe what happened, how it happened, any injury or financial loss, weapon used, and the offender's intention..."
            />

            <fieldset className="fieldset-conditions">
              <legend>Case Conditions (Optional Filters for Accurate Punishment)</legend>
              <div className="conditions-grid">
                <div className="cond-field">
                  <label htmlFor="cond-intent">Intention / State of Mind</label>
                  <select
                    id="cond-intent"
                    name="intent"
                    value={conditions.intent}
                    onChange={(e) => updateCond("intent", e.target.value)}
                  >
                    <option value="unspecified">Not sure — infer from statement</option>
                    <option value="intentional_premeditated">
                      Planned / Intentional (deliberately meant to harm or steal)
                    </option>
                    <option value="sudden_provocation">
                      Sudden Fight / Anger (unplanned provocation)
                    </option>
                    <option value="rash_negligent">
                      Careless / Accident (no intent to harm, e.g., rash driving)
                    </option>
                    <option value="self_defence">
                      Self-Defence (protecting self or property from attack)
                    </option>
                  </select>
                </div>

                <div className="cond-field">
                  <label htmlFor="cond-weapon">Weapon / Means Used</label>
                  <select
                    id="cond-weapon"
                    name="weapon_used"
                    value={conditions.weapon_used}
                    onChange={(e) => updateCond("weapon_used", e.target.value)}
                  >
                    <option value="none">None (bare hands, pushing, or verbal threat)</option>
                    <option value="blunt_rod">Blunt Object (wooden stick, iron rod, stone)</option>
                    <option value="knife_sharp">Sharp Weapon (knife, blade, axe)</option>
                    <option value="firearm">Firearm or Explosive (gun, pistol)</option>
                    <option value="acid_corrosive">Acid, Poison, or Fire</option>
                    <option value="digital_document">
                      Online / Forgery (UPI scam, fake document)
                    </option>
                  </select>
                </div>

                <div className="cond-field">
                  <label htmlFor="cond-injury">Injury / Physical Harm Caused</label>
                  <select
                    id="cond-injury"
                    name="injury_severity"
                    value={conditions.injury_severity}
                    onChange={(e) => updateCond("injury_severity", e.target.value)}
                  >
                    <option value="none">No Physical Injury (theft, fraud, or threat only)</option>
                    <option value="minor_injury">
                      Minor Hurt (slap, punch, bruises, nosebleed, pain under 20 days)
                    </option>
                    <option value="grievous_injury">
                      Grievous Hurt (broken bone/fracture, 20+ days pain, permanent harm)
                    </option>
                    <option value="death">Death / Fatal Outcome</option>
                  </select>
                </div>

                <div className="cond-field">
                  <label htmlFor="cond-victim">Victim Category</label>
                  <select
                    id="cond-victim"
                    name="victim_category"
                    value={conditions.victim_category}
                    onChange={(e) => updateCond("victim_category", e.target.value)}
                  >
                    <option value="adult_civilian">Adult Civilian</option>
                    <option value="woman">Woman</option>
                    <option value="minor">Child / Minor (under 18 years)</option>
                    <option value="public_servant">Public Servant / Police on Duty</option>
                  </select>
                </div>

                <div className="cond-field">
                  <label htmlFor="cond-history">Offender History</label>
                  <select
                    id="cond-history"
                    name="offender_history"
                    value={conditions.offender_history}
                    onChange={(e) => updateCond("offender_history", e.target.value)}
                  >
                    <option value="first_time">First-Time Offender (no prior record)</option>
                    <option value="unknown_history">Don&apos;t know offender history</option>
                    <option value="repeat_offender">Repeat Offender (previously convicted)</option>
                  </select>
                </div>

                <div className="cond-field">
                  <label htmlFor="cond-prop">Money / Property Loss Value</label>
                  <select
                    id="cond-prop"
                    name="property_value"
                    value={conditions.property_value}
                    onChange={(e) => updateCond("property_value", e.target.value)}
                  >
                    <option value="not_applicable">Not Applicable (no property/money lost)</option>
                    <option value="under_5000">Small — Under ₹5,000 (petty value)</option>
                    <option value="5000_to_1lakh">Medium — ₹5,000 to ₹1,00,000</option>
                    <option value="above_1lakh">High — Above ₹1,00,000</option>
                  </select>
                </div>

                <div className="cond-field">
                  <label htmlFor="cond-group">Offenders Involved</label>
                  <select
                    id="cond-group"
                    name="group_size"
                    value={conditions.group_size}
                    onChange={(e) => updateCond("group_size", e.target.value)}
                  >
                    <option value="individual">Single Person (1 offender)</option>
                    <option value="2_to_4">Small Group (2 to 4 offenders)</option>
                    <option value="five_or_more">Mob / Large Group (5 or more offenders)</option>
                  </select>
                </div>

                <div className="cond-field">
                  <label htmlFor="cond-extra">Extra Context (Optional)</label>
                  <input
                    type="text"
                    id="cond-extra"
                    name="additional_context"
                    maxLength={600}
                    value={conditions.additional_context}
                    onChange={(e) => updateCond("additional_context", e.target.value)}
                    placeholder="e.g., Item returned, offender fled, victim provoked"
                  />
                </div>
              </div>
            </fieldset>

            <div className="actions-row">
              <button type="button" className="btn-secondary" onClick={onReset} disabled={loading}>
                Clear
              </button>

              <button type="submit" className="btn-primary" disabled={loading}>
                {loading ? (
                  <>
                    <Loader2 size={18} className="spinner" aria-hidden="true" />
                    Analyzing Crime...
                  </>
                ) : (
                  <>
                    <Sparkles size={18} aria-hidden="true" />
                    Analyze Crime
                  </>
                )}
              </button>
            </div>
          </form>
        </div>
      </div>
    </section>
  );
}
