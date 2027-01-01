#!/usr/bin/env python3
"""Apply v1.4 Czech linguistic polish fixes cleanly to work/translated/*.json in the repo."""

import os
import json

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR_DIR = os.path.join(REPO, "work", "translated")

FIXES = {
    "onik_001.txt": {
        "155": "...Snad Rena nikdy nenaletí nějakému lumpovi.",
        "345": ' A dobré ráno všem."',
        "393": ' do toho!"',
        "398": '"...Příště nastraž ještě úžasnější past."',
        "545": '"...Tak, předsedkyně Mii, zavel prosím k jídlu!"',
        "574": '"...Schovala jsem trochu dušeného ze včerejší večeře."',
    },
    "onik_003.txt": {
        "702": ' Přinesu ti ječný čaj, ano?"',
    },
    "onik_004.txt": {
        "323": '"...Neboj, všechno je v pořádku."',
        "331": ' ...sním, jemně."',
    },
    "onik_009.txt": {
        "521": '"Ano, díky za optání.',
    },
    "onik_015.txt": {
        "1187": "Když je jisté, že neuteču... zbývá už jen rozhodnout se...",
    },
    "omake_01.txt": {
        "120": ' Povězte nám, jaká je vaše dedukce, Ooishi-san!"',
    },
    "onik_tips_07.txt": {
        "97": '"Rozkaz, pane, věru!!!"',
    },
}

total = 0
for fn, mapping in FIXES.items():
    p = os.path.join(TR_DIR, fn + ".json")
    with open(p, "r", encoding="utf-8") as f:
        data = json.load(f)
    for k, new_val in mapping.items():
        old_val = data.get(k)
        print(f"  {fn} #{k}:\n    OLD: {old_val}\n    NEW: {new_val}")
        data[k] = new_val
        total += 1
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Applied {total} Czech linguistic fixes cleanly.")
