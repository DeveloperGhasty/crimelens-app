@echo off
title NyayaScope - Indian Criminal Law & Punishment Analyzer
echo ============================================================
echo   NyayaScope (Stateless RAG over BNS 2023 & Constitution)
echo ============================================================
echo.

if not exist "backend\.env" (
    echo [Notice] backend\.env not found. Copying from .env.example...
    copy "backend\.env.example" "backend\.env" >nul
    echo Please add your free GROQ_API_KEY or GEMINI_API_KEY in backend\.env
    echo.
)

if not exist "backend\.venv\Scripts\python.exe" (
    echo [Setup] Creating Python virtual environment...
    python -m venv backend\.venv
    backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
    backend\.venv\Scripts\python.exe -m spacy download en_core_web_sm
)

echo Starting server at http://127.0.0.1:8000 ...
start "" http://127.0.0.1:8000
backend\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000
pause

