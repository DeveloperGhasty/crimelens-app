import { useEffect, useState } from "react";
import { Scale, ShieldCheck, BookOpenCheck, Settings } from "lucide-react";
import NoticeBanners from "./components/NoticeBanners.jsx";
import CaseInputForm, { INITIAL_CONDITIONS } from "./components/CaseInputForm.jsx";
import AnalysisResult from "./components/AnalysisResult.jsx";
import ErrorState from "./components/ErrorState.jsx";
import ApiSettingsModal, { DEFAULT_API_SETTINGS } from "./components/ApiSettingsModal.jsx";

const STORAGE_KEY = "crimelens_api_settings_v1";

function loadSavedApiSettings() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_API_SETTINGS;
    return { ...DEFAULT_API_SETTINGS, ...JSON.parse(raw) };
  } catch {
    return DEFAULT_API_SETTINGS;
  }
}

export default function App() {
  const [health, setHealth] = useState(null);
  const [samples, setSamples] = useState([]);
  const [activeSampleId, setActiveSampleId] = useState(null);
  const [statement, setStatement] = useState("");
  const [conditions, setConditions] = useState(INITIAL_CONDITIONS);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [errorData, setErrorData] = useState(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [apiSettings, setApiSettings] = useState(loadSavedApiSettings);

  useEffect(() => {
    fetch("/api/health")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => setHealth(data))
      .catch(() => setHealth(null));

    fetch("/api/samples")
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => setSamples(data?.samples || []))
      .catch(() => setSamples([]));
  }, []);

  const handleApplySample = (sample) => {
    setActiveSampleId(sample.id);
    setStatement(sample.statement);
    setConditions({ ...INITIAL_CONDITIONS, ...sample.conditions });
    setResult(null);
    setErrorData(null);
  };

  const handleReset = () => {
    setActiveSampleId(null);
    setStatement("");
    setConditions(INITIAL_CONDITIONS);
    setResult(null);
    setErrorData(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!statement.trim() || loading) return;

    setLoading(true);
    setResult(null);
    setErrorData(null);

    const controller = new AbortController();
    const timerId = setTimeout(() => controller.abort(), 45000);

    try {
      const headers = { "Content-Type": "application/json" };
      if (apiSettings.groqKey) headers["X-Groq-Key"] = apiSettings.groqKey;
      if (apiSettings.geminiKey) headers["X-Gemini-Key"] = apiSettings.geminiKey;
      if (apiSettings.groqModel) headers["X-Groq-Model"] = apiSettings.groqModel;
      if (apiSettings.geminiModel) headers["X-Gemini-Model"] = apiSettings.geminiModel;

      const resp = await fetch("/api/analyze", {
        method: "POST",
        headers,
        body: JSON.stringify({ statement, conditions }),
        signal: controller.signal,
      });

      if (!resp.ok) {
        setErrorData({
          user_message: `Backend returned status ${resp.status}. Please retry.`,
        });
        return;
      }

      const data = await resp.json();
      if (data.ok === false) {
        setErrorData(data);
      } else {
        setResult(data);
      }
    } catch (err) {
      const isAbort = err?.name === "AbortError";
      setErrorData({
        user_message: isAbort
          ? "Request timed out after 30 seconds. Please retry."
          : "Could not connect to the backend server on port 8000.",
      });
    } finally {
      clearTimeout(timerId);
      setLoading(false);
    }
  };

  const hasCustomKey = Boolean(apiSettings.groqKey || apiSettings.geminiKey);
  const apiReady = Boolean(
    hasCustomKey || health?.groq_configured || health?.gemini_configured
  );

  const handleSaveApiSettings = (next) => {
    setApiSettings(next);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    } catch {
      // ignore storage failure
    }
  };

  const handleResetApiSettings = () => {
    setApiSettings(DEFAULT_API_SETTINGS);
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      // ignore
    }
  };

  return (
    <div className="app-shell">
      <header className="navbar">
        <div className="brand">
          <div className="brand-orb" aria-hidden="true">
            <Scale size={20} />
          </div>
          <h1 className="brand-name">CrimeLens</h1>
        </div>

        <div className="nav-capsules">
          <span className="capsule">
            <ShieldCheck size={14} aria-hidden="true" />
            Zero Logs · Auto-Masked
          </span>
          <span className="capsule capsule-ok">
            <BookOpenCheck size={14} aria-hidden="true" />
            {health ? `${health.law_files_loaded} BNS & Law Files` : "BNS 2023 + Constitution"}
          </span>
          {health ? (
            <span className={`capsule ${apiReady ? "capsule-ok" : "capsule-warn"}`}>
              <span className="status-dot" aria-hidden="true" />
              {hasCustomKey
                ? "Custom API Keys Active"
                : apiReady
                ? "AI Legal Engine Ready"
                : "API Key Missing"}
            </span>
          ) : (
            <span className="capsule capsule-warn">
              <span className="status-dot" aria-hidden="true" />
              Backend Offline
            </span>
          )}
          <button
            type="button"
            className="settings-btn"
            onClick={() => setSettingsOpen(true)}
            title="API Key Settings"
            aria-label="Open API Key Settings"
          >
            <Settings size={16} aria-hidden="true" />
          </button>
        </div>
      </header>

      <ApiSettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        settings={apiSettings}
        onSave={handleSaveApiSettings}
        onReset={handleResetApiSettings}
        serverHealth={health}
      />

      <NoticeBanners />

      <main>
        <CaseInputForm
          statement={statement}
          setStatement={(val) => {
            setActiveSampleId(null);
            setStatement(val);
          }}
          conditions={conditions}
          setConditions={setConditions}
          samples={samples}
          activeSampleId={activeSampleId}
          loading={loading}
          onSubmit={handleSubmit}
          onReset={handleReset}
          onApplySample={handleApplySample}
        />

        <div aria-live="polite">
          {errorData ? (
            <ErrorState errorData={errorData} />
          ) : result ? (
            <AnalysisResult response={result} />
          ) : null}
        </div>
      </main>
    </div>
  );
}
