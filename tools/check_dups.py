import os, re, json

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
man = json.load(open(os.path.join(REPO, "work", "manifest.json"), encoding="utf-8"))

dup_re = re.compile(r"\b([a-záčďéěíňóřšťúůýž]{2,})\s+\1\b", re.I)
ok_words = {
    "ne", "jo", "no", "ha", "he", "hi", "hm", "co", "to", "tak", "už", "moc", "fajn",
    "ano", "ale", "jen", "ach", "au", "puf", "tik", "bum", "bam", "klep", "ťuk", "šup",
    "pšt", "počkej", "stůj", "prosím", "promiň", "dobře", "rychle", "hned", "víc", "dál",
    "výš", "blíž", "tady", "tam", "jdi", "běž", "pojď", "pomoc", "rena", "mion", "rika",
    "satoko", "keiichi", "asi", "viď", "třeba", "že", "při", "bác", "prásk", "cink",
    "šust", "břink", "cvak", "ťap", "křup", "mlask", "chramst", "ňam", "hauu", "mii",
}
dups = []
for it in man:
    if it["text"] == 0:
        continue
    fn = it["file"]
    tr = {int(k): v for k, v in json.load(open(os.path.join(REPO, "work", "translated", fn + ".json"), encoding="utf-8")).items()}
    for eid, cz in tr.items():
        m = dup_re.search(cz)
        if m and m.group(1).lower() not in ok_words:
            dups.append((fn, eid, m.group(0), cz))

print(f"Repeated-word suspects: {len(dups)}")
for fn, eid, hit, cz in dups[:30]:
    print(f"  {fn} #{eid} ({hit}): {cz}")

for fn, ids in [("onik_001.txt", [342,343,344,345,346,390,391,392,393,394]), ("onik_009.txt", [961,962,963,964,965])]:
    tr = {int(k): v for k, v in json.load(open(os.path.join(REPO, "work", "translated", fn + ".json"), encoding="utf-8")).items()}
    ext = {e["id"]: e for e in json.load(open(os.path.join(REPO, "work", "extracted", fn + ".json"), encoding="utf-8"))["entries"]}
    print(f"\nContext {fn}:")
    for i in ids:
        if i in tr:
            spk = ext[i].get("speaker")
            print(f"  #{i} ({spk}): EN={ext[i]['en']!r} -> CZ={tr[i]!r}")
