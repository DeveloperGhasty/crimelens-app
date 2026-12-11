"""
Builds the local Markdown (.md) Indian Law Corpus inside ../laws/
Reuses:
1. raivivek/open-bns (official Gazette-parsed BNS 2023 JSON, all 358 sections)
2. Shashankcodelover/NyayaNode (BNS-IPC mapping, cognizable/bailable/triable metadata, SC precedents)
3. Darkstrike03/LawGuide (Indian Constitution Markdown articles)
"""

import json
import os
import re
from pathlib import Path

SCRATCH_REPOS = Path(
    r"C:\Users\Admin\.gemini\antigravity\brain\3c0f1184-2727-4a6c-bf85-a077ef1e99c4\scratch\repos"
)
BNS_JSON_PATH = SCRATCH_REPOS / "open-bns" / "open-bns-main" / "data" / "bns.json"
NYAYA_STATUTES_PATH = SCRATCH_REPOS / "NyayaNode" / "NyayaNode-main" / "data" / "statutes_bns.json"
NYAYA_PRECEDENTS_PATH = SCRATCH_REPOS / "NyayaNode" / "NyayaNode-main" / "data" / "landmark_precedents.json"
LAWGUIDE_CONST_DIR = SCRATCH_REPOS / "LawGuide" / "LawGuide-main" / "laws" / "india" / "constitution"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
LAWS_DIR = PROJECT_ROOT / "laws"

