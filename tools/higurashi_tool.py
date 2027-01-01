#!/usr/bin/env python3
"""
Deterministic Extractor, Injector & Validator for Higurashi When They Cry Hou (07th-Mod).
Never modifies game code, comments, Japanese lines, voice calls, or timing commands.
Always injects from clean backup_original/Update/*.txt into the game's Update/*.txt.
"""

import os
import re
import sys
import json
import glob
import struct

WORK_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_DIR = os.environ.get("HIGURASHI_GAME_DIR", r"E:\Higurashi Překlad\Higurashi When They Cry")
DATA_DIR = os.path.join(GAME_DIR, "HigurashiEp01_Data")
GAME_UPDATE_DIR = os.path.join(DATA_DIR, "StreamingAssets", "Update")
GAME_COMPILED_DIR = os.path.join(DATA_DIR, "StreamingAssets", "CompiledUpdateScripts")

BACKUP_UPDATE_DIR = os.path.join(WORK_ROOT, "backup_original", "Update")
EXTRACTED_DIR = os.path.join(WORK_ROOT, "work", "extracted")
TRANSLATED_DIR = os.path.join(WORK_ROOT, "work", "translated")
TOOLS_DIR = os.path.join(WORK_ROOT, "tools")
GLYPHS_CACHE = os.path.join(TOOLS_DIR, "allowed_glyphs.json")

SPEAKER_MAP = {
    "<color=#956f6e>Keiichi</color>": "<color=#956f6e>Keiichi</color>",
    "<color=#f0953d>Rena</color>": "<color=#f0953d>Rena</color>",
    "<color=#5ec69a>Mion</color>": "<color=#5ec69a>Mion</color>",
    "<color=#a59da9>Ooishi</color>": "<color=#a59da9>Ooishi</color>",
    "<color=#fcdb77>Satoko</color>": "<color=#fcdb77>Satoko</color>",
    "<color=#6972c1>Rika</color>": "<color=#6972c1>Rika</color>",
    "<color=#945c44>Tomitake</color>": "<color=#945c44>Tomitake</color>",
    "<color=#8f6d8f>Kumagai</color>": "<color=#8f6d8f>Kumagai</color>",
    "<color=#68aee5>Chie</color>": "<color=#68aee5>Chie</color>",
    "<color=#f5e6d3>Takasugi</color>": "<color=#f5e6d3>Takasugi</color>",
    "<color=#f5e6d3>Keiichi's mom</color>": "<color=#f5e6d3>Keiichiho máma</color>",
    "<color=#f5e6d3>Keiichi's dad</color>": "<color=#f5e6d3>Keiichiho táta</color>",
    "<color=#f5e6d3>Middle-Aged Man</color>": "<color=#f5e6d3>Muž středního věku</color>",
    "<color=#f5e6d3>Forensic Investigator</color>": "<color=#f5e6d3>Soudní znalec</color>",
    "<color=#f5e6d3>Girl</color>": "<color=#f5e6d3>Dívka</color>",
    "<color=#f5e6d3>Woman</color>": "<color=#f5e6d3>Žena</color>",
    "<color=#f5e6d3>Villager</color>": "<color=#f5e6d3>Vesničan</color>",
    "<color=#f5e6d3>Festival Stall</color>": "<color=#f5e6d3>Stánkař</color>",
    "<color=#f5e6d3>Reporter</color>": "<color=#f5e6d3>Reportér</color>",
    "<color=#f5e6d3>Professor</color>": "<color=#f5e6d3>Profesor</color>",
    "<color=#f5e6d3>Gallery</color>": "<color=#f5e6d3>Diváci</color>",
    "<color=#f0953d>Rena</color> & <color=#5ec69a>Mion</color>": "<color=#f0953d>Rena</color> a <color=#5ec69a>Mion</color>",
    "<color=#f5e6d3>Doctor</color>": "<color=#f5e6d3>Doktor</color>",
    "<color=#f5e6d3>Man</color>": "<color=#f5e6d3>Muž</color>",
    "<color=#f5e6d3>Detective</color>": "<color=#f5e6d3>Detektiv</color>",
    "<color=#f5e6d3>Okinomiya PS</color>": "<color=#f5e6d3>Policie Okinomiya</color>",
    "<color=#f5e6d3>Principal</color>": "<color=#f5e6d3>Ředitel</color>",
    "<color=#f5e6d3>Keiichi and others</color>": "<color=#f5e6d3>Keiichi a ostatní</color>",
    "<color=#f5e6d3>Club Members</color>": "<color=#f5e6d3>Členové klubu</color>",
    "<color=#f5e6d3>Nurse</color>": "<color=#f5e6d3>Zdravotní sestra</color>",
    "<color=#f5e6d3>Waitress</color>": "<color=#f5e6d3>Servírka</color>",
}


