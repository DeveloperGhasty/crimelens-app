import { useEffect, useState } from "react";
import { CheckCircle2, Eye, EyeOff, KeyRound, Loader2, RotateCcw, X, XCircle } from "lucide-react";

export const DEFAULT_API_SETTINGS = {
  groqKey: "",
  geminiKey: "",
  groqModel: "openai/gpt-oss-120b",
  geminiModel: "gemini-flash-latest",
};

export default function ApiSettingsModal({
  isOpen,
  onClose,
  settings,
  onSave,
  onReset,
  serverHealth,
}) {
  const [draft, setDraft] = useState(settings);
  const [showGroq, setShowGroq] = useState(false);
  const [showGemini, setShowGemini] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);

  useEffect(() => {
    if (isOpen) {
      setDraft(settings);
      setTestResult(null);
    }
  }, [isOpen, settings]);

  if (!isOpen) return null;

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const resp = await fetch("/api/test-keys", {
        method: "POST",
        headers: {
          "X-Groq-Key": draft.groqKey.trim(),
          "X-Gemini-Key": draft.geminiKey.trim(),
          "X-Groq-Model": draft.groqModel.trim(),
          "X-Gemini-Model": draft.geminiModel.trim(),
        },
      });
      const data = await resp.json();
      setTestResult(data.results || null);
    } catch {
      setTestResult({ error: "Could not reach backend to test keys." });
    } finally {
      setTesting(false);
    }
  };

  const handleSave = (e) => {
    e.preventDefault();
    onSave({
      groqKey: draft.groqKey.trim(),
      geminiKey: draft.geminiKey.trim(),
      groqModel: draft.groqModel.trim() || DEFAULT_API_SETTINGS.groqModel,
      geminiModel: draft.geminiModel.trim() || DEFAULT_API_SETTINGS.geminiModel,
    });
    onClose();
  };

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div
        className="modal-card"
        role="dialog"
        aria-modal="true"
        aria-labelledby="api-settings-title"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="modal-head">
          <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
            <span className="orb orb-blue" aria-hidden="true">
              <KeyRound size={15} />
            </span>
            <div>
              <h2 id="api-settings-title" className="modal-title">
                API Key Settings
              </h2>
              <p className="modal-sub">
                Override Groq &amp; Gemini keys in your browser without editing code.
              </p>
            </div>
          </div>
          <button type="button" className="icon-close-btn" onClick={onClose} aria-label="Close">
            <X size={18} />
          </button>
        </div>

        <form onSubmit={handleSave}>
          <div className="modal-field">
            <label htmlFor="set-groq-key">Groq API Key (Primary)</label>
            <div className="secret-row">
              <input
                id="set-groq-key"
                type={showGroq ? "text" : "password"}
                value={draft.groqKey}
                onChange={(e) => setDraft({ ...draft, groqKey: e.target.value })}
                placeholder={
                  serverHealth?.groq_configured
                    ? "Leave blank to use server default (.env)"
                    : "Paste gsk_... key (free at console.groq.com)"
                }
                autoComplete="off"
                spellCheck={false}
              />
              <button
                type="button"
                className="eye-btn"
                onClick={() => setShowGroq((v) => !v)}
                aria-label={showGroq ? "Hide Groq key" : "Show Groq key"}
              >
                {showGroq ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <div className="modal-field">
            <label htmlFor="set-gemini-key">Google Gemini API Key (Fallback)</label>
            <div className="secret-row">
              <input
                id="set-gemini-key"
                type={showGemini ? "text" : "password"}
                value={draft.geminiKey}
                onChange={(e) => setDraft({ ...draft, geminiKey: e.target.value })}
                placeholder={
                  serverHealth?.gemini_configured
                    ? "Leave blank to use server default (.env)"
                    : "Paste AIza... / AQ... key (free at aistudio.google.com)"
                }
                autoComplete="off"
                spellCheck={false}
              />
              <button
                type="button"
                className="eye-btn"
                onClick={() => setShowGemini((v) => !v)}
                aria-label={showGemini ? "Hide Gemini key" : "Show Gemini key"}
              >
                {showGemini ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </div>

          <div className="modal-models-grid">
            <div className="modal-field">
              <label htmlFor="set-groq-model">Groq Model ID</label>
              <input
                id="set-groq-model"
                type="text"
                value={draft.groqModel}
                onChange={(e) => setDraft({ ...draft, groqModel: e.target.value })}
              />
            </div>
            <div className="modal-field">
              <label htmlFor="set-gemini-model">Gemini Model ID</label>
              <input
                id="set-gemini-model"
                type="text"
                value={draft.geminiModel}
                onChange={(e) => setDraft({ ...draft, geminiModel: e.target.value })}
              />
            </div>
          </div>

          {testResult && (
            <div className="test-results-box">
              {testResult.error ? (
                <span>{testResult.error}</span>
              ) : (
                <>
                  <div className="test-row">
                    {testResult.groq?.ok ? (
                      <CheckCircle2 size={15} color="#15803d" />
                    ) : (
                      <XCircle size={15} color="#b91c1c" />
                    )}
                    <span>
                      <strong>Groq ({testResult.groq?.model}):</strong> {testResult.groq?.message}
                    </span>
                  </div>
                  <div className="test-row">
                    {testResult.gemini?.ok ? (
                      <CheckCircle2 size={15} color="#15803d" />
                    ) : (
                      <XCircle size={15} color="#b91c1c" />
                    )}
                    <span>
                      <strong>Gemini ({testResult.gemini?.model}):</strong>{" "}
                      {testResult.gemini?.message}
                    </span>
                  </div>
                </>
              )}
            </div>
          )}

          <div className="modal-actions">
            <button
              type="button"
              className="btn-secondary"
              onClick={() => {
                onReset();
                setDraft(DEFAULT_API_SETTINGS);
                setTestResult(null);
              }}
            >
              <RotateCcw size={14} style={{ verticalAlign: "-2px", marginRight: 5 }} />
              Use Server Default
            </button>

            <div style={{ display: "flex", gap: "0.55rem", flexWrap: "wrap" }}>
              <button type="button" className="btn-secondary" onClick={handleTest} disabled={testing}>
                {testing ? (
                  <>
                    <Loader2 size={14} className="spinner" style={{ verticalAlign: "-2px", marginRight: 5 }} />
                    Testing...
                  </>
                ) : (
                  "Test Keys"
                )}
              </button>
              <button type="submit" className="btn-primary" style={{ padding: "0.65rem 1.35rem", minHeight: 42 }}>
                Save Settings
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}