# High-value IPC-to-BNS mappings & lay-language keywords so ordinary descriptions match accurate sections
ENRICHMENT_MAP = {
    "4": {"ipc": "IPC 53", "keywords": ["punishments", "death penalty", "life imprisonment", "community service", "forfeiture", "fine"]},
    "14": {"ipc": "IPC 76", "keywords": ["mistake of fact", "good faith", "bound by law", "defence", "exception"]},
    "18": {"ipc": "IPC 80", "keywords": ["accident", "misfortune", "unintentional", "lawful act", "without criminal intention"]},
    "20": {"ipc": "IPC 82", "keywords": ["child under 7", "minor", "age of criminal responsibility", "doli incapax"]},
    "22": {"ipc": "IPC 84", "keywords": ["unsound mind", "insanity", "mental illness", "incapable of knowing nature of act"]},
    "23": {"ipc": "IPC 85", "keywords": ["involuntary intoxication", "drugged", "spiked drink", "without knowledge"]},
    "34": {"ipc": "IPC 96", "keywords": ["self defence", "private defence", "right of private defence", "protecting self"]},
    "38": {"ipc": "IPC 100", "keywords": ["right of private defence of body causing death", "self defence lethal force", "rape", "grievous hurt"]},
    "45": {"ipc": "IPC 107", "keywords": ["abetment", "instigate", "conspire", "aid", "encourage crime"]},
    "61": {"ipc": "IPC 120A / 120B", "keywords": ["criminal conspiracy", "planned together", "group plot", "agreement to commit crime"]},
    "62": {"ipc": "IPC 511", "keywords": ["attempt to commit offence", "failed attempt", "tried to commit"]},
    "63": {"ipc": "IPC 375", "keywords": ["rape", "sexual assault", "without consent", "sexual violence", "non-consensual"]},
    "64": {"ipc": "IPC 376", "keywords": ["punishment for rape", "sexual assault punishment", "custodial rape", "minimum 10 years"]},
    "65": {"ipc": "IPC 376(3) / 376AB", "keywords": ["rape of minor", "under 16", "under 12", "child sexual assault"]},
    "69": {"ipc": "New in BNS", "keywords": ["sexual intercourse by deceitful means", "false promise of marriage", "fraudulent consent"]},
    "70": {"ipc": "IPC 376D / 376DA / 376DB", "keywords": ["gang rape", "multiple accused sexual assault", "minor gang rape"]},
    "74": {"ipc": "IPC 354", "keywords": ["outraging modesty", "molestation", "groping", "inappropriate touching", "woman assault"]},
    "75": {"ipc": "IPC 354A", "keywords": ["sexual harassment", "unwelcome physical contact", "sexually coloured remarks", "demanding sexual favours"]},
    "77": {"ipc": "IPC 354C", "keywords": ["voyeurism", "private images", "hidden camera", "recording woman privately", "leaking private photos"]},
    "78": {"ipc": "IPC 354D", "keywords": ["stalking", "following woman", "cyber stalking", "monitoring online", "repeated unwanted contact", "harassing messages"]},
    "79": {"ipc": "IPC 509", "keywords": ["insulting modesty", "obscene gesture", "catcalling", "eve teasing", "vulgar words"]},
    "80": {"ipc": "IPC 304B", "keywords": ["dowry death", "bride burning", "suicide within 7 years of marriage", "dowry harassment death"]},
    "85": {"ipc": "IPC 498A", "keywords": ["cruelty by husband or relatives", "domestic violence", "dowry torture", "mental harassment wife"]},
    "100": {"ipc": "IPC 299", "keywords": ["culpable homicide", "causing death", "knowledge likely to cause death"]},
    "101": {"ipc": "IPC 300", "keywords": ["murder definition", "intention to kill", "premeditated killing", "exceptions grave and sudden provocation"]},
    "103": {"ipc": "IPC 302", "keywords": ["murder punishment", "kill", "stab", "shoot", "fatal attack", "mob lynching", "death penalty", "life imprisonment"]},
    "105": {"ipc": "IPC 304", "keywords": ["culpable homicide not amounting to murder", "sudden fight death", "provocation death", "unintentional killing with knowledge"]},
    "106": {"ipc": "IPC 304A", "keywords": ["death by negligence", "rash driving fatal", "car accident death", "hit and run", "medical negligence", "escape without reporting"]},
    "108": {"ipc": "IPC 306", "keywords": ["abetment of suicide", "instigated suicide", "drove to suicide", "harassment causing suicide"]},
    "109": {"ipc": "IPC 307", "keywords": ["attempt to murder", "tried to kill", "stabbed survived", "shot survived", "life-threatening attack"]},
    "110": {"ipc": "IPC 308", "keywords": ["attempt to commit culpable homicide", "dangerous attack without murder intent"]},
    "111": {"ipc": "New in BNS (MCOCA style)", "keywords": ["organised crime", "crime syndicate", "gang extortion", "contract killing", "cyber crime syndicate"]},
    "112": {"ipc": "New in BNS", "keywords": ["petty organised crime", "pickpocketing gang", "snatching gang", "shoplifting", "ticket touting", "exam paper leak"]},
    "113": {"ipc": "New in BNS (UAPA style)", "keywords": ["terrorist act", "bomb blast", "threat to unity integrity security of india"]},
    "115": {"ipc": "IPC 323", "keywords": ["voluntarily causing hurt", "slapping", "beating", "punching", "minor physical injury", "assault", "slapped", "punched", "kicked", "nosebleed", "bruise"]},
    "116": {"ipc": "IPC 320", "keywords": ["grievous hurt definition", "fracture", "broken bone", "permanent disfigurement", "loss of sight or hearing", "20 days severe bodily pain"]},
    "117": {"ipc": "IPC 325", "keywords": ["voluntarily causing grievous hurt", "broken bone", "fracture beating", "severe injury without weapon"]},
    "118": {"ipc": "IPC 324 / 326", "keywords": ["hurt by dangerous weapon", "knife", "iron rod", "bat", "acid", "poison", "fire", "stabbing injury", "blade"]},
    "119": {"ipc": "IPC 327 / 329", "keywords": ["hurt to extort property", "beating to force money", "torture for confession or ransom"]},
    "121": {"ipc": "IPC 332 / 333", "keywords": ["hurt public servant", "beating police officer", "attacking government official on duty"]},
    "124": {"ipc": "IPC 326A / 326B", "keywords": ["acid attack", "corrosive substance", "throwing acid", "permanent burns disfigurement"]},
    "125": {"ipc": "IPC 336 / 337 / 338", "keywords": ["endangering life or personal safety", "rash or negligent act causing injury", "reckless driving injury"]},
    "126": {"ipc": "IPC 341", "keywords": ["wrongful restraint", "blocking way", "stopping someone from moving"]},
    "127": {"ipc": "IPC 342", "keywords": ["wrongful confinement", "locked in room", "illegal detention", "held hostage"]},
    "131": {"ipc": "IPC 352", "keywords": ["assault or criminal force", "pushing", "threatening gesture", "without grave provocation"]},
    "132": {"ipc": "IPC 353", "keywords": ["assault on public servant", "obstructing police duty", "preventing official from duty"]},
    "137": {"ipc": "IPC 363", "keywords": ["kidnapping", "taking minor away", "abduction of child", "missing person taken"]},
    "140": {"ipc": "IPC 364 / 364A", "keywords": ["kidnapping for ransom", "abduction to murder", "hostage ransom demand"]},
    "143": {"ipc": "IPC 370", "keywords": ["human trafficking", "bonded labour", "selling person", "exploitation"]},
    "152": {"ipc": "IPC 124A (Replaced)", "keywords": ["endangering sovereignty unity integrity of india", "secession", "armed rebellion", "subversive activities"]},
    "189": {"ipc": "IPC 141 / 143", "keywords": ["unlawful assembly", "five or more persons", "illegal gathering with force"]},
    "191": {"ipc": "IPC 147 / 148", "keywords": ["rioting", "mob violence", "armed riot", "stone pelting"]},
    "194": {"ipc": "IPC 159 / 160", "keywords": ["affray", "public street fight", "brawl disturbing public peace"]},
    "227": {"ipc": "IPC 191 / 193", "keywords": ["giving false evidence", "perjury", "lying under oath in court"]},
    "238": {"ipc": "IPC 201", "keywords": ["disappearance of evidence", "destroying evidence", "hiding body or weapon", "giving false info to screen offender"]},
    "281": {"ipc": "IPC 279", "keywords": ["rash driving", "overspeeding", "reckless driving on public road", "dangerous driving"]},
    "294": {"ipc": "IPC 292", "keywords": ["sale of obscene books or content", "pornography distribution", "obscene material"]},
    "299": {"ipc": "IPC 295A", "keywords": ["outraging religious feelings", "blasphemy", "insulting religion deliberately"]},
    "303": {"ipc": "IPC 378 / 379", "keywords": ["theft", "stealing", "stolen phone", "stolen bike", "stolen money", "petty theft under 5000", "community service", "first time theft", "took without asking", "took without permission", "laptop", "mobile", "sold it"]},
    "304": {"ipc": "New in BNS", "keywords": ["snatching", "chain snatching", "phone snatching", "purse snatching on bike", "grabbing forcibly"]},
    "305": {"ipc": "IPC 380 / 381", "keywords": ["theft in dwelling house", "burglary", "house theft", "servant theft", "vehicle theft", "room", "hostel room", "flat", "apartment", "took laptop from room", "stole from house"]},
    "308": {"ipc": "IPC 383 / 384", "keywords": ["extortion", "blackmail", "threatening to leak photos for money", "demanding money under threat"]},
    "309": {"ipc": "IPC 390 / 392", "keywords": ["robbery", "armed mugging", "loot with threat or weapon", "highway robbery"]},
    "310": {"ipc": "IPC 391 / 395", "keywords": ["dacoity", "gang robbery", "five or more persons robbing together"]},
    "314": {"ipc": "IPC 403", "keywords": ["dishonest misappropriation of property", "kept item", "refused to return", "sold someone else property", "found and kept", "converted to own use"]},
    "316": {"ipc": "IPC 405 / 406 / 409", "keywords": ["criminal breach of trust", "embezzlement", "misusing entrusted money or property", "employee fraud", "borrowed and sold", "did not return money"]},
    "317": {"ipc": "IPC 410 / 411", "keywords": ["stolen property", "buying or keeping stolen goods", "receiving stolen items"]},
    "318": {"ipc": "IPC 415 / 417 / 420", "keywords": ["cheating", "fraud", "scam", "upi fraud", "online scam", "fake job scam", "dishonestly inducing money or property", "did not pay", "scammed"]},
    "319": {"ipc": "IPC 416 / 419", "keywords": ["cheating by personation", "impersonation", "fake identity scam", "posing as police or bank officer"]},
    "324": {"ipc": "IPC 425 / 426 / 427", "keywords": ["mischief", "property damage", "vandalism", "breaking car or shop", "destroying property", "smashed", "scratched car", "broke phone"]},
    "326": {"ipc": "IPC 430 / 435 / 436", "keywords": ["arson", "setting fire to property", "burning house or vehicle", "explosive damage"]},
    "329": {"ipc": "IPC 441 / 447 / 448", "keywords": ["criminal trespass", "house trespass", "entering property without permission"]},
    "331": {"ipc": "IPC 453 / 454 / 457", "keywords": ["house-breaking", "burglary at night", "breaking lock to enter house"]},
    "336": {"ipc": "IPC 463 / 465 / 468", "keywords": ["forgery", "fake signature", "forged document", "fake certificate", "forged cheque"]},
    "340": {"ipc": "IPC 471", "keywords": ["using forged document as genuine", "submitting fake certificate"]},
    "351": {"ipc": "IPC 503 / 506", "keywords": ["criminal intimidation", "death threat", "threatening harm", "blackmail threat", "scaring victim"]},
    "352": {"ipc": "IPC 504", "keywords": ["intentional insult to provoke breach of peace", "verbal abuse", "provocation"]},
    "353": {"ipc": "IPC 505", "keywords": ["statements conducing to public mischief", "fake news causing panic", "spreading rumours"]},
    "356": {"ipc": "IPC 499 / 500", "keywords": ["defamation", "false accusation", "ruining reputation", "slander", "libel", "social media defamation"]},
}

