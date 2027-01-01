import os
import re
import json
import asyncio

REPO_ROOT = r"E:\Higurashi Překlad\Překlad\Higurashi When They Cry Hou - Ch.1 Onikakushi [ČESKÝ AI PŘEKLAD]"
EXTRACTED_DIR = os.path.join(REPO_ROOT, "work", "extracted")
TRANSLATED_DIR = os.path.join(REPO_ROOT, "work", "translated")
PROOFREAD_DIR = os.path.join(REPO_ROOT, "work", "proofread")
GLOSSARY_PATH = os.path.join(REPO_ROOT, "GLOSAR_A_STYL.md")
GLYPHS_CACHE = os.path.join(REPO_ROOT, "tools", "allowed_glyphs.json")

os.makedirs(PROOFREAD_DIR, exist_ok=True)

with open(GLOSSARY_PATH, "r", encoding="utf-8") as f:
    GLOSSARY_TEXT = f.read()

with open(GLYPHS_CACHE, "r", encoding="utf-8") as f:
    ALLOWED_GLYPHS = set(json.load(f))

TAG_RE = re.compile(r"</?(?:color|size|i|b)(?:=[^>]*)?>")

PROOFREAD_SCHEMA = {
    "type": "object",
    "properties": {
        "fixes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "cz": {"type": "string"},
                    "severity": {"type": "string", "enum": ["major", "minor"]},
                    "reason": {"type": "string"},
                },
                "required": ["id", "cz", "severity", "reason"],
            },
        }
    },
    "required": ["fixes"],
}

BUNDLE_SCHEMA = {
    "type": "object",
    "properties": {
        "fixes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "id": {"type": "integer"},
                    "cz": {"type": "string"},
                    "severity": {"type": "string", "enum": ["major", "minor"]},
                    "reason": {"type": "string"},
                },
                "required": ["file", "id", "cz", "severity", "reason"],
            },
        }
    },
    "required": ["fixes"],
}

def sanitize_text(s):
    for k, v in {
        "\u201e": '"',
        "\u201c": '"',
        "\u201d": '"',
        "\u2019": "'",
        "\u2018": "'",
        "\u2013": "-",
        "\u00a0": " ",
        "\u200b": "",
    }.items():
        s = s.replace(k, v)
    return s

def is_quota_error(exc):
    msg = str(exc).lower()
    return any(tok in msg for tok in ("429", "resourceexhausted", "resource_exhausted", "quota", "rate limit"))

EDITOR_SYSTEM = f"""Jsi přísný, ale rozumný český literární redaktor a korektor vizuálních novel (rodilý mluvčí češtiny s citem pro plynulý, přirozený a živý jazyk).
Tvým úkolem je projít již přeložený český text hry Higurashi When They Cry Hou - Ch.1 Onikakushi v souvislém kontextu scény a najít POUZE řádky, které se českému čtenáři čtou špatně, kostrbatě, nepřirozeně nebo mají významový/stylový nešvar.

CO HLEDÁŠ A OPRAVUJEŠ:
- **major**: Skutečně kostrbaté, nepřirozené nebo zavádějící věty, „překladatelština“ (doslovná anglická vazba nebo krkolomný slovosled), významová nepřesnost oproti EN/JP, nepřirozený tik postavy (např. divné „, ano.“ na konci věty), chybný pád/skloňování, záměna slov (např. odplata/oplátka, zajížďka/zacházka), rozbitá návaznost u rozdělených řádků.
- **minor**: Věta je srozumitelná a správně, ale zní trochu knižně, strnule nebo opakuje stejné slovo – lehkým zásahem se čte mnohem přirozeněji.

CO NEOPRAVUJEŠ:
- Neměň věty, které už znějí přirozeně a dobře, jen kvůli jinému synonymu! Vrať JEN ty řádky, kde oprava skutečně zlepší čtivost nebo přesnost.
- Vždy cti GLOSÁŘ NÍŽE (japonské honorifiky `-kun/-chan/-san/-sama/-sensei`, Mionin `starej pardál`, Renino `Hauu~!`, `Omochikaeri~!`, zdvojené `...viď? Viď?` / `...asi? Asi?`, Rikino `Mii~` / `Nipah~☆`, Satoko `Óhohohoho!`).

TECHNICKÁ PRAVIDLA (KRITICKÉ!):
1. NEVOLEJ ŽÁDNÉ NÁSTROJE kromě `finish`!
2. Používej rovné uvozovky `"` (NIKDY `„`).
3. Pokud originální EN řádek začíná mezerou (`[MEZERA]`), opravený `cz` MUSÍ také začínat mezerou `" "`.
4. Zachovej přesně uvozovky na začátku/konci fragmentu u rozdělených dialogů i všechny tagy (`<color=...>`, `<i>`, apod.).
5. Text je fiktivní japonská hororová/mysteriózní vizuální novela (Higurashi When They Cry) – prováděj čistě jazykovou a literární korekturu.

--- GLOSÁŘ ---
{GLOSSARY_TEXT}
"""

