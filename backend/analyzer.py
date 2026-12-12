"""
Strict Markdown-Only RAG Analyzer with Zero-Cost Multi-Provider Waterfall:
  1. Groq (Primary - llama-3.3-70b-versatile)
  2. Groq Fast Fallback (llama-3.1-8b-instant)
  3. Google Gemini AI Studio (gemini-2.5-flash)

Includes strict timeout handling, JSON validation, and citation grounding verification.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional

import httpx

SYSTEM_PROMPT = """You are an expert Indian Criminal Law & Constitutional Sentencing Research Assistant.
You MUST follow these strict rules without exception:

1. STRICT MARKDOWN-ONLY GROUNDING:
   - Read ONLY the provided Markdown law documents below.
   - Do NOT invent, guess, or recall any BNS section, IPC section, or Constitutional Article that is NOT present in the provided Markdown documents.
   - If the user's statement is not a criminal/legal matter OR none of the provided Markdown law documents genuinely apply to the facts, you MUST return ONLY:
     {"match_found": false, "message": "No match found"}

2. DEEP ANALYSIS OF STATEMENT & CONDITIONS:
   - Carefully analyze both the anonymized incident statement AND the structured case conditions (intent/mens rea, weapon/means, injury/loss severity, victim vulnerability, group involvement, first-time vs repeat offender, property value, self-defence/provocation).
   - Distinguish closely related offences accurately (e.g., Theft vs Snatching vs Robbery vs Extortion; Hurt vs Grievous Hurt vs Hurt by Dangerous Weapon; Murder vs Culpable Homicide vs Death by Negligence; BNS General Exceptions like Private Defence or Accident).

3. CRIME INTENSITY & PRACTICAL PUNISHMENT:
   - Classify Crime Intensity strictly as one of: "Low", "Moderate", "High", or "Heinous".
   - State the exact statutory punishment range (imprisonment, fine, community service if eligible) quoted from the matched Markdown files, PLUS practical sentencing analysis (how aggravating/mitigating conditions, first-time offender status, bailability, and Supreme Court safeguards affect the likely real-world sentence).
   - FINE & COMPENSATION RULES (READ CAREFULLY):
     * Always extract `statutory_fine` if the matched section mentions a fine (quote the exact rupee cap if stated, e.g., "Up to Rs. 10,000", or state "Liable to fine — no fixed statutory cap; governed by BNS Section 8 (must not be excessive)" if no number is stated; use null only if no fine applies).
     * Populate `estimated_fine_or_compensation` ONLY WHEN REQUIRED: set a practical rupee estimate ONLY when the offence imposes a fine/compensation AND either (a) the statute has a concrete rupee cap/minimum, OR (b) the case involves quantifiable financial/property loss, sold/unreturned property, or medical expenses. Set `estimated_fine_or_compensation` to null when NOT required (e.g., pure community service upon property return, or life/death custodial sentences with no quantifiable monetary loss).
   - Cite relevant Indian Constitutional Articles (such as Article 21, 20, 22, 14) ONLY if they appear in the provided Markdown documents and meaningfully apply.

4. OUTPUT FORMAT:
   Return a valid JSON object matching this exact schema (no markdown code fences around JSON):
   {
     "match_found": true,
     "case_summary": "Concise neutral summary of the anonymized incident and legal elements (actus reus & mens rea).",
     "crime_intensity": {
       "level": "Low | Moderate | High | Heinous",
       "score_out_of_10": 1,
       "reasoning": "Clear explanation of why this intensity level applies based on harm, intent, weapon, and victim vulnerability."
     },
     "applicable_sections": [
       {
         "section_id": "Exact ID from matched Markdown e.g. BNS-303 or CONST-ART21",
         "provision_name": "e.g. BNS Section 303(2) — Theft",
         "legacy_ipc_equivalent": "e.g. IPC 379 (or N/A)",
         "why_it_applies": "How the facts and conditions satisfy the legal elements of this section.",
         "statutory_punishment": "Exact punishment from the Markdown file.",
         "procedural_status": "Cognizable / Non-Cognizable, Bailable / Non-Bailable, Triable By (if stated in Markdown, else 'Refer BNSS Schedule')"
       }
     ],
     "practical_punishment_analysis": {
       "recommended_sentence_range": "Practical likely punishment range in court considering conditions",
       "statutory_fine": "Exact fine/cap from the Markdown law file or BNS Section 8 rule, or null if no fine applies",
       "estimated_fine_or_compensation": "Practical estimated fine/compensation range in INR ONLY when required (concrete cap or quantifiable loss/medical harm), otherwise null",
       "aggravating_factors": ["List aggravating factors present"],
       "mitigating_factors": ["List mitigating factors present or 'None identified from input'"],
       "sentencing_and_constitutional_reasoning": "Detailed practical explanation balancing statutory limits, probation/community service eligibility, and constitutional/bail safeguards."
     },
     "missing_details_to_improve_accuracy": [
       "Specific factual details the user did not mention that could change the section or punishment (e.g. exact medical duration of pain/fracture, value of stolen property, prior convictions)."
     ]
   }