CONSTITUTION_KEEP = {
    "14": ["equality before law", "equal protection", "discrimination", "fairness", "arbitrary state action"],
    "15": ["prohibition of discrimination", "religion", "race", "caste", "sex", "place of birth"],
    "17": ["abolition of untouchability", "caste offence", "social disability"],
    "19": ["freedom of speech", "defamation limits", "assembly", "movement", "reasonable restrictions"],
    "20": ["protection in respect of conviction", "ex post facto law", "double jeopardy", "self-incrimination", "right against forced confession"],
    "21": ["right to life and personal liberty", "dignity", "due process", "fair trial", "speedy trial", "privacy"],
    "22": ["protection against arrest and detention", "right to know grounds of arrest", "24 hours magistrate", "right to lawyer", "legal counsel"],
    "23": ["prohibition of human trafficking", "forced labour", "begar"],
    "24": ["prohibition of child labour", "minor hazardous employment"],
    "32": ["constitutional remedies", "writ petition", "habeas corpus", "supreme court fundamental rights enforcement"],
    "39": ["equal justice", "welfare directives", "protection of children and vulnerable"],
    "50": ["separation of judiciary from executive", "judicial independence"],
    "51a": ["fundamental duties", "abjure violence", "protect public property"],
    "134": ["supreme court criminal appellate jurisdiction", "death sentence appeal"],
    "136": ["special leave petition", "slp criminal appeal"],
    "141": ["law declared by supreme court binding", "judicial precedent"],
    "142": ["complete justice", "supreme court sentencing power"],
    "227": ["high court superintendence over subordinate courts"],
}


