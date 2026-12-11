"""
Stateless PII Auto-Anonymizer (spaCy NER + Indian-context Regex).
Masks accidental names, locations, phone numbers, Aadhaar, PAN, and emails
into Person_A, Person_B, Location_A, etc. in memory before any data reaches an LLM.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

try:
    import spacy
    _SPACY_AVAILABLE = True
except ImportError:
    spacy = None
    _SPACY_AVAILABLE = False

_NLP_MODEL = None

_NON_NAME_ALLOWLIST = {
    "bns", "ipc", "crpc", "bnss", "bsa", "fir", "police", "court", "magistrate",
    "judge", "high", "supreme", "india", "indian", "constitution", "article",
    "section", "act", "state", "government", "bank", "upi", "atm", "cctv",
    "hospital", "doctor", "accused", "victim", "complainant", "witness",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december",
}

_INDIAN_CITIES_AND_STATES = [
    "delhi", "new delhi", "mumbai", "bombay", "bengaluru", "bangalore", "chennai",
    "madras", "kolkata", "calcutta", "hyderabad", "pune", "ahmedabad", "jaipur",
    "lucknow", "kanpur", "nagpur", "indore", "bhopal", "patna", "vadodara",
    "ludhiana", "agra", "nashik", "faridabad", "meerut", "rajkot", "varanasi",
    "srinagar", "amritsar", "allahabad", "prayagraj", "ranchi", "coimbatore",
    "kochi", "cochin", "thiruvananthapuram", "guwahati", "chandigarh", "noida",
    "gurgaon", "gurugram", "ghaziabad", "surat", "visakhapatnam", "vijayawada",
    "madurai", "mysuru", "mysore", "mangalore", "jodhpur", "udaipur", "raipur",
    "maharashtra", "karnataka", "tamil nadu", "uttar pradesh", "bihar", "gujarat",
    "rajasthan", "west bengal", "kerala", "punjab", "haryana", "telangana",
    "andhra pradesh", "madhya pradesh", "odisha", "assam", "jharkhand",
]

# High-frequency Indian surnames to catch two-word Indian names spaCy en_core_web_sm often misses
_INDIAN_SURNAMES = [
    "sharma", "verma", "kumar", "kumari", "singh", "patel", "gupta", "joshi",
    "mehta", "nair", "iyer", "iyengar", "rao", "reddy", "khan", "ansari",
    "shaikh", "sheikh", "pathan", "das", "roy", "bose", "sen", "kapoor",
    "malhotra", "tiwari", "mishra", "yadav", "chauhan", "jadeja", "deshmukh",
    "kulkarni", "pawar", "shinde", "banerjee", "chatterjee", "mukherjee",
    "kaur", "gill", "sandhu", "dhillon", "bhat", "bhatt", "pandey", "dubey",
    "agarwal", "aggarwal", "bansal", "jain", "choudhary", "chaudhary", "thakur",
    "rathore", "saxena", "srivastava", "menon", "pillai", "krishnan", "shukla",
    "kashyap", "sawant", "patil", "chavan", "more", "naik", "hegde", "shetty",
]

_INDIAN_FIRST_NAMES = [
    "amit", "rahul", "suresh", "ramesh", "vikram", "rajesh", "priya", "ananya",
    "aarav", "rohan", "sneha", "neha", "pooja", "deepak", "manoj", "sanjay",
    "vijay", "ajay", "arun", "varun", "karan", "arjun", "nikhil", "ankit",
    "sachin", "nitin", "vinod", "ashok", "sunil", "anil", "mahesh", "ganesh",
    "kiran", "divya", "kavita", "sunita", "anita", "rekha", "geeta", "meena",
    "imran", "salman", "farhan", "ayesha", "fatima", "harpreet", "gurpreet",
]

_SURNAME_FULLNAME_RE = re.compile(
    r"\b([A-Z][a-z]{1,20}\s+(?:" + "|".join(_INDIAN_SURNAMES) + r"))\b",
    flags=re.IGNORECASE,
)

_FIRST_NAME_RE = re.compile(
    r"\b(" + "|".join(_INDIAN_FIRST_NAMES) + r")\b",
    flags=re.IGNORECASE,
)

_HONORIFIC_NAME_RE = re.compile(
    r"\b(?:Mr\.?|Mrs\.?|Ms\.?|Miss|Dr\.?|Shri|Smt\.?|Kumari|Adv\.?|Inspector|SI|ASI|Constable)\s+"
    r"([A-Za-z]{2,}(?:\s+[A-Za-z]{2,}){0,2})"
)

_CONTEXT_NAME_RE = re.compile(
    r"\b(?:named|called|accused|victim|complainant|friend|neighbor|neighbour|colleague|driver|servant)\s+"
    r"([A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,}){0,1})"
)

_PHONE_RE = re.compile(r"(?:\+91[\-\s]?)?[6-9]\d{9}\b")
_AADHAAR_RE = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")
_PAN_RE = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")


@dataclass
class AnonymizationResult:
    anonymized_text: str
    redactions_count: int
    redaction_summary: List[str]
    engine_used: str


def _get_nlp():
    global _NLP_MODEL
    if _NLP_MODEL is not None:
        return _NLP_MODEL
    if not _SPACY_AVAILABLE:
        return None
    try:
        _NLP_MODEL = spacy.load("en_core_web_sm")
    except Exception:
        _NLP_MODEL = False
    return _NLP_MODEL


def _label_for_index(prefix: str, idx: int) -> str:
    letter = chr(ord("A") + (idx % 26))
    suffix = "" if idx < 26 else str(idx // 26)
    return f"{prefix}_{letter}{suffix}"


def anonymize_text(text: str) -> AnonymizationResult:
    """Anonymize PII from user text purely in memory."""
    if not text or not text.strip():
        return AnonymizationResult(
            anonymized_text=text,
            redactions_count=0,
            redaction_summary=[],
            engine_used="none",
        )

    person_map: Dict[str, str] = {}
    location_map: Dict[str, str] = {}
    summary: List[str] = []
    redactions = 0

    def get_person_token(raw: str) -> str:
        nonlocal redactions
        cleaned = re.sub(r"['’]s$", "", raw.strip())
        key = " ".join(cleaned.lower().split())
        if key not in person_map:
            token = _label_for_index("Person", len(person_map))
            person_map[key] = token
            summary.append(f"Name -> {token}")
        redactions += 1
        return person_map[key]

    def get_location_token(raw: str) -> str:
        nonlocal redactions
        cleaned = re.sub(r"['’]s$", "", raw.strip())
        key = " ".join(cleaned.lower().split())
        if key not in location_map:
            token = _label_for_index("Location", len(location_map))
            location_map[key] = token
            summary.append(f"Location -> {token}")
        redactions += 1
        return location_map[key]

    working = text

    # 1. Structured PII (Email, Aadhaar, PAN, Phone)
    def _sub_structured(pattern: re.Pattern, tag: str, label: str, s: str) -> str:
        nonlocal redactions
        matches = list(pattern.finditer(s))
        if matches:
            redactions += len(matches)
            summary.append(f"{label} ({len(matches)}) -> {tag}")
            s = pattern.sub(tag, s)
        return s

    working = _sub_structured(_EMAIL_RE, "[EMAIL_REDACTED]", "Email", working)
    working = _sub_structured(_AADHAAR_RE, "[AADHAAR_REDACTED]", "Aadhaar", working)
    working = _sub_structured(_PAN_RE, "[PAN_REDACTED]", "PAN", working)
    working = _sub_structured(_PHONE_RE, "[PHONE_REDACTED]", "Phone", working)

    # 2. Honorifics first (handles "Mr. Rajesh Sharma" cleanly as one entity)
    def _already_masked(s: str) -> bool:
        low = s.lower()
        return "person" in low and ("_" in low) or "location_" in low or "redacted" in low

    def _replace_honorific(m: re.Match) -> str:
        candidate = m.group(1).strip()
        full_slice = working[m.start() : m.end() + 4]
        if _already_masked(full_slice) or candidate.lower() in _NON_NAME_ALLOWLIST:
            return m.group(0)
        return get_person_token(candidate)

    working = _HONORIFIC_NAME_RE.sub(_replace_honorific, working)

    # 3. spaCy NER (PERSON, GPE, LOC) - assign tokens left-to-right, replace right-to-left
    nlp = _get_nlp()
    engine_used = "regex-only"
    if nlp and nlp is not False:
        engine_used = "spaCy (en_core_web_sm) + regex"
        doc = nlp(working)
        spans: List[Tuple[int, int, str, str]] = []
        for ent in doc.ents:
            ent_raw = ent.text.strip()
            ent_base = re.sub(r"['’]s$", "", ent_raw)
            if not ent_base or ent_base.lower() in _NON_NAME_ALLOWLIST or _already_masked(ent_base):
                continue
            if ent.label_ == "PERSON":
                end_pos = ent.start_char + len(ent_base)
                spans.append((ent.start_char, end_pos, "PERSON", ent_base))
            elif ent.label_ in ("GPE", "LOC"):
                end_pos = ent.start_char + len(ent_base)
                spans.append((ent.start_char, end_pos, "LOC", ent_base))

        # Pre-register left-to-right so Person_A appears before Person_B
        resolved_spans = []
        for start, end, kind, raw_val in sorted(spans, key=lambda x: x[0]):
            rep = get_person_token(raw_val) if kind == "PERSON" else get_location_token(raw_val)
            resolved_spans.append((start, end, rep))

        for start, end, rep in sorted(resolved_spans, key=lambda x: x[0], reverse=True):
            working = working[:start] + rep + working[end:]

    # 4. Indian-context Regex Catch-All (Indian surname pairs, common first names, cities)
    def _replace_surname_pair(m: re.Match) -> str:
        candidate = m.group(1).strip()
        first_word = candidate.split()[0].lower()
        if _already_masked(working[m.start() : m.end() + 4]) or first_word in _NON_NAME_ALLOWLIST:
            return m.group(0)
        return get_person_token(candidate)

    working = _SURNAME_FULLNAME_RE.sub(_replace_surname_pair, working)

    def _replace_context_name(m: re.Match) -> str:
        candidate = m.group(1).strip()
        if _already_masked(working[m.start(1) : m.end(1) + 4]) or candidate.lower() in _NON_NAME_ALLOWLIST:
            return m.group(0)
        prefix = m.group(0)[: m.start(1) - m.start(0)]
        return prefix + get_person_token(candidate)

    working = _CONTEXT_NAME_RE.sub(_replace_context_name, working)

    working = _FIRST_NAME_RE.sub(
        lambda m: m.group(0) if _already_masked(working[m.start() : m.end() + 4]) else get_person_token(m.group(1)),
        working,
    )

    city_pattern = re.compile(
        r"\b(" + "|".join(re.escape(c) for c in sorted(_INDIAN_CITIES_AND_STATES, key=len, reverse=True)) + r")\b",
        flags=re.IGNORECASE,
    )
    working = city_pattern.sub(lambda m: get_location_token(m.group(1)), working)

    return AnonymizationResult(
        anonymized_text=working,
        redactions_count=redactions,
        redaction_summary=summary,
        engine_used=engine_used,
    )
