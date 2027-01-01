#!/usr/bin/env python3
"""
Deep Czech linguistic QA scanner across all 80 translated scripts in the repo.
Finds:
  1. The exact Rika line from user's screenshot + ALL Rika lines ending with ', ano.' / ', ano!'
  2. Double honorifics (e.g. 'pan Ooishi-san', 'detektive Ooishi-san', 'paní učitelko Chie-sensei')
  3. Common English calques / unnatural Czech literalisms ('Vidím.', 'dává to smysl' overuse, 'vzít sprchu', etc.)
  4. Punctuation / spacing typos (' ,', ' .', ',,', '  ', unmatched quotes, lone '..')
  5. Potential grammatical gender errors (Keiichi feminine / Rena,Mion,Satoko,Rika masculine 1st-person past)
"""

import os
import re
import json

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT_DIR = os.path.join(REPO_ROOT, "work", "extracted")
TR_DIR = os.path.join(REPO_ROOT, "work", "translated")

with open(os.path.join(REPO_ROOT, "work", "manifest.json"), encoding="utf-8") as f:
    MANIFEST = json.load(f)

rika_ano = []
all_end_ano = []
double_hon = []
calques = []
punct_issues = []
gender_issues = []

DOUBLE_HON_RE = re.compile(
    r"\b(pan[aeiu]?|paní|slečn[aeyou]|detektiv[ae]?|učitelk[aoyue]|doktor[ae]?|inspektor[ae]?|profesore?)\s+[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][a-záčďéěíňóřšťúůýž]+-(san|kun|chan|sama|sensei)\b",
    re.I
)

CALQUE_PATTERNS = [
    ("literal 'Vidím.'", re.compile(r'^\s*"?\s*Vidím[\.\?!]*"?\s*$')),
    ("literal 'To je proč'", re.compile(r"\bto je proč\b", re.I)),
    ("literal 'dělat smysl'", re.compile(r"\bděl[aá]\w*\s+smysl\b", re.I)),
    ("literal 'vzít sprchu/koupel'", re.compile(r"\bvzít\s+(si\s+)?(sprchu|koupel)\b", re.I)),
    ("literal 'mít dobrý čas'", re.compile(r"\bmít\s+dobrý\s+čas\b", re.I)),
    ("literal 'v pořádku s tím'", re.compile(r"\bv pořádku s (tím|tou|těmi)\b", re.I)),
    ("literal 'nemůžu si pomoct ale'", re.compile(r"\bnemůžu si pomoct,?\s+ale\b", re.I)),
    ("literal 'v každém případě' -> check", re.compile(r"\bv každém případě\b", re.I)),
    ("literal 'pokud jde o mě'", re.compile(r"\bco se týče mě\b", re.I)),
    ("weird 'o můj bože'", re.compile(r"\bo můj bože\b", re.I)),
    ("weird 'přesně tak jak'", re.compile(r"\bstejně tak jako\b", re.I)),
]