def format_scene_chunk(entries, tr_map, include_file=None):
    lines = []
    if include_file:
        lines.append(f"=== SOUBOR: {include_file} ===")
    for e in entries:
        eid = e["id"]
        spk = e.get("speaker") or "Vypravěč"
        lead = " [MEZERA]" if e["en"].startswith(" ") else ""
        prefix = f"[{include_file}] " if include_file else ""
        lines.append(f"{prefix}ID {eid} | {spk} | {e.get('flag','')}{lead}")
        if e.get("jp"):
            lines.append(f"  JP: {e['jp']}")
        lines.append(f"  EN: {e['en']}")
        lines.append(f"  CZ: {tr_map[eid]}")
    return "\n".join(lines)

def load_file_data(filename):
    ext_path = os.path.join(EXTRACTED_DIR, filename + ".json")
    tr_path = os.path.join(TRANSLATED_DIR, filename + ".json")
    if not os.path.exists(ext_path) or not os.path.exists(tr_path):
        return [], {}
    ext = json.load(open(ext_path, encoding="utf-8"))
    tr = {int(k): v for k, v in json.load(open(tr_path, encoding="utf-8")).items()}
    text_entries = [e for e in ext["entries"] if e["type"] != "speaker" and e["id"] in tr]
    return text_entries, tr

def validate_fix(orig_e, old_cz, raw_cz):
    new_cz = sanitize_text(str(raw_cz))
    if orig_e["en"].startswith(" ") and not new_cz.startswith(" "):
        new_cz = " " + new_cz
    if not new_cz.strip() or new_cz == old_cz:
        return None
    if any(ord(c) not in ALLOWED_GLYPHS for c in new_cz):
        return None
    if TAG_RE.findall(orig_e["en"]) != TAG_RE.findall(new_cz):
        return None
    return new_cz

# Parameters
requested_files = args.get("files")
chunk_size = int(args.get("chunk_size", 160))
concurrency = int(args.get("concurrency", 5))
bundle_max_lines = int(args.get("bundle_max_lines", 155))
big_threshold = int(args.get("big_threshold", 150))

if not requested_files:
    requested_files = sorted(
        fn[:-5] for fn in os.listdir(TRANSLATED_DIR) if fn.endswith(".json")
    )

# Filter out already-finished files (resumable!)
todo_big = []
todo_small = []
skipped = []

for fn in requested_files:
    out_path = os.path.join(PROOFREAD_DIR, fn + ".json")
    if os.path.exists(out_path):
        skipped.append(fn)
        continue
    entries, _ = load_file_data(fn)
    if not entries:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump({"file": fn, "total_lines": 0, "fixes": []}, f, ensure_ascii=False, indent=2)
        skipped.append(fn)
        continue
    if len(entries) >= big_threshold:
        todo_big.append((fn, len(entries)))
    else:
        todo_small.append((fn, len(entries)))

