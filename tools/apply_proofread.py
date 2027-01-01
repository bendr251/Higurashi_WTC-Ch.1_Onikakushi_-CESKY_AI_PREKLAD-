import os
import re
import sys
import json

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXTRACTED_DIR = os.path.join(REPO_ROOT, "work", "extracted")
TRANSLATED_DIR = os.path.join(REPO_ROOT, "work", "translated")
PROOFREAD_DIR = os.path.join(REPO_ROOT, "work", "proofread")
GLYPHS_CACHE = os.path.join(REPO_ROOT, "tools", "allowed_glyphs.json")

with open(GLYPHS_CACHE, "r", encoding="utf-8") as f:
    ALLOWED_GLYPHS = set(json.load(f))

TAG_RE = re.compile(r"</?(?:color|size|i|b)(?:=[^>]*)?>")

def main():
    dry_run = "--dry-run" in sys.argv
    pr_files = sorted(fn for fn in os.listdir(PROOFREAD_DIR) if fn.endswith(".json") and not fn.endswith(".partial.json"))
    tr_files = sorted(fn for fn in os.listdir(TRANSLATED_DIR) if fn.endswith(".json"))

    missing = set(tr_files) - set(pr_files)
    if missing:
        print(f"WARNING: Missing proofread files: {sorted(missing)}")

    total_lines = 0
    total_applied = 0
    total_major = 0
    total_minor = 0
    skipped_validation = []
    quote_warnings = []
    samples_major = []

    for fn in pr_files:
        pr_path = os.path.join(PROOFREAD_DIR, fn)
        tr_path = os.path.join(TRANSLATED_DIR, fn)
        ext_path = os.path.join(EXTRACTED_DIR, fn)
        if not os.path.exists(tr_path) or not os.path.exists(ext_path):
            continue

        pr = json.load(open(pr_path, encoding="utf-8"))
        tr = json.load(open(tr_path, encoding="utf-8"))
        ext = json.load(open(ext_path, encoding="utf-8"))
        by_id = {e["id"]: e for e in ext["entries"]}

        total_lines += pr.get("total_lines", 0)
        changed = False

        for fx in pr.get("fixes", []):
            fid = int(fx["id"])
            key = str(fid)
            if key not in tr or fid not in by_id:
                skipped_validation.append((fn, fid, "missing id"))
                continue

            orig_e = by_id[fid]
            old_cz = tr[key]
            new_cz = fx["new_cz"]

            # Sanity checks
            if not new_cz.strip():
                skipped_validation.append((fn, fid, "empty"))
                continue
            if orig_e["en"].startswith(" ") and not new_cz.startswith(" "):
                new_cz = " " + new_cz
            if any(ord(c) not in ALLOWED_GLYPHS for c in new_cz):
                bad = [c for c in new_cz if ord(c) not in ALLOWED_GLYPHS]
                skipped_validation.append((fn, fid, f"bad glyphs: {bad}"))
                continue
            if TAG_RE.findall(orig_e["en"]) != TAG_RE.findall(new_cz):
                skipped_validation.append((fn, fid, "tag mismatch"))
                continue

            # Check opening/closing quote preservation for split dialogues
            en_s = orig_e["en"].lstrip()
            old_s = old_cz.lstrip()
            new_s = new_cz.lstrip()
            if (old_s.startswith('"') != new_s.startswith('"')) or (old_cz.endswith('"') != new_cz.endswith('"')):
                # Only warn if it also disagrees with EN edge quotes
                if (en_s.startswith('"') != new_s.startswith('"')) or (orig_e["en"].endswith('"') != new_cz.endswith('"')):
                    quote_warnings.append({
                        "file": fn[:-5],
                        "id": fid,
                        "en": orig_e["en"],
                        "old_cz": old_cz,
                        "new_cz": new_cz,
                        "reason": fx.get("reason", ""),
                    })

            if new_cz != old_cz:
                tr[key] = new_cz
                changed = True
                total_applied += 1
                sev = fx.get("severity", "minor")
                if sev == "major":
                    total_major += 1
                    if len(samples_major) < 40:
                        samples_major.append((fn[:-5], fid, old_cz, new_cz, fx.get("reason", "")))
                else:
                    total_minor += 1

        if changed and not dry_run:
            with open(tr_path, "w", encoding="utf-8") as f:
                json.dump(tr, f, ensure_ascii=False, indent=2)

    print(f"Proofread files processed: {len(pr_files)} / {len(tr_files)} translated files")
    print(f"Total text lines reviewed: {total_lines}")
    print(f"Total fixes {'to apply' if dry_run else 'APPLIED'}: {total_applied} ({total_major} major, {total_minor} minor) = {total_applied/max(total_lines,1)*100:.2f}%")
    print(f"Skipped validation: {len(skipped_validation)}")
    for s in skipped_validation[:20]:
        print("  SKIP:", s)
    print(f"Quote edge warnings: {len(quote_warnings)}")
    for w in quote_warnings:
        print(f"  QUOTE WARN [{w['file']}#{w['id']}]: EN={w['en']!r} | OLD={w['old_cz']!r} | NEW={w['new_cz']!r}")

if __name__ == "__main__":
    main()
