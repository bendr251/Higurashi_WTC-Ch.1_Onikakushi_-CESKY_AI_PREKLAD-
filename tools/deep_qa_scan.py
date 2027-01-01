#!/usr/bin/env python3
"""Second-pass deep Czech naturalness audit: all Rika lines + subtle English calques."""

import os
import re
import json

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT_DIR = os.path.join(REPO_ROOT, "work", "extracted")
TR_DIR = os.path.join(REPO_ROOT, "work", "translated")

with open(os.path.join(REPO_ROOT, "work", "manifest.json"), encoding="utf-8") as f:
    MANIFEST = json.load(f)

SUBTLE_CALQUES = [
    ("some+food/drink", re.compile(r"\bnějak(?:ý|ou|é|ého)\s+(ječný\s+čaj|čaj|kafe|kávu|vodu|mléko|jídlo|oběd|večeři|snídani|svačinu|polévku|rýži|džus|pivo)\b", re.I)),
    ("udělat rozhodnutí", re.compile(r"\buděla\w*\s+rozhodnutí\b", re.I)),
    ("neber mě špatně", re.compile(r"\bneber\s+mě\s+špatně\b", re.I)),
    ("to bylo když", re.compile(r"\bto\s+bylo,?\s+když\b", re.I)),
    ("udělal jsem to (I made it)", re.compile(r'^\s*"?\s*(Udělal|Dokázal)\s+jsem\s+to[\!\.\?]*"?\s*$')),
    ("ztratil jsem to", re.compile(r"\bztratil\w*\s+jsem\s+to\b", re.I)),
    ("dát někomu pauzu", re.compile(r"\bdej\s+mi\s+pauzu\b", re.I)),
    ("přijít na to (come up)", re.compile(r"\bpřišel\s+s\s+nápadem\b", re.I)),
    ("co do pekla", re.compile(r"\bco\s+do\s+pekla\b", re.I)),
    ("křičel na vrcholu plic", re.compile(r"\bna\s+vrcholu\s+(svých\s+)?plic\b", re.I)),
    ("přikývl hlavou", re.compile(r"\bpřikývl\w*\s+hlavou\b", re.I)),
    ("mít smysl (make sense)", re.compile(r"\bnedělá\s+(to\s+)?smysl\b", re.I)),
    ("říct někomu pravdu -> ok", re.compile(r"\bpodíval\w*\s+se\s+na\s+svoje\s+oči\b", re.I)),
    ("věděl jsem lépe", re.compile(r"\bvěděl\w*\s+jsem\s+lépe\b", re.I)),
    ("vzít to lehce", re.compile(r"\bvezmi\s+to\s+lehce\b", re.I)),
    ("jdi napřed", re.compile(r"\bjdi\s+napřed\b", re.I)),
    ("řekl/a jsem si sám sobě", re.compile(r"\b(řekl|zamumlal|pomyslel)\w*\s+jsem\s+si\s+sám\s+(pro\s+)?seb", re.I)),
    ("weird ', ano.' / ', jo.'", re.compile(r",\s*(ano|jo)\.\"?\s*$")),
    ("missing space after punct", re.compile(r"[a-záčďéěíňóřšťúůýž][,\.\!\?][A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽa-záčďéěíňóřšťúůýž]")),
]

rika_lines = []
hits = []

for item in MANIFEST:
    if item["text"] == 0:
        continue
    fn = item["file"]
    ext = json.load(open(os.path.join(EXT_DIR, fn + ".json"), encoding="utf-8"))
    tr = {int(k): v for k, v in json.load(open(os.path.join(TR_DIR, fn + ".json"), encoding="utf-8")).items()}

    for e in ext["entries"]:
        if e["type"] == "speaker":
            continue
        eid = e["id"]
        spk = e.get("speaker") or ""
        en = e.get("en") or ""
        cz = tr[eid]

        if spk == "Rika":
            rika_lines.append((fn, eid, en, cz))

        for label, pat in SUBTLE_CALQUES:
            if pat.search(cz):
                # filter false positives for missing space after punct (URLs, abbreviations like 1.5, Ch.1, etc.)
                if label == "missing space after punct":
                    if re.search(r"(https?://|\.txt|\.ogg|\.png|v\d+\.\d+|Ch\.\d+|A\.D\.|p\.n\.l\.|\.\.\.)", cz):
                        continue
                hits.append((label, fn, eid, spk, en, cz))

print(f"Total Rika lines: {len(rika_lines)}")
print(f"Total subtle calque/typo hits: {len(hits)}")

print("\n=== SUBTLE CALQUE / TYPO HITS ===")
for label, fn, eid, spk, en, cz in hits:
    print(f"  [{label}] {fn} #{eid} ({spk}):\n    EN: {en}\n    CZ: {cz}")

print("\n=== RIKA LINES WITH POTENTIAL AWKWARD ENDINGS (checking all in onik_001..005 & omake) ===")
for fn, eid, en, cz in rika_lines:
    if any(w in cz.lower() for w in [", ano", "však víš", "totiž", "věru", "to teda jo", "řekla bych", "panebože"]):
        print(f"  {fn} #{eid}: EN={en!r} -> CZ={cz!r}")