# Pack small files into bundles up to bundle_max_lines
bundles = []
cur_bundle = []
cur_lines = 0
for fn, n in todo_small:
    if cur_bundle and cur_lines + n > bundle_max_lines:
        bundles.append(cur_bundle)
        cur_bundle = []
        cur_lines = 0
    cur_bundle.append(fn)
    cur_lines += n
if cur_bundle:
    bundles.append(cur_bundle)

log(
    f"[PLAN] Skipped already-done: {len(skipped)} | Big files: {len(todo_big)} "
    f"({sum(n for _, n in todo_big)} lines) | Small files: {len(todo_small)} "
    f"({sum(n for _, n in todo_small)} lines) packed into {len(bundles)} bundle(s)"
)

sem = asyncio.Semaphore(concurrency)
stop_event = asyncio.Event()

async def run_chunk_with_fallback(editor, filename, ci, total_chunks, chunk, tr, by_id):
    prompt = (
        f"Projdi část {ci}/{total_chunks} souboru `{filename}` ({len(chunk)} řádků) "
        f"a vrať přes `finish` POUZE řádky, které potřebují opravu (pokud jsou všechny v pořádku, vrať prázdné pole `fixes`).\n\n"
        + format_scene_chunk(chunk, tr)
    )
    try:
        res = await editor(prompt, PROOFREAD_SCHEMA)
        return res.get("fixes", []), None
    except BudgetExceeded:
        raise
    except Exception as exc:
        if is_quota_error(exc):
            stop_event.set()
            return [], f"QUOTA: {exc}"
        if len(chunk) <= 40:
            return [], f"ERROR: {exc}"
        # Split chunk in half once with fresh single-shot agents
        log(f"[SPLIT] {filename} chunk {ci}/{total_chunks} failed ({str(exc)[:120]}), trying 2 halves...")
        mid = len(chunk) // 2
        merged = []
        for hi, sub in enumerate((chunk[:mid], chunk[mid:]), 1):
            if stop_event.is_set():
                return merged, "QUOTA_STOPPED"
            sub_prompt = (
                EDITOR_SYSTEM
                + f"\n\nAktuálně rediguješ soubor: {filename} (část {ci}.{hi}).\n"
                + f"Projdi těchto {len(sub)} řádků a vrať přes `finish` POUZE řádky, které potřebují opravu.\n\n"
                + format_scene_chunk(sub, tr)
            )
            try:
                sub_res = await agent(
                    sub_prompt,
                    schema=PROOFREAD_SCHEMA,
                    role=f"Korektura {filename} {ci}.{hi}",
                    model="inherit",
                )
                merged.extend(sub_res.get("fixes", []))
            except BudgetExceeded:
                raise
            except Exception as sub_exc:
                if is_quota_error(sub_exc):
                    stop_event.set()
                    return merged, f"QUOTA: {sub_exc}"
                return merged, f"SPLIT_ERROR({hi}): {sub_exc}"
        return merged, None