"""


def _build_user_prompt(
    anonymized_statement: str,
    conditions: Dict[str, Any],
    retrieved_docs: List[Dict[str, Any]],
) -> str:
    normalized_conditions = dict(conditions)
    if normalized_conditions.get("offender_history") == "unknown_history":
        normalized_conditions["offender_history"] = (
            "first_time (offender history unknown — apply first-time offender baseline)"
        )
    cond_lines = [
        f"- {k}: {v}"
        for k, v in normalized_conditions.items()
        if v not in (None, "", "unspecified", False)
    ]
    cond_block = "\n".join(cond_lines) if cond_lines else "- No extra condition flags provided."

    doc_blocks = []
    for item in retrieved_docs:
        doc = item["doc"]
        doc_blocks.append(
            f"=== FILE: {doc.rel_path} | ID: {doc.doc_id} ===\n{doc.llm_markdown}\n"
        )

    return (
        f"## ANONYMIZED INCIDENT STATEMENT\n{anonymized_statement}\n\n"
        f"## CASE CONDITIONS & CONTEXT\n{cond_block}\n\n"
        f"## MATCHED MARKDOWN LAW FILES (READ ONLY THESE)\n"
        + "\n".join(doc_blocks)
    )


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise


def _verify_citations(result: Dict[str, Any], retrieved_docs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Ensure every cited section corresponds to one of the retrieved Markdown files."""
    if not result.get("match_found", False):
        return {"match_found": False, "message": "No match found"}

    valid_ids = {item["doc"].doc_id.upper() for item in retrieved_docs}
    valid_nums = set()
    for item in retrieved_docs:
        m = re.search(r"(\d+[A-Z]?)", item["doc"].doc_id, flags=re.IGNORECASE)
        if m:
            valid_nums.add(m.group(1).upper())
        # Also allow subsections/cross-references explicitly mentioned inside retrieved markdown
        for sec_hit in re.findall(r"(?:Section|Article)\s+(\d+[A-Z]?)", item["doc"].raw_markdown, flags=re.IGNORECASE):
            valid_nums.add(sec_hit.upper())

    verified_sections = []
    for sec in result.get("applicable_sections", []):
        sec_id = str(sec.get("section_id", "")).upper()
        prov_name = str(sec.get("provision_name", "")).upper()
        num_match = re.search(r"(\d+[A-Z]?)", sec_id) or re.search(r"(\d+[A-Z]?)", prov_name)
        is_grounded = (sec_id in valid_ids) or (num_match and num_match.group(1).upper() in valid_nums)
        if is_grounded:
            verified_sections.append(sec)

    if not verified_sections:
        return {"match_found": False, "message": "No match found"}

    result["applicable_sections"] = verified_sections
    return result


async def _call_groq(
    model: str,
    api_key: str,
    user_prompt: str,
    timeout_sec: float,
) -> Dict[str, Any]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0.1,
        "max_tokens": 2400,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=timeout_sec) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return _extract_json_object(content)


async def _call_gemini(
    model: str,
    api_key: str,
    user_prompt: str,
    timeout_sec: float,
) -> Dict[str, Any]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
        },
    }
    async with httpx.AsyncClient(timeout=timeout_sec) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data["candidates"][0]["content"]["parts"][0]["text"]
        return _extract_json_object(content)