def render_bns_content(nodes, indent=0):
    lines = []
    prefix = "  " * indent
    for node in nodes or []:
        kind = node.get("kind", "text")
        label = (node.get("label") or "").strip()
        text = (node.get("text") or "").strip()
        if kind == "illustrations":
            if label:
                lines.append(f"{prefix}**{label}**")
        elif text or label:
            if label and text:
                lines.append(f"{prefix}- **{label}** {text}")
            elif text:
                lines.append(f"{prefix}- {text}")
            elif label:
                lines.append(f"{prefix}- **{label}**")
        children = node.get("children")
        if children:
            lines.extend(render_bns_content(children, indent + 1))
    return lines


def extract_punishment_snippet(full_text):
    patterns = [
        r"(shall be punished with[^.]+(?:\.[^.]+)?\.)",
        r"(punished with[^.]+(?:\.[^.]+)?\.)",
        r"(punishable with[^.]+(?:\.[^.]+)?\.)",
    ]
    matches = []
    for pat in patterns:
        for m in re.findall(pat, full_text, flags=re.IGNORECASE):
            cleaned = " ".join(m.split())
            if cleaned not in matches:
                matches.append(cleaned)
    return " | ".join(matches[:3]) if matches else "See statutory text for exact penalty or definition."


def build_bns_files(nyaya_statutes):
    bns_out = LAWS_DIR / "bns"
    bns_out.mkdir(parents=True, exist_ok=True)
    bns_data = json.load(open(BNS_JSON_PATH, encoding="utf-8"))
    chapter_titles = {c["num"]: c["title"] for c in bns_data.get("chapters", [])}

    # Index NyayaNode metadata by base section number (e.g., "103(1)" -> "103")
    nyaya_by_sec = {}
    for entry in nyaya_statutes:
        sec_str = str(entry.get("bns_section", ""))
        base = re.match(r"^\d+", sec_str)
        if base:
            nyaya_by_sec.setdefault(base.group(0), []).append(entry)

    count = 0
    for sec_num in bns_data.get("order", []):
        sec = bns_data["sections"][sec_num]
        heading = sec.get("heading", "").strip().rstrip(".")
        chapter_num = sec.get("chapter", "")
        chapter_title = chapter_titles.get(chapter_num, "")
        group = sec.get("group", "")

        body_lines = render_bns_content(sec.get("content", []))
        body_text = "\n".join(body_lines)
        plain_text = re.sub(r"[*_`\-]", " ", body_text)

        enrich = ENRICHMENT_MAP.get(sec_num, {})
        nyaya_entries = nyaya_by_sec.get(sec_num, [])

        ipc_equivs = []
        if enrich.get("ipc"):
            ipc_equivs.append(enrich["ipc"])
        for ne in nyaya_entries:
            if ne.get("ipc_section"):
                ipc_equivs.append(f"IPC {ne['ipc_section']}")
        ipc_str = ", ".join(dict.fromkeys(ipc_equivs)) if ipc_equivs else "Refer BNS-IPC comparative schedule"

        keywords = list(enrich.get("keywords", []))
        cognizable_info = []
        bailable_info = []
        triable_info = []
        punishments = []
        elements = []

        for ne in nyaya_entries:
            keywords.extend(ne.get("keywords", []))
            if ne.get("punishment"):
                punishments.append(f"{ne['bns_section']}: {ne['punishment']}")
            if ne.get("cognizable") is not None:
                cognizable_info.append(f"{ne['bns_section']}: {'Cognizable' if ne['cognizable'] else 'Non-Cognizable'}")
            if ne.get("bailable") is not None:
                bailable_info.append(f"{ne['bns_section']}: {'Bailable' if ne['bailable'] else 'Non-Bailable'}")
            if ne.get("triable_by"):
                triable_info.append(f"{ne['bns_section']}: {ne['triable_by']}")
            elements.extend(ne.get("elements", []))

        keywords = list(dict.fromkeys([k.lower() for k in keywords]))
        punishment_summary = " | ".join(punishments) if punishments else extract_punishment_snippet(plain_text)

        slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")[:50]
        filename = f"bns-section-{int(sec_num):03d}-{slug}.md" if sec_num.isdigit() else f"bns-section-{sec_num}-{slug}.md"

        md = [
            "---",
            f'id: "BNS-{sec_num}"',
            'act: "Bharatiya Nyaya Sanhita, 2023 (BNS)"',
            f'section: "Section {sec_num}"',
            f'ipc_equivalent: "{ipc_str}"',
            f'title: "{heading.replace(chr(34), chr(39))}"',
            f'chapter: "Chapter {chapter_num} - {chapter_title}"',
            f'topic: "{group}"',
            f'punishment_summary: "{punishment_summary.replace(chr(34), chr(39))}"',
            f"keywords: {json.dumps(keywords, ensure_ascii=False)}",
            "---",
            "",
            f"# BNS Section {sec_num} — {heading}",
            f"**Act:** Bharatiya Nyaya Sanhita, 2023 | **Legacy IPC Equivalent:** {ipc_str}",
            f"**Chapter {chapter_num}:** {chapter_title}" + (f" ({group})" if group else ""),
            "",
            "## Statutory Text",
            body_text if body_text else "_Refer official Gazette text._",
            "",
            "## Punishment & Procedural Classification",
            f"- **Statutory Punishment Summary:** {punishment_summary}",
        ]
        if cognizable_info:
            md.append(f"- **Cognizable Status:** {'; '.join(cognizable_info)}")
        if bailable_info:
            md.append(f"- **Bailable Status:** {'; '.join(bailable_info)}")
        if triable_info:
            md.append(f"- **Triable By:** {'; '.join(triable_info)}")
        if elements:
            md.append("")
            md.append("## Key Legal Elements")
            for el in dict.fromkeys(elements):
                md.append(f"- {el}")

        (bns_out / filename).write_text("\n".join(md), encoding="utf-8")
        count += 1
    return count


