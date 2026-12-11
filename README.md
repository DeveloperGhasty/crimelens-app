# NyayaScope — Indian Criminal Law & Sentencing Research Assistant

A stateless, light-themed legal research web application that analyzes an incident statement and case conditions, classifies **crime intensity**, identifies applicable **Bharatiya Nyaya Sanhita (BNS 2023)**, **legacy IPC equivalents**, and **Indian Constitutional** provisions, and suggests **practical punishment & sentencing reasoning**.

---

## Key Features Built In
- **Zero Login / Zero Database (100% Stateless):** No accounts, no history logs, no file writes per request.
- **Two Mandatory UI Notices:** Privacy warning (no real names/places) and educational research disclaimer.
- **Auto-Anonymizer (`spaCy en_core_web_sm` + Indian-context Regex):** Masks accidental names (`Person_A`), locations (`Location_A`), phone numbers, Aadhaar, PAN, and emails in memory before any LLM call.
- **Strict Markdown-Only RAG:** Searches **383 local Markdown law files** (`laws/bns/` all 358 BNS sections, `laws/constitution/`, and `laws/precedents/`) using local Hybrid BM25 + TF-IDF (no PyTorch bloat). Outputs `"No match found"` when an input is out of scope, verifies cited sections against matched files, and handles API timeouts/rate limits cleanly.
- **₹0 Free-Tier AI Waterfall:** Uses **Groq Free Tier** primary (`llama-3.3-70b-versatile` → `llama-3.1-8b-instant`) with automatic fallback to **Google Gemini AI Studio Free Tier** (`gemini-2.5-flash`).

---

## Step 1 — Get Your Free API Keys (₹0, No Credit Card Required)
1. **Groq API Key (Primary — Fast):**
   - Go to [https://console.groq.com/keys](https://console.groq.com/keys), sign in with Google/GitHub, click **Create API Key**, and copy the key (`gsk_...`).
2. **Google Gemini API Key (Automatic Backup):**
   - Go to [https://aistudio.google.com/apikey](https://aistudio.google.com/apikey), sign in with Google, click **Create API Key**, and copy the key (`AIza...`).
3. Create `backend/.env` by copying `backend/.env.example` and paste your keys:
   ```env
   GROQ_API_KEY=gsk_your_key_here
   GEMINI_API_KEY=AIza_your_key_here
   ```

---

## Step 2 — Run the App Locally (Windows)

### Option A: One-Click Run (FastAPI serves the pre-built React app)
Double-click **`run_app.bat`** (or run in PowerShell from the project root):
```powershell
.\run_app.bat
```
Then open **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

### Option B: Developer Mode (Two Terminals: FastAPI + Vite Hot Reload)
Terminal 1 (Backend):
```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --reload --port 8000
```
Terminal 2 (Frontend):
```powershell
cd frontend
npm run dev
```
Open **[http://localhost:5173](http://localhost:5173)**.

---

## Step 3 — Free Cloud Deployment (So the Student Needs Zero Setup)
Because this app has **no PyTorch**, the backend fits inside **Render's Free Tier (512 MB RAM)**:
1. **Backend on Render:** Connect this repo (Root: `.`, Build: `pip install -r backend/requirements.txt && python -m spacy download en_core_web_sm`, Start: `uvicorn main:app --app-dir backend --host 0.0.0.0 --port $PORT`). Add `GROQ_API_KEY` and `GEMINI_API_KEY` in Render Environment Variables.
2. **Frontend on Vercel / Netlify:** Deploy `frontend/` (`npm run build`, output `dist/`), and point `/api` rewrites (in `vercel.json`) to your Render backend URL.

*(Tip for live viva on Render Free Tier: open the website 1–2 minutes before presenting so the free server wakes from sleep.)*

