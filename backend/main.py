"""
Stateless FastAPI Backend for Indian Crime & Punishment Legal Research Analyzer.
- Zero login, zero database, zero request history persisted.
- Runs local PII anonymization + local Markdown RAG + free Groq/Gemini waterfall.
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from analyzer import analyze_with_rag, test_api_keys
from anonymizer import anonymize_text
from retriever import LawRetriever

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
LAWS_DIR = PROJECT_ROOT / "laws"
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"

load_dotenv(BACKEND_DIR / ".env")

_RETRIEVER: Optional[LawRetriever] = None


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _RETRIEVER
    _RETRIEVER = LawRetriever(LAWS_DIR)
    yield
    _RETRIEVER = None


app = FastAPI(
    title="NyayaScope — Indian Criminal Law & Sentencing Research Assistant",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


class CaseConditions(BaseModel):
    intent: str = "unspecified"
    weapon_used: str = "none"
    injury_severity: str = "none"
    victim_category: str = "adult_civilian"
    offender_history: str = "first_time"
    property_value: str = "not_applicable"
    group_size: str = "individual"
    additional_context: str = Field(default="", max_length=600)


class AnalyzeRequest(BaseModel):
    statement: str = Field(..., min_length=3, max_length=4000)
    conditions: CaseConditions = Field(default_factory=CaseConditions)


DEMO_SAMPLES = [
    {
        "id": "petty_theft",
        "label": "Petty First-Time Theft (Community Service Eligible)",
        "statement": (
            "Rahul Verma took a mobile phone worth Rs. 4,200 from Suresh Patel's shop counter in Pune "
            "when nobody was watching. It was his first offence and he returned the phone after being caught."
        ),
        "conditions": {
            "intent": "intentional_premeditated",
            "weapon_used": "none",
            "injury_severity": "none",
            "victim_category": "adult_civilian",
            "offender_history": "first_time",
            "property_value": "under_5000",
            "group_size": "individual",
            "additional_context": "Property fully recovered/restored; offender cooperated.",
        },
    },
    {
        "id": "grievous_weapon",
        "label": "Assault with Iron Rod Causing Fracture (High Intensity)",
        "statement": (
            "During a property dispute in Lucknow, Vikram Singh attacked Ramesh Kumar with an iron rod, "
            "causing a fractured arm and severe head injury requiring 25 days of hospitalization."
        ),
        "conditions": {
            "intent": "intentional_premeditated",
            "weapon_used": "blunt_rod",
            "injury_severity": "grievous_injury",
            "victim_category": "adult_civilian",
            "offender_history": "first_time",
            "property_value": "not_applicable",
            "group_size": "individual",
            "additional_context": "Medical report confirms bone fracture and 25 days severe pain.",
        },
    },
    {
        "id": "hit_and_run",
        "label": "Rash Driving & Hit-and-Run Causing Death",
        "statement": (
            "Late at night near Delhi, Amit Sharma was overspeeding in his car, hit a pedestrian crossing "
            "the road causing fatal injuries, and drove away without informing the police or helping the victim."
        ),
        "conditions": {
            "intent": "rash_negligent",
            "weapon_used": "none",
            "injury_severity": "death",
            "victim_category": "adult_civilian",
            "offender_history": "first_time",
            "property_value": "not_applicable",
            "group_size": "individual",
            "additional_context": "Accused fled the accident scene without reporting.",
        },
    },
    {
        "id": "upi_scam",
        "label": "Online UPI Bank Impersonation Scam (₹18,500)",
        "statement": (
            "An unknown caller pretended to be a bank manager in Bengaluru and tricked Meena Nair "
            "into sharing an OTP, transferring Rs. 18,500 from her bank account via UPI without consent."
        ),
        "conditions": {
            "intent": "intentional_premeditated",
            "weapon_used": "digital_document",
            "injury_severity": "none",
            "victim_category": "adult_civilian",
            "offender_history": "unknown_history",
            "property_value": "5000_to_1lakh",
            "group_size": "individual",
            "additional_context": "Money was transferred fraudulently through impersonation.",
        },
    },
]


@app.get("/api/health")
def health():
    doc_count = len(_RETRIEVER.docs) if _RETRIEVER else 0
    return {
        "status": "ok",
        "stateless": True,
        "law_files_loaded": doc_count,
        "groq_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY", "").strip()),
    }


@app.get("/api/samples")
def samples():
    return {"samples": DEMO_SAMPLES}


def _extract_overrides(request: Request) -> Dict[str, str]:
    return {
        "groq_key": request.headers.get("X-Groq-Key", "").strip(),
        "gemini_key": request.headers.get("X-Gemini-Key", "").strip(),
        "groq_model": request.headers.get("X-Groq-Model", "").strip(),
        "gemini_model": request.headers.get("X-Gemini-Model", "").strip(),
    }


@app.post("/api/test-keys")
async def test_keys(request: Request) -> Dict[str, Any]:
    overrides = _extract_overrides(request)
    report = await test_api_keys(overrides)
    return {"ok": True, "results": report}


@app.post("/api/analyze")
async def analyze_case(payload: AnalyzeRequest, request: Request) -> Dict[str, Any]:
    # 1. Pre-process & anonymize statement and extra context in memory
    stmt_anon = anonymize_text(payload.statement.strip())
    cond_dict = payload.conditions.model_dump()
    extra_anon = anonymize_text(cond_dict.get("additional_context", ""))
    cond_dict["additional_context"] = extra_anon.anonymized_text

    # 2. Strict local Markdown retrieval
    retriever = _RETRIEVER or LawRetriever(LAWS_DIR)
    retrieved = retriever.retrieve(
        statement=stmt_anon.anonymized_text + " " + extra_anon.anonymized_text,
        conditions=cond_dict,
        top_k=5,
    )

    matched_sources: List[Dict[str, Any]] = [
        {
            "doc_id": item["doc"].doc_id,
            "rel_path": item["doc"].rel_path,
            "category": item["doc"].category,
            "title": item["doc"].title,
            "section": item["doc"].section,
            "ipc_equivalent": item["doc"].ipc_equivalent,
            "score": item["score"],
            "markdown": item["doc"].raw_markdown,
        }
        for item in retrieved
    ]

    # 3. Strict RAG Analysis (Groq -> Gemini waterfall, clean error handling)
    llm_out = await analyze_with_rag(
        anonymized_statement=stmt_anon.anonymized_text,
        conditions=cond_dict,
        retrieved_docs=retrieved,
        overrides=_extract_overrides(request),
    )

    return {
        "stateless": True,
        "anonymization": {
            "anonymized_statement": stmt_anon.anonymized_text,
            "redactions_count": stmt_anon.redactions_count + extra_anon.redactions_count,
            "redaction_summary": stmt_anon.redaction_summary + extra_anon.redaction_summary,
            "engine": stmt_anon.engine_used,
        },
        "matched_sources": matched_sources,
        **llm_out,
    }


# Serve pre-built React app if available (allows 1-command local demo without Node.js running)
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        target = FRONTEND_DIST / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))