def load_allowed_glyphs():
    """Extract and cache the intersection of glyph codepoints in msgothic_2 SDF and DejaVuSans SDF."""
    if os.path.exists(GLYPHS_CACHE):
        with open(GLYPHS_CACHE, "r", encoding="utf-8") as f:
            return set(json.load(f))

    def read_table(asset_fn, offset):
        with open(os.path.join(DATA_DIR, asset_fn), "rb") as f:
            b = f.read()
        ids = set()
        cur = offset
        while cur + 32 <= len(b):
            gid, = struct.unpack_from("<I", b, cur)
            x, y, w, h = struct.unpack_from("<4f", b, cur + 4)
            if 0 <= gid < 0x10000 and -1000 <= x <= 8192 and -1000 <= y <= 8192 and 0 <= w <= 2048 and 0 <= h <= 2048:
                ids.add(gid)
                cur += 32
            else:
                break
        return ids

    g1 = read_table("resources.assets", 22512452)       # DejaVuSans SDF
    g2 = read_table("sharedassets0.assets", 86061952)   # msgothic_2 SDF (PT Sans)
    allowed = (g1 & g2) | {9, 10, 13, 32}
    with open(GLYPHS_CACHE, "w", encoding="utf-8") as f:
        json.dump(sorted(allowed), f)
    return allowed


