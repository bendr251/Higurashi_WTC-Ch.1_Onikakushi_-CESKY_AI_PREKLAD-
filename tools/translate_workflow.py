import os
import re
import json
import asyncio

WORK_ROOT = r"E:\Higurashi Překlad\Překlad"
EXTRACTED_DIR = os.path.join(WORK_ROOT, "work", "extracted")
TRANSLATED_DIR = os.path.join(WORK_ROOT, "work", "translated")
GLOSSARY_PATH = os.path.join(WORK_ROOT, "GLOSAR_A_STYL.md")
GLYPHS_CACHE = os.path.join(WORK_ROOT, "tools", "allowed_glyphs.json")

os.makedirs(TRANSLATED_DIR, exist_ok=True)

with open(GLOSSARY_PATH, "r", encoding="utf-8") as f:
    GLOSSARY_TEXT = f.read()

with open(GLYPHS_CACHE, "r", encoding="utf-8") as f:
    ALLOWED_GLYPHS = set(json.load(f))

TAG_RE = re.compile(r"</?(?:color|size|i|b)(?:=[^>]*)?>")

CHUNK_SCHEMA = {
    "type": "object",
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "cz": {"type": "string"},
                },
                "required": ["id", "cz"],
            },
        }
    },
    "required": ["items"],
}

