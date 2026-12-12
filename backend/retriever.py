"""
Lightweight Hybrid Markdown Retriever (BM25 + TF-IDF Cosine Similarity).
Runs 100% locally in memory with zero PyTorch / GPU / external vector DB dependencies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import yaml
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


def _parse_frontmatter(raw: str) -> tuple[Dict[str, Any], str]:
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            try:
                meta = yaml.safe_load(parts[1]) or {}
                return meta, parts[2].strip()
            except yaml.YAMLError:
                pass
    return {}, raw.strip()


def _compact_for_llm(raw_md: str, max_chars: int = 2300) -> str:
    """Keep YAML metadata, statutory subsections/provisos, and punishment summary compact for free TPM limits."""
    if len(raw_md) <= max_chars:
        return raw_md
    # Keep statutory text & punishment section while trimming long lists of illustrations if needed
    lines = raw_md.splitlines()
    kept = []
    in_illustrations = False
    for line in lines:
        if "**Illustrations.**" in line or "**Illustration.**" in line:
            in_illustrations = True
            continue
        if in_illustrations:
            if line.startswith("- **(") or line.startswith("## "):
                in_illustrations = False
            else:
                continue
        kept.append(line)
    compact = "\n".join(kept)
    if len(compact) <= max_chars:
        return compact
    return compact[:max_chars] + "\n...[truncated for brevity; see full Markdown file in sources]"


@dataclass
class LawDoc:
    doc_id: str
    rel_path: str
    category: str  # bns | constitution | precedents
    title: str
    act: str
    section: str
    ipc_equivalent: str
    punishment_summary: str
    keywords: List[str]
    raw_markdown: str
    llm_markdown: str
    searchable_text: str


class LawRetriever:
    def __init__(self, laws_dir: Path):
        self.laws_dir = laws_dir
        self.docs: List[LawDoc] = []
        self.sentencing_framework_doc: Optional[LawDoc] = None
        self._bm25: Optional[BM25Okapi] = None
        self._vectorizer: Optional[TfidfVectorizer] = None
        self._tfidf_matrix = None
        self._load_corpus()

    def _load_corpus(self) -> None:
        md_files = sorted(self.laws_dir.rglob("*.md"))
        corpus_tokens: List[List[str]] = []
        corpus_texts: List[str] = []

        for path in md_files:
            raw = path.read_text(encoding="utf-8")
            meta, body = _parse_frontmatter(raw)
            rel_path = path.relative_to(self.laws_dir).as_posix()
            category = rel_path.split("/")[0] if "/" in rel_path else "general"

            doc_id = str(meta.get("id", path.stem))
            title = str(meta.get("title", path.stem))
            act = str(meta.get("act", ""))
            section = str(meta.get("section", ""))
            ipc_eq = str(meta.get("ipc_equivalent", ""))
            punishment = str(meta.get("punishment_summary", ""))
            kw_raw = meta.get("keywords", [])
            keywords = [str(k) for k in kw_raw] if isinstance(kw_raw, list) else []

            # Weight title, section, IPC mapping, and lay keywords higher for accurate recall
            weighted_text = " ".join([
                (title + " ") * 3,
                (" ".join(keywords) + " ") * 3,
                (section + " ") * 2,
                (ipc_eq + " ") * 2,
                punishment,
                body,
            ])

            doc = LawDoc(
                doc_id=doc_id,
                rel_path=rel_path,
                category=category,
                title=title,
                act=act,
                section=section,
                ipc_equivalent=ipc_eq,
                punishment_summary=punishment,
                keywords=keywords,
                raw_markdown=raw,
                llm_markdown=_compact_for_llm(raw),
                searchable_text=weighted_text,
            )

            if doc_id == "SENTENCING-FRAMEWORK":
                self.sentencing_framework_doc = doc
                continue

            self.docs.append(doc)
            corpus_tokens.append(_tokenize(weighted_text))
            corpus_texts.append(weighted_text)

        if self.docs:
            self._bm25 = BM25Okapi(corpus_tokens)
            self._vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                stop_words="english",
                max_features=25000,
                sublinear_tf=True,
            )
            self._tfidf_matrix = self._vectorizer.fit_transform(corpus_texts)

    def _normalize_lay_phrases(self, text: str) -> str:
        """Map everyday conversational phrasing to statutory legal terms without inflating non-crime inputs."""
        low = text.lower()
        boosts: List[str] = []

        if re.search(r"\b(took|taken|taking|steal|stole|stolen)\b.{0,40}\b(without asking|without permission|without consent|behind my back|missing|laptop|phone|mobile|bike|wallet|watch|cash|money|bag|gold|jewellery)\b", low):
            boosts.append("theft stolen movable property without consent dishonest taking")
        if re.search(r"\b(room|hostel|flat|apartment|house|home|pg|office)\b", low) and re.search(r"\b(took|stole|stolen|entered|came in|missing|broke)\b", low):
            boosts.append("theft in dwelling house criminal trespass")
        if re.search(r"\b(sold it|already sold|refused to return|did not return|didn't return|not returning|kept my|spent my)\b", low):
            boosts.append("dishonest misappropriation of property criminal breach of trust")
        if re.search(r"\b(slap|slapped|punch|punched|kick|kicked|beat|beating|hit me|hit him|hit her|assaulted)\b", low):
            boosts.append("voluntarily causing hurt assault bodily pain")
        if re.search(r"\b(scam|scammed|duped|cheated|fraud|fake|upi|otp|did not pay|didn't pay)\b", low):
            boosts.append("cheating dishonestly inducing fraud")
        if re.search(r"\b(threat|threaten|threatened|blackmail|blackmailing|leak photos|kill me|kill him|kill her)\b", low):
            boosts.append("criminal intimidation threat injury")
        if re.search(r"\b(broke|broken|smashed|scratched|damaged|vandalized|set fire|burnt)\b", low):
            boosts.append("mischief property damage")
        if re.search(r"\b(stalk|stalking|followed me|following me|unwanted messages|harass|harassing)\b", low):
            boosts.append("stalking sexual harassment modesty")

        return " ".join(boosts)

    def _expand_query(self, query: str, conditions: Dict[str, Any]) -> str:
        lay_boost = self._normalize_lay_phrases(query)
        expansions: List[str] = [query]
        if lay_boost:
            expansions.append(lay_boost)
        intent = str(conditions.get("intent", "")).lower()
        weapon = str(conditions.get("weapon_used", "")).lower()
        injury = str(conditions.get("injury_severity", "")).lower()
        victim = str(conditions.get("victim_category", "")).lower()
        history = str(conditions.get("offender_history", "")).lower()
        prop_val = str(conditions.get("property_value", "")).lower()
        group_size = str(conditions.get("group_size", "")).lower()

        if intent == "intentional_premeditated":
            expansions.append("intention premeditated conspiracy murder grievous hurt")
        elif intent == "sudden_provocation":
            expansions.append("sudden fight grave and sudden provocation culpable homicide")
        elif intent == "rash_negligent":
            expansions.append("rash or negligent act rash driving accident endangering life")
        elif intent == "self_defence":
            expansions.append("right of private defence self defence protection body property")

        if weapon in ("knife_sharp", "firearm", "blunt_rod", "acid_corrosive", "poison_fire"):
            expansions.append("dangerous weapons or means stabbing cutting shooting fire acid corrosive poison")
        if weapon == "acid_corrosive":
            expansions.append("acid attack corrosive substance burns disfigurement")

        if injury == "death":
            expansions.append("death murder culpable homicide homicide fatal")
        elif injury == "grievous_injury":
            expansions.append("grievous hurt fracture broken bone permanent disfigurement 20 days")
        elif injury == "minor_injury":
            expansions.append("voluntarily causing hurt bodily pain assault")

        if victim == "minor":
            expansions.append("child minor under 18 kidnapping sexual offence")
        elif victim == "woman":
            expansions.append("woman modesty sexual harassment stalking dowry cruelty")
        elif victim == "public_servant":
            expansions.append("public servant police officer duty assault obstruct")

        if group_size == "five_or_more":
            expansions.append("five or more persons mob lynching unlawful assembly rioting dacoity")
        if prop_val == "under_5000" and history in ("first_time", "unknown_history"):
            expansions.append("less than five thousand rupees first time community service petty theft")

        return " ".join(expansions)

    def retrieve(
        self,
        statement: str,
        conditions: Optional[Dict[str, Any]] = None,
        top_k: int = 5,
    ) -> List[Dict[str, Any]]:
        if not self.docs or not self._bm25 or not self._vectorizer:
            return []

        conditions = conditions or {}
        raw_tokens = _tokenize(statement)
        if len(raw_tokens) < 2:
            return []

        expanded_query = self._expand_query(statement, conditions)
        q_tokens = _tokenize(expanded_query)

        # 1. BM25 scores (normalized)
        bm25_raw = np.array(self._bm25.get_scores(q_tokens), dtype=float)
        bm25_max = float(bm25_raw.max()) if bm25_raw.size else 0.0
        bm25_norm = bm25_raw / bm25_max if bm25_max > 0 else bm25_raw

        # 2. TF-IDF cosine similarity
        q_vec = self._vectorizer.transform([expanded_query])
        tfidf_scores = cosine_similarity(q_vec, self._tfidf_matrix).flatten()
        tfidf_max = float(tfidf_scores.max()) if tfidf_scores.size else 0.0

        # Strict Relevance Gate: reject completely unrelated inputs (e.g. recipes, weather, gibberish)
        has_crime_condition = (
            str(conditions.get("weapon_used", "none")) != "none"
            or str(conditions.get("injury_severity", "none")) != "none"
            or str(conditions.get("property_value", "not_applicable")) != "not_applicable"
        )
        passes_gate = (
            tfidf_max >= 0.07
            or (tfidf_max >= 0.045 and bm25_max >= 24.0)
            or (tfidf_max >= 0.045 and has_crime_condition)
        )
        if not passes_gate:
            return []

        # Combine TF-IDF (60%) + normalized BM25 scaled by TF-IDF strength (40%)
        combined = 0.60 * tfidf_scores + 0.40 * (bm25_norm * tfidf_max)
        for idx, doc in enumerate(self.docs):
            if doc.category == "bns" and combined[idx] > 0:
                combined[idx] *= 1.12

        ranked_indices = np.argsort(combined)[::-1]

        results: List[Dict[str, Any]] = []
        seen_ids = set()
        for idx in ranked_indices:
            score = float(combined[idx])
            if score < 0.045:
                continue
            doc = self.docs[idx]
            if doc.doc_id in seen_ids:
                continue
            seen_ids.add(doc.doc_id)
            results.append({"doc": doc, "score": round(score, 4)})
            if len(results) >= top_k:
                break

        # Ensure at least 1 constitutional safeguard or precedent context is available if relevant BNS matched
        if results and self.sentencing_framework_doc is not None:
            results.append({"doc": self.sentencing_framework_doc, "score": 0.99})

        return results