# 1st person past tense gender check (only clear standalone "jsem <verb>" in dialogue/narration)
FEM_1ST = re.compile(r"\b([a-záčďéěíňóřšťúůýž]{3,}la)\s+jsem\b|\bjsem\s+([a-záčďéěíňóřšťúůýž]{3,}la)\b")
MASC_1ST = re.compile(r"\b(byl|šel|řekl|viděl|myslel|věděl|chtěl|měl|udělal|cítil|stál|seděl|spal|jedl|pil|vzal|dal|našel|přišel|odešel|zůstal|začal|přestal|musel|mohl|nemohl|nevěděl|nemyslel|nechtěl|nebyl)\s+jsem\b")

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
        jp = e.get("jp") or ""
        en = e.get("en") or ""
        cz = tr[eid]

        # 1. Exact screenshot match or ', ano.' ending
        if "zavel prosím k jídlu" in cz:
            print(f"=== SCREENSHOT MATCH: {fn} #{eid} ({spk}) ===")
            print(f"  JP: {jp}")
            print(f"  EN: {en}")
            print(f"  CZ: {cz}\n")

        if re.search(r",\s*ano[\.\!\?\"~…]*\s*$", cz, re.I):
            if spk == "Rika":
                rika_ano.append((fn, eid, jp, en, cz))
            else:
                all_end_ano.append((fn, eid, spk, jp, en, cz))

        # 2. Double honorifics
        m_dh = DOUBLE_HON_RE.search(cz)
        if m_dh:
            double_hon.append((fn, eid, spk, m_dh.group(0), cz))

        # 3. Calques
        for cname, cre in CALQUE_PATTERNS:
            if cre.search(cz):
                if cname.startswith("literal 'v každém") or cname.startswith("weird 'přesně"):
                    continue
                calques.append((cname, fn, eid, en, cz))

        # 4. Punctuation issues
        if re.search(r"(,,|\s,|\s\.[^\.]|\s!|\s\?)", cz):
            # exclude ' ...' or ' .' leading space before ellipsis
            if not re.search(r"^\s*\.\.\.", cz) and not re.search(r" \.\.\.", cz):
                punct_issues.append((fn, eid, cz))
        if re.search(r"(?<!\.)\.\.(?!\.)", cz):
            punct_issues.append((fn, eid, "DOUBLE_DOT: " + cz))

        # 5. Gender checks (only when speaker is unambiguous and line doesn't quote someone else)
        if spk == "Keiichi" and FEM_1ST.search(cz) and "byla jsem" in cz.lower():
            gender_issues.append(("Keiichi FEM", fn, eid, en, cz))
        if spk in ("Rena", "Mion", "Satoko", "Rika") and MASC_1ST.search(cz):
            # Ignore Mion talking about herself? No, Mion in 1st person is female unless 'starej pardál' (3rd person!)
            if "starej pardál" not in cz.lower() and "starý pardál" not in cz.lower():
                gender_issues.append((f"{spk} MASC", fn, eid, en, cz))

print(f"=== SUMMARY OF LINGUISTIC SCAN ===")
print(f"Rika ending with ', ano.'    : {len(rika_ano)}")
print(f"Others ending with ', ano.'  : {len(all_end_ano)}")
print(f"Double honorifics            : {len(double_hon)}")
print(f"Calques                      : {len(calques)}")
print(f"Punctuation/spacing issues   : {len(punct_issues)}")
print(f"Potential gender mismatches  : {len(gender_issues)}")

if rika_ano:
    print("\n--- RIKA ', ano.' ---")
    for fn, eid, jp, en, cz in rika_ano:
        print(f"  {fn} #{eid}:\n    JP: {jp}\n    EN: {en}\n    CZ: {cz}")

if all_end_ano:
    print("\n--- OTHERS ', ano.' (first 20) ---")
    for fn, eid, spk, jp, en, cz in all_end_ano[:20]:
        print(f"  {fn} #{eid} [{spk}]: EN={en!r} -> CZ={cz!r}")

if double_hon:
    print("\n--- DOUBLE HONORIFICS (first 25) ---")
    for fn, eid, spk, hit, cz in double_hon[:25]:
        print(f"  {fn} #{eid} [{spk}] ({hit}): {cz}")

if calques:
    print("\n--- CALQUES (first 25) ---")
    for cname, fn, eid, en, cz in calques[:25]:
        print(f"  [{cname}] {fn} #{eid}: EN={en!r} -> CZ={cz!r}")

if punct_issues:
    print("\n--- PUNCTUATION / SPACING (first 25) ---")
    for fn, eid, cz in punct_issues[:25]:
        print(f"  {fn} #{eid}: {cz!r}")

if gender_issues:
    print("\n--- POTENTIAL GENDER MISMATCHES (first 25) ---")
    for tag, fn, eid, en, cz in gender_issues[:25]:
        print(f"  [{tag}] {fn} #{eid}: EN={en!r} -> CZ={cz!r}")