def sanitize_text(s):
    """Replace glyphs missing from the SDF font atlas with visually clean supported equivalents."""
    replacements = {
        "\u201e": '"',   # „ -> "
        "\u201c": '"',   # “ -> "
        "\u201d": '"',   # ” -> "
        "\u2019": "'",   # ’ -> '
        "\u2018": "'",   # ‘ -> '
        "\u2013": "-",   # – -> -
        "\u00a0": " ",   # NBSP -> space
        "\u200b": "",    # zero-width space
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return s


def c_unescape(raw):
    """Unescape C/Buriko string literal inner content (between quotes)."""
    out = []
    i = 0
    n = len(raw)
    while i < n:
        if raw[i] == "\\" and i + 1 < n:
            nxt = raw[i + 1]
            if nxt == '"':
                out.append('"')
            elif nxt == "\\":
                out.append("\\")
            elif nxt == "n":
                out.append("\n")
            elif nxt == "r":
                out.append("\r")
            elif nxt == "t":
                out.append("\t")
            else:
                out.append("\\" + nxt)
            i += 2
        else:
            out.append(raw[i])
            i += 1
    return "".join(out)


def c_escape(text, preserve_raw_newlines=False):
    """Escape text for a C/Buriko string literal (inner content, without outer quotes)."""
    out = []
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\n" if preserve_raw_newlines else "\\n")
        elif ch == "\r":
            out.append("\r" if preserve_raw_newlines else "")
        elif ch == "\t":
            out.append("\t" if preserve_raw_newlines else "\\t")
        else:
            out.append(ch)
    return "".join(out)


def tokenize_script(src):
    """
    Scan Buriko script source and yield tokens:
      ('IDENT', text, start, end)
      ('STR', inner_raw, start, end)  # start..end includes outer quotes
      ('SYM', ch, start, end)
    Comments (// and /* */) and whitespace are skipped.
    """
    tokens = []
    i = 0
    n = len(src)
    while i < n:
        c = src[i]
        if c in " \t\r\n":
            i += 1
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "/":
            i += 2
            while i < n and src[i] != "\n":
                i += 1
            continue
        if c == "/" and i + 1 < n and src[i + 1] == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                i += 1
            i += 2
            continue
        if c == '"':
            start = i
            i += 1
            while i < n:
                if src[i] == "\\" and i + 1 < n:
                    i += 2
                elif src[i] == '"':
                    i += 1
                    break
                else:
                    i += 1
            tokens.append(("STR", src[start + 1 : i - 1], start, i))
            continue
        if c.isalpha() or c == "_":
            start = i
            i += 1
            while i < n and (src[i].isalnum() or src[i] == "_"):
                i += 1
            tokens.append(("IDENT", src[start:i], start, i))
            continue
        if c.isdigit():
            start = i
            i += 1
            while i < n and (src[i].isalnum() or c == "."):
                i += 1
            tokens.append(("NUM", src[start:i], start, i))
            continue
        tokens.append(("SYM", c, i, i + 1))
        i += 1
    return tokens


def parse_call_args(tokens, lparen_idx):
    """Given index of '(' token, return (list_of_arg_token_lists, rparen_idx)."""
    args = []
    cur = []
    depth = 1
    i = lparen_idx + 1
    n = len(tokens)
    while i < n and depth > 0:
        tok = tokens[i]
        if tok[0] == "SYM" and tok[1] == "(":
            depth += 1
            cur.append(tok)
        elif tok[0] == "SYM" and tok[1] == ")":
            depth -= 1
            if depth == 0:
                if cur:
                    args.append(cur)
                return args, i
            cur.append(tok)
        elif tok[0] == "SYM" and tok[1] == "," and depth == 1:
            args.append(cur)
            cur = []
        else:
            cur.append(tok)
        i += 1
    return args, i


def single_str_token(arg_toks):
    if len(arg_toks) == 1 and arg_toks[0][0] == "STR":
        return arg_toks[0]
    return None


def extract_file(filepath):
    """Extract all translatable entries from a single .txt script."""
    with open(filepath, "r", encoding="utf-8-sig") as f:
        src = f.read()

    # Check if file had UTF-8 BOM
    with open(filepath, "rb") as fb:
        has_bom = fb.read(3) == b"\xef\xbb\xbf"

    tokens = tokenize_script(src)
    entries = []
    current_speaker = None
    in_en_lang_branch = False

    i = 0
    n = len(tokens)
    while i < n:
        tok = tokens[i]

        # Track ClearMessage() to reset speaker context
        if tok[0] == "IDENT" and tok[1] == "ClearMessage":
            current_speaker = None

        # Track GLanguage == 1 branch in &opening.txt for Select items
        if tok[0] == "IDENT" and tok[1] == "GLanguage":
            if i + 3 < n and tokens[i + 2][1] == "=" and tokens[i + 3][1] == "=":
                pass
            # Look ahead briefly for '1'
            window = [t[1] for t in tokens[i : min(n, i + 6)]]
            if "1" in window:
                in_en_lang_branch = True
        if tok[0] == "IDENT" and tok[1] == "else":
            in_en_lang_branch = False

        # Item[N] = "..." inside English branch (&opening.txt)
        if in_en_lang_branch and tok[0] == "IDENT" and tok[1] == "Item":
            # Pattern: Item [ N ] = STR
            if i + 5 < n and tokens[i + 1][1] == "[" and tokens[i + 3][1] == "]" and tokens[i + 4][1] == "=" and tokens[i + 5][0] == "STR":
                st = tokens[i + 5]
                entries.append({
                    "id": len(entries),
                    "type": "select",
                    "speaker": None,
                    "jp": "",
                    "en": c_unescape(st[1]),
                    "flag": "SelectItem",
                    "span": [st[2], st[3]],
                    "raw_newlines": "\n" in st[1],
                })
                i += 6
                continue

        if tok[0] == "IDENT" and i + 1 < n and tokens[i + 1][0] == "SYM" and tokens[i + 1][1] == "(":
            fn = tok[1]
            args, rparen = parse_call_args(tokens, i + 1)

            if fn == "OutputLine" and len(args) >= 4:
                jp_name_tok = single_str_token(args[0])
                jp_text_tok = single_str_token(args[1])
                en_name_tok = single_str_token(args[2])
                en_text_tok = single_str_token(args[3])
                flag_str = "".join(t[1] for t in args[4]) if len(args) >= 5 else ""

                if en_name_tok is not None and en_name_tok[1] != "":
                    en_name = c_unescape(en_name_tok[1])
                    jp_name = c_unescape(jp_name_tok[1]) if jp_name_tok else ""
                    # Strip color tags for readable speaker context
                    plain_spk = re.sub(r"<[^>]+>", "", en_name).strip()
                    current_speaker = plain_spk
                    entries.append({
                        "id": len(entries),
                        "type": "speaker",
                        "speaker": plain_spk,
                        "jp": jp_name,
                        "en": en_name,
                        "flag": flag_str,
                        "span": [en_name_tok[2], en_name_tok[3]],
                        "raw_newlines": "\n" in en_name_tok[1],
                    })

                if en_text_tok is not None and en_text_tok[1] != "":
                    en_text = c_unescape(en_text_tok[1])
                    jp_text = c_unescape(jp_text_tok[1]) if jp_text_tok else ""
                    if en_text.strip() != "":
                        entries.append({
                            "id": len(entries),
                            "type": "text",
                            "speaker": current_speaker,
                            "jp": jp_text,
                            "en": en_text,
                            "flag": flag_str,
                            "span": [en_text_tok[2], en_text_tok[3]],
                            "raw_newlines": "\n" in en_text_tok[1],
                        })

                i = rparen + 1
                continue

            elif fn == "SavePoint" and len(args) >= 2:
                jp_tok = single_str_token(args[0])
                en_tok = single_str_token(args[1])
                if en_tok is not None:
                    entries.append({
                        "id": len(entries),
                        "type": "savepoint",
                        "speaker": None,
                        "jp": c_unescape(jp_tok[1]) if jp_tok else "",
                        "en": c_unescape(en_tok[1]),
                        "flag": "SavePoint",
                        "span": [en_tok[2], en_tok[3]],
                        "raw_newlines": "\n" in en_tok[1],
                    })
                i = rparen + 1
                continue

            elif fn in ("ModAddArtset", "ModAddBGMset", "ModAddSEset") and len(args) >= 2:
                en_tok = single_str_token(args[0])
                jp_tok = single_str_token(args[1])
                if en_tok is not None:
                    entries.append({
                        "id": len(entries),
                        "type": "mod_ui",
                        "speaker": None,
                        "jp": c_unescape(jp_tok[1]) if jp_tok else "",
                        "en": c_unescape(en_tok[1]),
                        "flag": fn,
                        "span": [en_tok[2], en_tok[3]],
                        "raw_newlines": "\n" in en_tok[1],
                    })
                i = rparen + 1
                continue

            elif fn == "ModAddAudioset" and len(args) >= 4:
                en_name = single_str_token(args[0])
                en_desc = single_str_token(args[1])
                for lbl, tk in [("ModAddAudioset_name", en_name), ("ModAddAudioset_desc", en_desc)]:
                    if tk is not None:
                        entries.append({
                            "id": len(entries),
                            "type": "mod_ui",
                            "speaker": None,
                            "jp": "",
                            "en": c_unescape(tk[1]),
                            "flag": lbl,
                            "span": [tk[2], tk[3]],
                            "raw_newlines": "\n" in tk[1],
                        })
                i = rparen + 1
                continue

            elif fn == "OutputLineAll" and len(args) >= 2:
                # Sanity check: warn if any alphabetic English text appears in OutputLineAll
                for arg in args[:2]:
                    st = single_str_token(arg)
                    if st and re.search(r"[A-Za-z]{2,}", st[1]):
                        print(f"[WARN] OutputLineAll with letters in {os.path.basename(filepath)}: {st[1][:60]}")

        i += 1

    return {
        "file": os.path.basename(filepath),
        "has_bom": has_bom,
        "total_entries": len(entries),
        "text_entries": sum(1 for e in entries if e["type"] != "speaker"),
        "speaker_entries": sum(1 for e in entries if e["type"] == "speaker"),
        "entries": entries,
    }


def cmd_extract_all():
    os.makedirs(EXTRACTED_DIR, exist_ok=True)
    files = sorted(os.path.join(BACKUP_UPDATE_DIR, fn) for fn in os.listdir(BACKUP_UPDATE_DIR) if fn.endswith(".txt"))
    manifest = []
    tot_text = 0
    tot_spk = 0
    unmapped_speakers = set()

    for fp in files:
        data = extract_file(fp)
        out_path = os.path.join(EXTRACTED_DIR, data["file"] + ".json")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        tot_text += data["text_entries"]
        tot_spk += data["speaker_entries"]
        for e in data["entries"]:
            if e["type"] == "speaker" and e["en"] not in SPEAKER_MAP:
                unmapped_speakers.add(e["en"])
        manifest.append({
            "file": data["file"],
            "total": data["total_entries"],
            "text": data["text_entries"],
            "speakers": data["speaker_entries"],
        })

    manifest_path = os.path.join(WORK_ROOT, "work", "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"Extracted {len(files)} files -> {tot_text} text/ui entries + {tot_spk} speaker tags.")
    if unmapped_speakers:
        print("UNMAPPED SPEAKERS:", unmapped_speakers)
    else:
        print("All speaker tags are 100% mapped in SPEAKER_MAP!")


def validate_translation(filename, auto_fix_glyphs=False):
    """Validate a translated JSON file against its extracted original."""
    ext_path = os.path.join(EXTRACTED_DIR, filename + ".json")
    tr_path = os.path.join(TRANSLATED_DIR, filename + ".json")
    if not os.path.exists(ext_path):
        return [f"Missing extracted file: {ext_path}"]
    if not os.path.exists(tr_path):
        return [f"Missing translated file: {tr_path}"]

    with open(ext_path, "r", encoding="utf-8") as f:
        ext = json.load(f)
    with open(tr_path, "r", encoding="utf-8") as f:
        tr_map = json.load(f)

    # Support either {"translations": {"0": "..."}} or {"0": "..."} or list [{"id": 0, "cz": "..."}]
    if isinstance(tr_map, dict) and "translations" in tr_map:
        tr_dict = {int(k): v for k, v in tr_map["translations"].items()}
    elif isinstance(tr_map, dict):
        tr_dict = {int(k): v for k, v in tr_map.items()}
    elif isinstance(tr_map, list):
        tr_dict = {int(item["id"]): item["cz"] for item in tr_map}
    else:
        return [f"Unsupported translation JSON format in {tr_path}"]

    allowed = load_allowed_glyphs()
    errors = []
    warnings = []
    modified = False

    tag_re = re.compile(r"</?(?:color|size|i|b)(?:=[^>]*)?>")

    for e in ext["entries"]:
        eid = e["id"]
        etype = e["type"]
        en = e["en"]

        if etype == "speaker":
            cz = tr_dict.get(eid, SPEAKER_MAP.get(en))
            if cz is None:
                errors.append(f"[{filename} #{eid}] Missing speaker mapping for: {en}")
                continue
        else:
            if eid not in tr_dict:
                errors.append(f"[{filename} #{eid}] Missing translation for EN: {en[:60]}")
                continue
            cz = tr_dict[eid]

        if not isinstance(cz, str) or cz.strip() == "":
            errors.append(f"[{filename} #{eid}] Empty translation for EN: {en[:60]}")
            continue

        if auto_fix_glyphs:
            fixed = sanitize_text(cz)
            if fixed != cz:
                cz = fixed
                tr_dict[eid] = cz
                modified = True

        # Check unsupported glyphs
        bad_chars = sorted({c for c in cz if ord(c) not in allowed})
        if bad_chars:
            errors.append(f"[{filename} #{eid}] Unsupported font glyph(s) {bad_chars} in: {cz[:80]}")

        # Check leading space preservation for continuation lines
        if etype == "text" and en.startswith(" ") and not cz.startswith(" "):
            if auto_fix_glyphs:
                cz = " " + cz
                tr_dict[eid] = cz
                modified = True
            else:
                warnings.append(f"[{filename} #{eid}] Missing leading space (EN starts with space): EN={en[:40]!r} CZ={cz[:40]!r}")

        # Check rich-text tag preservation
        en_tags = tag_re.findall(en)
        cz_tags = tag_re.findall(cz)
        if en_tags != cz_tags:
            errors.append(f"[{filename} #{eid}] Rich-text tag mismatch: EN={en_tags} vs CZ={cz_tags}")

        # Check dialogue quote parity (only for single-quote start/end consistency)
        if etype == "text":
            en_s = en.lstrip()
            cz_s = cz.lstrip()
            if en_s.startswith('"') and not cz_s.startswith('"'):
                warnings.append(f"[{filename} #{eid}] EN starts with quote, CZ does not: CZ={cz[:50]!r}")
            if en.rstrip().endswith('"') and not cz.rstrip().endswith('"'):
                warnings.append(f"[{filename} #{eid}] EN ends with quote, CZ does not: CZ={cz[-50:]!r}")

    if auto_fix_glyphs and modified:
        with open(tr_path, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in sorted(tr_dict.items())}, f, ensure_ascii=False, indent=2)

    return errors, warnings


def inject_file(filename, dry_run=False):
    """Inject validated translations from clean backup into game's StreamingAssets/Update/."""
    ext_path = os.path.join(EXTRACTED_DIR, filename + ".json")
    tr_path = os.path.join(TRANSLATED_DIR, filename + ".json")
    orig_path = os.path.join(BACKUP_UPDATE_DIR, filename)
    out_path = os.path.join(GAME_UPDATE_DIR, filename)

    with open(ext_path, "r", encoding="utf-8") as f:
        ext = json.load(f)

    # Files with 0 entries (like dummy.txt): copy untouched
    if ext["total_entries"] == 0:
        if not dry_run:
            with open(orig_path, "rb") as fi, open(out_path, "wb") as fo:
                fo.write(fi.read())
        return True, 0

    errors, warnings = validate_translation(filename, auto_fix_glyphs=True)
    if errors:
        print(f"[ERROR] Validation failed for {filename} ({len(errors)} errors):")
        for err in errors[:20]:
            print("  ", err)
        return False, 0

    with open(tr_path, "r", encoding="utf-8") as f:
        tr_raw = json.load(f)
    if isinstance(tr_raw, dict) and "translations" in tr_raw:
        tr_dict = {int(k): v for k, v in tr_raw["translations"].items()}
    elif isinstance(tr_raw, dict):
        tr_dict = {int(k): v for k, v in tr_raw.items()}
    else:
        tr_dict = {int(item["id"]): item["cz"] for item in tr_raw}

    with open(orig_path, "r", encoding="utf-8-sig") as f:
        src = f.read()

    # Replace spans in reverse order so character offsets remain exact
    replacements = []
    for e in ext["entries"]:
        eid = e["id"]
        if e["type"] == "speaker":
            cz = tr_dict.get(eid, SPEAKER_MAP[e["en"]])
        else:
            cz = tr_dict[eid]
        cz = sanitize_text(cz)
        escaped = c_escape(cz, preserve_raw_newlines=e.get("raw_newlines", False))
        start, end = e["span"]
        replacements.append((start, end, '"' + escaped + '"'))

    replacements.sort(key=lambda x: x[0], reverse=True)
    out = src
    for start, end, new_lit in replacements:
        assert out[start] == '"' and out[end - 1] == '"', f"Span mismatch in {filename} at {start}:{end}"
        out = out[:start] + new_lit + out[end:]

    if not dry_run:
        encoding = "utf-8-sig" if ext.get("has_bom") else "utf-8"
        with open(out_path, "w", encoding=encoding, newline="") as f:
            f.write(out)
        # Remove compiled .mg cache so engine recompiles this script cleanly
        mg_name = os.path.splitext(filename)[0] + ".mg"
        mg_path = os.path.join(GAME_COMPILED_DIR, mg_name)
        if os.path.exists(mg_path):
            os.remove(mg_path)

    if warnings:
        print(f"[WARN] {filename}: {len(warnings)} style/quote warnings (first 3):")
        for w in warnings[:3]:
            print("  ", w)
    return True, len(replacements)


def cmd_inject_all():
    manifest_path = os.path.join(WORK_ROOT, "work", "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    injected = 0
    skipped = 0
    failed = 0
    total_lines = 0
    for item in manifest:
        fn = item["file"]
        if item["total"] == 0:
            inject_file(fn)
            continue
        tr_path = os.path.join(TRANSLATED_DIR, fn + ".json")
        if not os.path.exists(tr_path):
            skipped += 1
            continue
        ok, cnt = inject_file(fn)
        if ok:
            injected += 1
            total_lines += cnt
        else:
            failed += 1
    print(f"Injected {injected} files ({total_lines} strings), skipped {skipped}, failed {failed}.")
    if failed > 0:
        sys.exit(1)


def cmd_status():
    manifest_path = os.path.join(WORK_ROOT, "work", "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    done_files = 0
    done_text = 0
    total_files = 0
    total_text = 0
    pending = []
    for item in manifest:
        if item["text"] == 0:
            continue
        total_files += 1
        total_text += item["text"]
        tr_path = os.path.join(TRANSLATED_DIR, item["file"] + ".json")
        if os.path.exists(tr_path):
            errs, _ = validate_translation(item["file"])
            if not errs:
                done_files += 1
                done_text += item["text"]
            else:
                pending.append(f"{item['file']} (INVALID: {len(errs)} errs)")
        else:
            pending.append(f"{item['file']} ({item['text']} lines)")
    pct = (done_text / total_text * 100.0) if total_text else 0.0
    print(f"Progress: {done_files}/{total_files} files | {done_text}/{total_text} text entries ({pct:.1f}%)")
    if pending:
        print(f"Remaining ({len(pending)}): " + ", ".join(pending[:25]) + (" ..." if len(pending) > 25 else ""))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: higurashi_tool.py [extract|validate <file>|inject <file>|inject_all|status]")
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "extract":
        cmd_extract_all()
    elif cmd == "validate":
        fn = sys.argv[2]
        errs, warns = validate_translation(fn, auto_fix_glyphs=True)
        print(f"{fn}: {len(errs)} errors, {len(warns)} warnings")
        for e in errs[:20]:
            print("  ERR:", e)
        for w in warns[:10]:
            print("  WARN:", w)
        sys.exit(1 if errs else 0)
    elif cmd == "inject":
        fn = sys.argv[2]
        ok, cnt = inject_file(fn)
        print(f"Inject {fn}: ok={ok}, replaced={cnt}")
        sys.exit(0 if ok else 1)
    elif cmd == "inject_all":
        cmd_inject_all()
    elif cmd == "status":
        cmd_status()
    else:
        print("Unknown command:", cmd)
        sys.exit(1)
