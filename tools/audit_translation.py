#!/usr/bin/env python3
"""
Comprehensive QA auditor for all 80 translated Higurashi Onikakushi Czech scripts.
Checks:
  1. 100% file & entry coverage
  2. Allowed SDF font glyphs (zero missing boxes)
  3. Rich-text tag integrity (<color>, <size>, <i>, <b>)
  4. Leading-space preservation on continuation lines
  5. Suspicious untranslated English sentences
  6. Style & glossary consistency (no forbidden 'strejda' for Mion's oji-san, check Hauu/Omochikaeri/Nipah/Mii)
"""

import os
import re
import json

WORK_ROOT = r"E:\Higurashi Překlad\Překlad"
EXTRACTED_DIR = os.path.join(WORK_ROOT, "work", "extracted")
TRANSLATED_DIR = os.path.join(WORK_ROOT, "work", "translated")
GLYPHS_CACHE = os.path.join(WORK_ROOT, "tools", "allowed_glyphs.json")

with open(GLYPHS_CACHE, "r", encoding="utf-8") as f:
    ALLOWED = set(json.load(f))

with open(os.path.join(WORK_ROOT, "work", "manifest.json"), "r", encoding="utf-8") as f:
    MANIFEST = json.load(f)

EN_COMMON = re.compile(r"\b(the|and|that|this|with|from|would|could|should|because|really|something|nothing|everything|didn't|wasn't|couldn't|wouldn't|you're|I'm|I've|they're|there's|what's)\b", re.I)
TAG_RE = re.compile(r"</?(?:color|size|i|b)(?:=[^>]*)?>")

total_files = 0
done_files = 0
total_entries = 0
hard_errors = []
en_suspects = []
strejda_mion = []
stats = {"starej_pardal": 0, "hauu": 0, "omochikaeri": 0, "nipah": 0, "mii": 0, "honorifics": 0}

for item in MANIFEST:
    fn = item["file"]
    if item["text"] == 0:
        continue
    total_files += 1
    ext_path = os.path.join(EXTRACTED_DIR, fn + ".json")
    tr_path = os.path.join(TRANSLATED_DIR, fn + ".json")
    if not os.path.exists(tr_path):
        hard_errors.append(f"MISSING FILE: {fn}")
        continue
    with open(ext_path, "r", encoding="utf-8") as f:
        ext = json.load(f)
    with open(tr_path, "r", encoding="utf-8") as f:
        tr = {int(k): v for k, v in json.load(f).items()}

    file_ok = True
    for e in ext["entries"]:
        if e["type"] == "speaker":
            continue
        total_entries += 1
        eid = e["id"]
        en = e["en"]
        if eid not in tr:
            hard_errors.append(f"{fn} #{eid}: MISSING")
            file_ok = False
            continue
        cz = tr[eid]
        if not isinstance(cz, str) or not cz.strip():
            hard_errors.append(f"{fn} #{eid}: EMPTY")
            file_ok = False
            continue

        bad = sorted({c for c in cz if ord(c) not in ALLOWED})
        if bad:
            hard_errors.append(f"{fn} #{eid}: BAD GLYPHS {bad} in {cz[:60]!r}")
            file_ok = False

        if TAG_RE.findall(en) != TAG_RE.findall(cz):
            hard_errors.append(f"{fn} #{eid}: TAG MISMATCH EN={TAG_RE.findall(en)} CZ={TAG_RE.findall(cz)}")
            file_ok = False

        if e["type"] == "text" and en.startswith(" ") and not cz.startswith(" "):
            hard_errors.append(f"{fn} #{eid}: MISSING LEADING SPACE")
            file_ok = False

        # Check untranslated English (ignore exact identical short names/exclamations/SFX)
        if len(en) > 15 and cz.strip() == en.strip():
            en_suspects.append((fn, eid, en, cz))
        elif len(EN_COMMON.findall(cz)) >= 3:
            en_suspects.append((fn, eid, en, cz))

        # Style checks
        low = cz.lower()
        if "pardál" in low:
            stats["starej_pardal"] += 1
        if "hauu" in low:
            stats["hauu"] += 1
        if "omochikaeri" in low:
            stats["omochikaeri"] += 1
        if "nipah" in low:
            stats["nipah"] += 1
        if "mii~" in low:
            stats["mii"] += 1
        if re.search(r"-(kun|chan|san|sama|sensei)\b", cz):
            stats["honorifics"] += 1
        if e.get("speaker") == "Mion" and "strejd" in low and "tomitake" not in low and "ooishi" not in low:
            strejda_mion.append((fn, eid, cz))

    if file_ok:
        done_files += 1

print(f"=== AUDIT SUMMARY ===")
print(f"Files complete : {done_files}/{total_files}")
print(f"Text entries   : {total_entries}")
print(f"Hard errors    : {len(hard_errors)}")
print(f"EN suspects    : {len(en_suspects)}")
print(f"Mion 'strejda' : {len(strejda_mion)}")
print(f"Style counters : {stats}")

if hard_errors:
    print("\n--- HARD ERRORS (first 30) ---")
    for h in hard_errors[:30]:
        print(" ", h)
if en_suspects:
    print("\n--- POSSIBLE UNTRANSLATED ENGLISH (first 20) ---")
    for fn, eid, en, cz in en_suspects[:20]:
        print(f"  {fn} #{eid}: {cz[:90]}")
if strejda_mion:
    print("\n--- MION 'strejda' CHECK (first 15) ---")
    for fn, eid, cz in strejda_mion[:15]:
        print(f"  {fn} #{eid}: {cz[:90]}")