def sanitize_text(s):
    replacements = {
        "\u201e": '"',
        "\u201c": '"',
        "\u201d": '"',
        "\u2019": "'",
        "\u2018": "'",
        "\u2013": "-",
        "\u00a0": " ",
        "\u200b": "",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s

def check_chunk(expected_entries, result_dict):
    problems = []
    for e in expected_entries:
        eid = e["id"]
        en = e["en"]
        if eid not in result_dict:
            problems.append(f"id {eid}: MISSING")
            continue
        cz = sanitize_text(str(result_dict[eid]))
        if not cz.strip():
            problems.append(f"id {eid}: EMPTY")
            continue
        if e["type"] == "text" and en.startswith(" ") and not cz.startswith(" "):
            cz = " " + cz
        result_dict[eid] = cz
        bad = sorted({c for c in cz if ord(c) not in ALLOWED_GLYPHS})
        if bad:
            problems.append(f"id {eid}: unsupported glyphs {bad}")
        en_tags = TAG_RE.findall(en)
        cz_tags = TAG_RE.findall(cz)
        if en_tags != cz_tags:
            problems.append(f"id {eid}: rich-text tag mismatch EN={en_tags} CZ={cz_tags}")
    return problems

def format_chunk_for_prompt(entries, prev_context=None, include_jp=True):
    lines = []
    if prev_context:
        lines.append("=== PŘEDCHOZÍ KONTEXT (NEpřekládej znovu, jen pro návaznost) ===")
        for pc in prev_context:
            spk = f"[{pc['speaker']}] " if pc.get("speaker") else ""
            lines.append(f"  (id {pc['id']}) {spk}CZ: {pc['cz']}")
        lines.append("")
    lines.append("=== ŘÁDKY K PŘEKLADU ===")
    for e in entries:
        spk = e.get("speaker") or "Vypravěč"
        flag = e.get("flag") or ""
        lead_space = " [ZAČÍNÁ MEZEROU!]" if e["en"].startswith(" ") else ""
        lines.append(f"ID {e['id']} | Mluvčí: {spk} | Flag: {flag}{lead_space}")
        if include_jp and e.get("jp"):
            lines.append(f"  JP: {e['jp']}")
        lines.append(f"  EN: {e['en']}")
    return "\n".join(lines)

def is_file_already_valid(filename):
    tr_path = os.path.join(TRANSLATED_DIR, filename + ".json")
    ext_path = os.path.join(EXTRACTED_DIR, filename + ".json")
    if not os.path.exists(tr_path) or not os.path.exists(ext_path):
        return False
    try:
        with open(ext_path, "r", encoding="utf-8") as f:
            ext = json.load(f)
        with open(tr_path, "r", encoding="utf-8") as f:
            tr = {int(k): v for k, v in json.load(f).items()}
        text_entries = [e for e in ext["entries"] if e["type"] != "speaker"]
        return len(check_chunk(text_entries, tr)) == 0
    except Exception:
        return False

def save_partial(filename, translated_map):
    part_path = os.path.join(TRANSLATED_DIR, filename + ".partial.json")
    tmp_path = part_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump({str(k): v for k, v in sorted(translated_map.items())}, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, part_path)

def load_partial(filename):
    part_path = os.path.join(TRANSLATED_DIR, filename + ".partial.json")
    if os.path.exists(part_path):
        try:
            with open(part_path, "r", encoding="utf-8") as f:
                return {int(k): v for k, v in json.load(f).items()}
        except Exception:
            return {}
    return {}

SYSTEM_INSTRUCTIONS = f"""Jsi profesionální literární překladatel klasické japonské mysteriózní vizuální novely (Higurashi When They Cry Hou - Ch.1 Onikakushi, 07th-Mod) z angličtiny a japonštiny do češtiny pro oficiální lokalizaci hry.

STRIKTNÍ PRAVIDLA:
1. NEVOLEJ ŽÁDNÉ NÁSTROJE kromě `finish`! Veškerý text máš přímo v zadání. Okamžitě přelož zadané řádky a odevzdej výsledek přes `finish`.
2. Každé zadané `id` musí být ve výstupním poli `items` přesně jednou s překladem v `cz`.
3. DŮKLADNĚ DODRŽUJ GLOSÁŘ A STYL NÍŽE!
   - Rovné uvozovky `"` pro přímou řeč (NIKDY dolní české uvozovky `„`, font je nepodporuje!).
   - Pokud EN řetězec začíná mezerou (`[ZAČÍNÁ MEZEROU!]`), tvůj `cz` překlad MUSÍ také začínat mezerou `" "`.
   - Zachovej rozdělení vět a uvozovek přesně podle fragmentů (`Line_Continue`, `Line_WaitForInput`, `Line_Normal`).
   - Zachovej všechny tagy `<color=...>`, `</color>`, `<size=...>`, `<i>`, `<b>`, `\\n` beze změny.
   - Vždy porovnej EN i JP: z JP ber přesné honorifiky (`-kun`, `-chan`, `-san`, `-sama`, `-sensei`), rod a tykání/vykání!

--- GLOSÁŘ A PŘEKLADOVÁ PRAVIDLA ---
{GLOSSARY_TEXT}
"""

files_to_translate = args.get("files", [])
chunk_size = int(args.get("chunk_size", 100))
concurrency = int(args.get("concurrency", 6))
model_tier = args.get("model", "inherit")

sem = asyncio.Semaphore(concurrency)

async def translate_subchunk_fresh(filename, entries, include_jp=True):
    """Fallback fresh single-turn agent for a small subchunk if stateful agent hits a transient/filter issue."""
    prompt = (
        SYSTEM_INSTRUCTIONS
        + f"\n\nLokalizace fiktivního literárního textu ze souboru `{filename}` ({len(entries)} řádků). "
        f"Vrať přesně {len(entries)} položek v poli `items` přes `finish`.\n\n"
        + format_chunk_for_prompt(entries, prev_context=None, include_jp=include_jp)
    )
    res = await agent(prompt, CHUNK_SCHEMA, role=f"Fallback {filename}", model=model_tier)
    chunk_map = {int(it["id"]): it["cz"] for it in res.get("items", [])}
    problems = check_chunk(entries, chunk_map)
    if problems:
        raise RuntimeError(f"Fallback validation failed: {problems[:5]}")
    return chunk_map

async def translate_one_file(filename):
    if is_file_already_valid(filename):
        log(f"[SKIP] {filename} already translated & valid")
        return {"file": filename, "status": "skipped", "count": 0}

    ext_path = os.path.join(EXTRACTED_DIR, filename + ".json")
    with open(ext_path, "r", encoding="utf-8") as f:
        ext = json.load(f)

    text_entries = [e for e in ext["entries"] if e["type"] != "speaker"]
    if not text_entries:
        tr_path = os.path.join(TRANSLATED_DIR, filename + ".json")
        with open(tr_path, "w", encoding="utf-8") as f:
            json.dump({}, f)
        return {"file": filename, "status": "empty", "count": 0}

    chunks = [text_entries[i : i + chunk_size] for i in range(0, len(text_entries), chunk_size)]
    translated_map = load_partial(filename)
    failed_ids = []

    async with sem:
        log(f"[START] {filename}: {len(text_entries)} lines in {len(chunks)} chunk(s) (resumed {len(translated_map)})")
        translator = None
        prev_ctx = []

        try:
            for c_idx, chunk in enumerate(chunks, 1):
                # Skip chunk if all its IDs are already valid in partial checkpoint
                if len(check_chunk(chunk, translated_map)) == 0:
                    prev_ctx = [
                        {"id": e["id"], "speaker": e.get("speaker"), "cz": translated_map[e["id"]]}
                        for e in chunk[-5:]
                    ]
                    log(f"[RESUME] {filename} {c_idx}/{len(chunks)} already cached")
                    continue

                if translator is None:
                    translator = agent(
                        SYSTEM_INSTRUCTIONS + f"\n\nAktuálně překládáš soubor: {filename}. Udržuj jednotný styl, návaznost děje i mluvu postav napříč celým souborem.",
                        role=f"Překlad {filename}",
                        model=model_tier,
                    )

                prompt = (
                    f"Přelož část {c_idx}/{len(chunks)} souboru `{filename}` ({len(chunk)} řádků). "
                    f"Vrať přesně {len(chunk)} položek v poli `items` pomocí nástroje `finish`.\n\n"
                    + format_chunk_for_prompt(chunk, prev_ctx if prev_ctx else None)
                )

                chunk_map = None
                try:
                    res = await translator(prompt, CHUNK_SCHEMA)
                    chunk_map = {int(it["id"]): it["cz"] for it in res.get("items", [])}
                    problems = check_chunk(chunk, chunk_map)

                    attempt = 0
                    while problems and attempt < 2:
                        attempt += 1
                        bad_ids = set()
                        for p in problems:
                            m = re.match(r"id (\d+):", p)
                            if m:
                                bad_ids.add(int(m.group(1)))
                        retry_entries = [e for e in chunk if e["id"] in bad_ids]
                        log(f"[REPAIR] {filename} chunk {c_idx} attempt {attempt}: {len(problems)} issue(s)")
                        fix_prompt = (
                            f"Oprav prosím následující chyby v překladu ({'; '.join(problems[:15])}). "
                            f"Vrať opravené položky pro tato ID přes `finish`:\n\n"
                            + format_chunk_for_prompt(retry_entries)
                        )
                        res2 = await translator(fix_prompt, CHUNK_SCHEMA)
                        for it in res2.get("items", []):
                            chunk_map[int(it["id"])] = it["cz"]
                        problems = check_chunk(chunk, chunk_map)

                    if problems:
                        raise RuntimeError(f"Validation failed after repairs: {problems[:5]}")
                except Exception as exc:
                    err_str = str(exc)
                    # Never split or spam retries on quota / rate-limit errors!
                    if any(k in err_str for k in ("ResourceExhausted", "429", "quota", "Quota")):
                        log(f"[QUOTA_STOP] {filename} chunk {c_idx}: {err_str[:160]}")
                        save_partial(filename, translated_map)
                        for rem_c in chunks[c_idx - 1:]:
                            for e in rem_c:
                                if e["id"] not in translated_map:
                                    failed_ids.append(e["id"])
                        break

                    log(f"[FALLBACK] {filename} chunk {c_idx} error: {err_str[:180]} -> splitting into subchunks")
                    del translator
                    translator = None
                    chunk_map = {}
                    for si in range(0, len(chunk), 25):
                        sub = chunk[si : si + 25]
                        try:
                            sub_res = await translate_subchunk_fresh(filename, sub, include_jp=True)
                            chunk_map.update(sub_res)
                        except Exception as s_exc:
                            if any(k in str(s_exc) for k in ("ResourceExhausted", "429", "quota", "Quota")):
                                log(f"[QUOTA_STOP] {filename} subchunk: {str(s_exc)[:140]}")
                                for e in sub:
                                    failed_ids.append(e["id"])
                                break
                            for mi in range(0, len(sub), 5):
                                micro = sub[mi : mi + 5]
                                try:
                                    m_res = await translate_subchunk_fresh(filename, micro, include_jp=False)
                                    chunk_map.update(m_res)
                                except Exception as m_exc:
                                    log(f"[NEEDS_MANUAL] {filename} ids {[e['id'] for e in micro]}: {str(m_exc)[:120]}")
                                    for e in micro:
                                        failed_ids.append(e["id"])

                for e in chunk:
                    if e["id"] in chunk_map:
                        translated_map[e["id"]] = chunk_map[e["id"]]

                save_partial(filename, translated_map)

                prev_ctx = [
                    {"id": e["id"], "speaker": e.get("speaker"), "cz": translated_map[e["id"]]}
                    for e in chunk[-5:] if e["id"] in translated_map
                ]
                log(f"[CHUNK] {filename} {c_idx}/{len(chunks)} saved ({len(translated_map)}/{len(text_entries)})")
        finally:
            try:
                del translator
            except Exception:
                pass

        if failed_ids:
            log(f"[PARTIAL] {filename}: {len(translated_map)}/{len(text_entries)} translated, {len(failed_ids)} ids need manual review: {failed_ids}")
            return {"file": filename, "status": "partial", "count": len(translated_map), "failed_ids": failed_ids}

        # Finalize full file atomically
        tr_path = os.path.join(TRANSLATED_DIR, filename + ".json")
        tmp_path = tr_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in sorted(translated_map.items())}, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, tr_path)
        part_path = os.path.join(TRANSLATED_DIR, filename + ".partial.json")
        if os.path.exists(part_path):
            os.remove(part_path)
        log(f"[DONE] {filename}: {len(translated_map)} lines saved & validated!")
        return {"file": filename, "status": "done", "count": len(translated_map)}

phase(args.get("phase_name", "Translating batch"))
results = await parallel(files_to_translate, translate_one_file)
done_cnt = sum(r["count"] for r in results)
partials = [r for r in results if r["status"] == "partial"]
log(f"Batch complete! Files: {len(results)}, translated lines: {done_cnt}, partial files: {len(partials)}")
print(json.dumps(results, ensure_ascii=False, indent=2))