def build_constitution_files():
    const_out = LAWS_DIR / "constitution"
    const_out.mkdir(parents=True, exist_ok=True)
    count = 0
    for art, extra_kw in CONSTITUTION_KEEP.items():
        src = LAWGUIDE_CONST_DIR / f"article-{art}.md"
        if not src.exists():
            continue
        raw = src.read_text(encoding="utf-8")
        # Append criminal-law context keywords so retrieval connects constitutional safeguards cleanly
        kw_block = f"\n\n### Criminal Law & Sentencing Relevance Keywords\n{', '.join(extra_kw)}\n"
        (const_out / f"constitution-article-{art}.md").write_text(raw + kw_block, encoding="utf-8")
        count += 1
    return count


def build_precedent_and_sentencing_files(precedents):
    prec_out = LAWS_DIR / "precedents"
    prec_out.mkdir(parents=True, exist_ok=True)
    count = 0
    for idx, p in enumerate(precedents, start=1):
        title = p.get("case_title", f"Precedent {idx}")
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:50]
        md = [
            "---",
            f'id: "SC-PREC-{idx:02d}"',
            'act: "Supreme Court of India Precedent"',
            f'title: "{title}"',
            f'citation: "{p.get("citation", "")}"',
            f'category: "{p.get("category", "")}"',
            f"keywords: {json.dumps(p.get('tags', []), ensure_ascii=False)}",
            "---",
            "",
            f"# {title} ({p.get('citation', '')})",
            f"**Category:** {p.get('category', '')}",
            f"**Applicable Provisions:** {', '.join(p.get('applicable_provisions', []))}",
            "",
            "## Ratio Decidendi & Sentencing / Bail Impact",
            p.get("ratio_decidendi", ""),
            "",
            "## Key Safeguard",
            p.get("key_safeguard", ""),
        ]
        (prec_out / f"precedent-{idx:02d}-{slug}.md").write_text("\n".join(md), encoding="utf-8")
        count += 1

    # Add practical sentencing & intensity framework reference based on BNS Chapter II & Indian Sentencing Jurisprudence
    framework_md = """---
id: "SENTENCING-FRAMEWORK"
act: "Bharatiya Nyaya Sanhita 2023 (Chapter II) & Indian Sentencing Jurisprudence"
title: "Practical Punishment, Crime Intensity & Mitigation/Aggravation Framework"
keywords: ["sentencing", "crime intensity", "mitigating factors", "aggravating factors", "first time offender", "probation", "community service", "rarest of rare", "proportionality", "practical punishment"]
---

# Indian Practical Sentencing & Crime Intensity Framework

## 1. Forms of Punishment Under BNS Section 4
1. **Death Penalty** (reserved strictly for 'rarest of rare' cases under *Bachan Singh v. State of Punjab*—e.g., brutal premeditated murder, mass murder, terrorism, mob lynching with extreme cruelty).
2. **Imprisonment for Life** (ordinarily means remainder of natural life unless remitted under BNSS).
3. **Imprisonment of two descriptions:** Rigorous (hard labour) or Simple.
4. **Forfeiture of property.**
5. **Fine** (must not be excessive; default imprisonment regulated under BNS Section 8).
6. **Community Service** (newly introduced under BNS for petty offences such as first-time petty theft under Rs. 5,000 under BNS 303(2) proviso, minor defamation under BNS 356(2), public intoxication nuisance under BNS 355, attempt to suicide to compel public servant under BNS 226).

## 2. Aggravating Factors (Increase Crime Intensity & Likely Sentence)
- Premeditation, planning, or conspiracy (BNS 61).
- Use of lethal/dangerous weapons, firearms, acid, poison, or fire (BNS 118, 124).
- Vulnerable victim: child/minor, woman, elderly person, disabled person, or public servant on duty.
- Group/mob violence (5+ persons acting in concert, e.g., BNS 103(2), 189, 310).
- Repeat offender / previous conviction (enhanced punishment under BNS Section 13) or breach of trust by fiduciary/employee.
- Severe bodily harm, permanent disfigurement, death, or high-value financial loss.

## 3. Mitigating Factors (Reduce Practical Sentence Within Statutory Limits)
- First-time offender with clean antecedents (eligible for Probation of Offenders Act / BNSS Section 401 admonition/probation for non-heinous offences).
- Lack of premeditation: sudden fight, grave and sudden provocation, or negligence rather than intent.
- Petty property value (e.g., theft under Rs. 5,000 where property is returned -> community service under BNS 303(2) proviso).
- Young age, remorse, cooperation with investigation, or victim compensation.
- Right of private defence (BNS 34–44) or accident without criminal intent (BNS 18).

## 4. Fine, Penalty & Victim Compensation Rules (BNS Section 8 & BNSS)
- **Fixed Statutory Cap:** Where a BNS section specifies a maximum fine (e.g., up to Rs. 10,000 under BNS 115(2), up to Rs. 20,000 under BNS 118(1), minimum Rs. 5,00,000 under BNS 111), courts must stay within that statutory limit.
- **No Fixed Statutory Cap (BNS Section 8(1)):** Where a section says "liable to fine" without mentioning a sum (such as Theft BNS 303/305, Cheating BNS 318, Misappropriation BNS 314, Criminal Breach of Trust BNS 316, Grievous Hurt BNS 117), the fine is legally unlimited **but shall not be excessive**—typically scaled to the offender's capacity, value of property lost/sold, or medical harm.
- **Default Imprisonment (BNS Section 8(3)-(4)):** If an offender fails to pay a court-imposed fine, default imprisonment cannot exceed one-fourth of the maximum term fixed for the offence (or up to 2/4/12 months if punishable with fine only, graded by fine amount).
- **Victim Compensation / Restitution:** For property/injury offences, courts commonly direct fine proceeds or compensation toward reimbursing the victim's financial loss (e.g., value of unreturned/sold item) or medical expenses.
"""
    (prec_out / "sentencing-intensity-framework.md").write_text(framework_md, encoding="utf-8")
    count += 1
    return count


def main():
    nyaya_statutes = json.load(open(NYAYA_STATUTES_PATH, encoding="utf-8"))
    nyaya_precedents = json.load(open(NYAYA_PRECEDENTS_PATH, encoding="utf-8"))

    bns_count = build_bns_files(nyaya_statutes)
    const_count = build_constitution_files()
    prec_count = build_precedent_and_sentencing_files(nyaya_precedents)
    print(f"Generated Markdown Corpus -> BNS: {bns_count}, Constitution: {const_count}, Precedents/Framework: {prec_count}")
    print(f"Total .md files in {LAWS_DIR}: {bns_count + const_count + prec_count}")


if __name__ == "__main__":
    main()