async def proofread_big_file(item):
    filename, _ = item
    if stop_event.is_set():
        return {"file": filename, "status": "skipped_quota"}

    text_entries, tr = load_file_data(filename)
    by_id = {e["id"]: e for e in text_entries}
    chunks = [text_entries[i : i + chunk_size] for i in range(0, len(text_entries), chunk_size)]

    partial_path = os.path.join(PROOFREAD_DIR, filename + ".partial.json")
    done_chunks = set()
    fixes_by_id = {}
    if os.path.exists(partial_path):
        try:
            pdata = json.load(open(partial_path, encoding="utf-8"))
            done_chunks = set(pdata.get("done_chunks", []))
            for fx in pdata.get("fixes", []):
                fixes_by_id[int(fx["id"])] = fx
            log(f"[RESUME] {filename}: resuming with {len(done_chunks)}/{len(chunks)} chunks already done")
        except Exception:
            done_chunks = set()
            fixes_by_id = {}

    async with sem:
        if stop_event.is_set():
            return {"file": filename, "status": "skipped_quota"}

        log(f"[START] {filename}: {len(text_entries)} lines in {len(chunks)} chunk(s)")
        editor = agent(
            EDITOR_SYSTEM + f"\n\nAktuálně rediguješ soubor: {filename}.",
            role=f"Korektura {filename}",
            model="inherit",
        )
        errors = []
        try:
            for ci, chunk in enumerate(chunks, 1):
                if ci in done_chunks:
                    continue
                if stop_event.is_set():
                    return {
                        "file": filename,
                        "status": "paused_quota",
                        "done_chunks": len(done_chunks),
                        "total_chunks": len(chunks),
                    }
                raw_fixes, err = await run_chunk_with_fallback(
                    editor, filename, ci, len(chunks), chunk, tr, by_id
                )
                if err:
                    log(f"[WARN] {filename} chunk {ci}/{len(chunks)}: {err[:200]}")
                    errors.append(f"chunk {ci}: {err[:160]}")
                    if stop_event.is_set():
                        return {
                            "file": filename,
                            "status": "paused_quota",
                            "done_chunks": len(done_chunks),
                            "total_chunks": len(chunks),
                        }
                    continue

                valid_chunk_ids = {e["id"] for e in chunk}
                kept = 0
                for fx in raw_fixes:
                    fid = int(fx["id"])
                    if fid not in valid_chunk_ids:
                        continue
                    orig_e = by_id[fid]
                    old_cz = tr[fid]
                    new_cz = validate_fix(orig_e, old_cz, fx.get("cz", ""))
                    if new_cz is None:
                        continue
                    fixes_by_id[fid] = {
                        "id": fid,
                        "speaker": orig_e.get("speaker") or "Vypravěč",
                        "en": orig_e["en"],
                        "old_cz": old_cz,
                        "new_cz": new_cz,
                        "severity": fx.get("severity", "minor"),
                        "reason": fx.get("reason", ""),
                    }
                    kept += 1

                done_chunks.add(ci)
                with open(partial_path, "w", encoding="utf-8") as pf:
                    json.dump(
                        {
                            "file": filename,
                            "done_chunks": sorted(done_chunks),
                            "fixes": [fixes_by_id[k] for k in sorted(fixes_by_id)],
                        },
                        pf,
                        ensure_ascii=False,
                        indent=2,
                    )
                log(f"[CHUNK] {filename} {ci}/{len(chunks)}: {kept} fix(es)")
        finally:
            del editor

        all_fixes = [fixes_by_id[k] for k in sorted(fixes_by_id)]
        maj = sum(1 for x in all_fixes if x["severity"] == "major")
        mnr = sum(1 for x in all_fixes if x["severity"] == "minor")

        if len(done_chunks) == len(chunks):
            out_path = os.path.join(PROOFREAD_DIR, filename + ".json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(
                    {"file": filename, "total_lines": len(text_entries), "fixes": all_fixes},
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
            if os.path.exists(partial_path):
                os.remove(partial_path)
            log(f"[DONE] {filename}: {len(all_fixes)} fixes ({maj} major, {mnr} minor) / {len(text_entries)} lines")
            return {
                "file": filename,
                "status": "done",
                "total": len(text_entries),
                "fixes": len(all_fixes),
                "major": maj,
                "minor": mnr,
            }
        else:
            log(f"[INCOMPLETE] {filename}: {len(done_chunks)}/{len(chunks)} chunks done; errors={errors}")
            return {
                "file": filename,
                "status": "incomplete",
                "done_chunks": len(done_chunks),
                "total_chunks": len(chunks),
                "errors": errors,
            }

async def proofread_bundle(idx_bundle):
    b_idx, b_files = idx_bundle
    if stop_event.is_set():
        return {"bundle": b_idx, "files": b_files, "status": "skipped_quota"}

    file_data = {}
    sections = []
    total_lines = 0
    for fn in b_files:
        entries, tr = load_file_data(fn)
        file_data[fn] = (entries, tr, {e["id"]: e for e in entries})
        total_lines += len(entries)
        sections.append(format_scene_chunk(entries, tr, include_file=fn))

    async with sem:
        if stop_event.is_set():
            return {"bundle": b_idx, "files": b_files, "status": "skipped_quota"}

        label = f"Balíček {b_idx}/{len(bundles)} ({b_files[0]}..{b_files[-1]})"
        log(f"[START] {label}: {len(b_files)} files, {total_lines} lines")
        prompt = (
            EDITOR_SYSTEM
            + f"\n\nAktuálně rediguješ sadu menších souborů ({len(b_files)} souborů, celkem {total_lines} řádků).\n"
            + "Projdi všechny řádky a vrať přes `finish` POUZE řádky, které potřebují opravu — u každé opravy uveď přesný název souboru (`file`, např. `onik_tips_01.txt`) a `id`.\n\n"
            + "\n\n".join(sections)
        )
        try:
            res = await agent(
                prompt,
                schema=BUNDLE_SCHEMA,
                role=f"Korektura balíčku {b_idx}",
                model="inherit",
            )
        except BudgetExceeded:
            raise
        except Exception as exc:
            if is_quota_error(exc):
                stop_event.set()
                log(f"[QUOTA] Bundle {b_idx}: {exc}")
                return {"bundle": b_idx, "files": b_files, "status": "paused_quota"}
            log(f"[ERROR] Bundle {b_idx}: {exc}")
            return {"bundle": b_idx, "files": b_files, "status": "error", "error": str(exc)[:200]}

        per_file_fixes = {fn: {} for fn in b_files}
        for fx in res.get("fixes", []):
            fn = str(fx.get("file", "")).strip()
            if fn not in file_data:
                continue
            fid = int(fx["id"])
            entries, tr, by_id = file_data[fn]
            if fid not in by_id:
                continue
            orig_e = by_id[fid]
            old_cz = tr[fid]
            new_cz = validate_fix(orig_e, old_cz, fx.get("cz", ""))
            if new_cz is None:
                continue
            per_file_fixes[fn][fid] = {
                "id": fid,
                "speaker": orig_e.get("speaker") or "Vypravěč",
                "en": orig_e["en"],
                "old_cz": old_cz,
                "new_cz": new_cz,
                "severity": fx.get("severity", "minor"),
                "reason": fx.get("reason", ""),
            }

        tot_fixes = 0
        tot_maj = 0
        tot_mnr = 0
        for fn in b_files:
            entries, _, _ = file_data[fn]
            flist = [per_file_fixes[fn][k] for k in sorted(per_file_fixes[fn])]
            out_path = os.path.join(PROOFREAD_DIR, fn + ".json")
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(
                    {"file": fn, "total_lines": len(entries), "fixes": flist},
                    f,
                    ensure_ascii=False,
                    indent=2,
                )
            tot_fixes += len(flist)
            tot_maj += sum(1 for x in flist if x["severity"] == "major")
            tot_mnr += sum(1 for x in flist if x["severity"] == "minor")

        log(f"[DONE] {label}: {tot_fixes} fixes ({tot_maj} major, {tot_mnr} minor) / {total_lines} lines")
        return {
            "bundle": b_idx,
            "status": "done",
            "files_count": len(b_files),
            "total": total_lines,
            "fixes": tot_fixes,
            "major": tot_maj,
            "minor": tot_mnr,
        }

all_results = {"skipped": skipped, "big": [], "bundles": []}

if todo_big:
    phase("Main Chapters & Omake Literary Proofread")
    all_results["big"] = await parallel(todo_big, proofread_big_file)

if bundles and not stop_event.is_set():
    phase("Tips, System & 07th-Mod Branch Proofread")
    all_results["bundles"] = await parallel(list(enumerate(bundles, 1)), proofread_bundle)

log("Tokens used:", tokens_used())
print(json.dumps(all_results, ensure_ascii=False, indent=2))
