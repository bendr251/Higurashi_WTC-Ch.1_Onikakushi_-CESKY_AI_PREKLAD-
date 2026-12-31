import os
import re
import glob
import json
from collections import Counter

GAME_DIR = r"E:\Higurashi Překlad\Higurashi When They Cry"
DATA_DIR = os.path.join(GAME_DIR, "HigurashiEp01_Data")
UPDATE_DIR = os.path.join(DATA_DIR, "StreamingAssets", "Update")

# Tokenize function calls cleanly
STR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"', re.S)

def parse_args(arg_str):
    """Split comma-separated arguments respecting quotes and parentheses."""
    args = []
    cur = []
    in_str = False
    esc = False
    depth = 0
    for ch in arg_str:
        if in_str:
            cur.append(ch)
            if esc:
                esc = False
            elif ch == '\\':
                esc = True
            elif ch == '"':
                in_str = False
        else:
            if ch == '"':
                in_str = True
                cur.append(ch)
            elif ch in '([{':
                depth += 1
                cur.append(ch)
            elif ch in ')]}':
                depth -= 1
                cur.append(ch)
            elif ch == ',' and depth == 0:
                args.append(''.join(cur).strip())
                cur = []
            else:
                cur.append(ch)
    if cur:
        args.append(''.join(cur).strip())
    return args

def unquote(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1]
    return None

def analyze_scripts():
    files = sorted(glob.glob(os.path.join(UPDATE_DIR, "*.txt")))
    out_re = re.compile(r'\b(OutputLine|OutputLineAll)\s*\(([^;]*?)\)\s*;', re.S)

    total_text_lines = 0
    total_words = 0
    speakers = Counter()
    cats = {}
    file_stats = []

    for fp in files:
        name = os.path.basename(fp)
        with open(fp, 'r', encoding='utf-8-sig', errors='replace') as f:
            content = f.read()

        # Remove // comments outside strings? Be careful: // can appear inside strings? Let's strip line comments only at start of line or not inside quotes.
        # Actually OutputLine never starts on a // comment line unless commented out!
        # Let's strip // comments line by line respecting quotes
        clean_lines = []
        for line in content.splitlines():
            in_s = False
            esc = False
            out = []
            i = 0
            while i < len(line):
                c = line[i]
                if in_s:
                    out.append(c)
                    if esc:
                        esc = False
                    elif c == '\\':
                        esc = True
                    elif c == '"':
                        in_s = False
                else:
                    if c == '"':
                        in_s = True
                        out.append(c)
                    elif c == '/' and i + 1 < len(line) and line[i+1] == '/':
                        break
                    else:
                        out.append(c)
                i += 1
            clean_lines.append(''.join(out))
        clean = '\n'.join(clean_lines)

        f_lines = 0
        f_words = 0
        f_speakers = 0
        for m in out_re.finditer(clean):
            fn = m.group(1)
            args = parse_args(m.group(2))
            if fn == 'OutputLine' and len(args) >= 4:
                jp_name = unquote(args[0])
                jp_text = unquote(args[1])
                en_name = unquote(args[2])
                en_text = unquote(args[3])
                if en_name is not None:
                    speakers[(jp_name or '', en_name)] += 1
                    f_speakers += 1
                if en_text is not None and en_text.strip():
                    f_lines += 1
                    f_words += len(en_text.split())

        if name.startswith('z') and 'vm00' in name: cat = 'z_vm00'
        elif name.startswith('z') and 'vm0x' in name: cat = 'z_vm0x'
        elif 'tips' in name: cat = 'tips'
        elif 'omake' in name: cat = 'omake'
        elif name.startswith('onik_'): cat = 'main'
        else: cat = 'sys'

        cats.setdefault(cat, [0, 0, 0])
        cats[cat][0] += 1
        cats[cat][1] += f_lines
        cats[cat][2] += f_words
        total_text_lines += f_lines
        total_words += f_words
        file_stats.append((name, f_lines, f_words, f_speakers))

    print(f"TOTAL FILES: {len(files)}")
    print(f"TOTAL OutputLine EN text entries: {total_text_lines}")
    print(f"TOTAL EN words: {total_words}")
    print("\nBy category:")
    for k, v in sorted(cats.items()):
        print(f"  {k:8s}: {v[0]:2d} files, {v[1]:5d} lines, {v[2]:6d} words")

    print("\nUnique EN speaker tags (top 40):")
    for (jp, en), cnt in speakers.most_common(40):
        print(f"  {cnt:5d}x | {jp} -> {en}")

    print("\nPer-file breakdown (non-empty):")
    for name, l, w, sp in file_stats:
        if l > 0 or sp > 0:
            print(f"  {name:30s}: {l:4d} lines, {w:5d} words, {sp:4d} speaker tags")

def check_assets_and_dll():
    print("\n=== Checking Fonts in Unity Assets ===")
    for asset_name in ["sharedassets0.assets", "resources.assets", "mainData"]:
        ap = os.path.join(DATA_DIR, asset_name)
        if not os.path.exists(ap):
            continue
        with open(ap, 'rb') as f:
            data = f.read()
        # Look for TrueType/OpenType headers or font names
        ttf_positions = [m.start() for m in re.finditer(b'\x00\x01\x00\x00\x00', data)]
        otf_positions = [m.start() for m in re.finditer(b'OTTO\x00', data)]
        # Search for known font name strings
        font_strings = set(re.findall(rb'[A-Za-z0-9_\- ]+(?:Gothic|Mincho|Sans|Serif|Arial|Calibri|Meiryo|Sazanami|DejaVu|Noto|OpenSans|Roboto|MSGothic|Liberation|Ubuntu|Vera|IPA|VL|M\+)[A-Za-z0-9_\- ]*', data))
        print(f"{asset_name}: size={len(data):,}, ttf_sig={len(ttf_positions)}, otf_sig={len(otf_positions)}")
        for fs in sorted(font_strings)[:25]:
            print(f"   font-like string: {fs.decode('ascii', errors='ignore')}")

    print("\n=== Checking Assembly-CSharp.dll UI strings ===")
    dll = os.path.join(DATA_DIR, "Managed", "Assembly-CSharp.dll")
    if os.path.exists(dll):
        with open(dll, 'rb') as f:
            raw = f.read()
        # UTF-16LE strings in .NET #US heap
        u16 = re.findall(rb'(?:[\x20-\x7e]\x00){4,}', raw)
        decoded = [s.decode('utf-16le') for s in u16]
        interesting = [s for s in decoded if any(k in s for k in [
            'Load', 'Save', 'Config', 'Auto', 'Skip', 'Quick', 'Chapter', 'Extras',
            'Tips', 'Title', 'Resume', 'Return', 'Volume', 'Voice', 'BGM', 'Font',
            'ADV', 'NVL', 'Censor', 'Language', 'Quit', 'Exit', 'Graphics', 'Mod '
        ])]
        print(f"Total UTF-16 strings in Assembly-CSharp.dll: {len(decoded)}, UI-like: {len(interesting)}")
        for s in interesting[:80]:
            print(f"  UI: {s}")

if __name__ == "__main__":
    analyze_scripts()
    check_assets_and_dll()