async def analyze_with_rag(
    anonymized_statement: str,
    conditions: Dict[str, Any],
    retrieved_docs: List[Dict[str, Any]],
    overrides: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Run strict RAG analysis across free LLM waterfall with clean error handling."""
    if not retrieved_docs:
        return {"ok": True, "analysis": {"match_found": False, "message": "No match found"}, "provider": "local-gate"}

    overrides = overrides or {}
    groq_key = (overrides.get("groq_key") or os.getenv("GROQ_API_KEY", "")).strip()
    gemini_key = (overrides.get("gemini_key") or os.getenv("GEMINI_API_KEY", "")).strip()
    groq_primary = (overrides.get("groq_model") or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")).strip()
    groq_fallback = os.getenv("GROQ_FALLBACK_MODEL", "qwen/qwen3.8-27b").strip()
    gemini_model = (overrides.get("gemini_model") or os.getenv("GEMINI_MODEL", "gemini-flash-latest")).strip()
    timeout_sec = float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))

    if not groq_key and not gemini_key:
        return {
            "ok": False,
            "error_type": "missing_api_keys",
            "user_message": (
                "No free API key is configured. Click the Settings button in the navbar to add "
                "your free Groq or Gemini API key (or add them to backend/.env)."
            ),
            "provider": None,
        }

    user_prompt = _build_user_prompt(anonymized_statement, conditions, retrieved_docs)
    attempts = []
    if groq_key:
        attempts.append(("groq-primary", lambda: _call_groq(groq_primary, groq_key, user_prompt, timeout_sec)))
        if groq_fallback and groq_fallback != groq_primary:
            attempts.append(("groq-fast-fallback", lambda: _call_groq(groq_fallback, groq_key, user_prompt, timeout_sec)))
    if gemini_key:
        attempts.append(("gemini-fallback", lambda: _call_gemini(gemini_model, gemini_key, user_prompt, timeout_sec)))

    errors: List[str] = []
    for provider_name, call_fn in attempts:
        try:
            raw_result = await call_fn()
            verified = _verify_citations(raw_result, retrieved_docs)
            return {"ok": True, "analysis": verified, "provider": provider_name}
        except httpx.TimeoutException:
            errors.append(f"{provider_name}: API request timed out after {int(timeout_sec)}s")
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 429:
                errors.append(f"{provider_name}: Free tier rate limit reached (429)")
            elif status in (401, 403):
                errors.append(f"{provider_name}: Invalid or unauthorized API key ({status})")
            else:
                errors.append(f"{provider_name}: Upstream HTTP error ({status})")
        except httpx.RequestError:
            errors.append(f"{provider_name}: Network connection failure")
        except (json.JSONDecodeError, KeyError, IndexError, ValueError):
            errors.append(f"{provider_name}: AI returned an unreadable format")

    return {
        "ok": False,
        "error_type": "api_unavailable",
        "user_message": (
            "All configured AI providers timed out or hit free-tier limits. "
            "Please wait a few seconds and retry—or update keys via the Settings button in the navbar."
        ),
        "details": errors,
        "provider": None,
    }


async def test_api_keys(overrides: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Quick connectivity check for Groq and Gemini keys (using header overrides or .env defaults)."""
    overrides = overrides or {}
    groq_key = (overrides.get("groq_key") or os.getenv("GROQ_API_KEY", "")).strip()
    gemini_key = (overrides.get("gemini_key") or os.getenv("GEMINI_API_KEY", "")).strip()
    groq_model = (overrides.get("groq_model") or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")).strip()
    gemini_model = (overrides.get("gemini_model") or os.getenv("GEMINI_MODEL", "gemini-flash-latest")).strip()

    report: Dict[str, Any] = {}
    async with httpx.AsyncClient(timeout=25.0) as client:
        if groq_key:
            try:
                r = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                    json={
                        "model": groq_model,
                        "messages": [{"role": "user", "content": "OK"}],
                        "max_tokens": 5,
                    },
                )
                report["groq"] = {
                    "ok": r.status_code == 200,
                    "status": r.status_code,
                    "model": groq_model,
                    "message": "Connected" if r.status_code == 200 else f"HTTP {r.status_code}",
                }
            except Exception as exc:
                err_txt = f"{type(exc).__name__}: {exc}".strip(": ")
                report["groq"] = {"ok": False, "model": groq_model, "message": err_txt[:120]}
        else:
            report["groq"] = {"ok": False, "model": groq_model, "message": "No key provided"}

        if gemini_key:
            try:
                r2 = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent?key={gemini_key}",
                    json={
                        "contents": [{"role": "user", "parts": [{"text": "OK"}]}],
                        "generationConfig": {"maxOutputTokens": 64},
                    },
                )
                report["gemini"] = {
                    "ok": r2.status_code == 200,
                    "status": r2.status_code,
                    "model": gemini_model,
                    "message": "Connected" if r2.status_code == 200 else f"HTTP {r2.status_code}",
                }
            except Exception as exc:
                err_txt = f"{type(exc).__name__}: {exc}".strip(": ")
                report["gemini"] = {"ok": False, "model": gemini_model, "message": err_txt[:120]}
        else:
            report["gemini"] = {"ok": False, "model": gemini_model, "message": "No key provided"}

    return report

