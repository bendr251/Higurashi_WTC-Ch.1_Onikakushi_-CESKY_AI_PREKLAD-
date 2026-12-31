import os
import struct
import re

DATA_DIR = r"E:\Higurashi Překlad\Higurashi When They Cry\HigurashiEp01_Data"

def check_chars(fn, offset, label):
    with open(os.path.join(DATA_DIR, fn), "rb") as f:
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
    test = "áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ„“”’‘–—…~☆♪「」『』()[]{}\"'!?:;.,-"
    ok = "".join(c for c in test if ord(c) in ids)
    miss = "".join(c for c in test if ord(c) not in ids)
    print(f"{label}:")
    print(f"  OK  : {ok}")
    print(f"  MISS: {miss}")

check_chars("resources.assets", 22512452, "DejaVuSans SDF")
check_chars("sharedassets0.assets", 86061952, "msgothic_2 SDF (PT Sans)")

# Check UI strings in Assembly-CSharp.dll
dll = os.path.join(DATA_DIR, "Managed", "Assembly-CSharp.dll")
with open(dll, "rb") as f:
    raw = f.read()

print("\n=== Font/UI/Menu strings in Assembly-CSharp.dll ===")
seen = set()
for s in re.findall(rb"(?:[\x20-\x7e]\x00){3,}", raw):
    t = s.decode("utf-16le")
    if t in seen:
        continue
    seen.add(t)
    low = t.lower()
    if any(k in low for k in ["msgothic", "dejavu", "fontid", "save ", "load ", "config", "return to title", "quit", "chapter ", "tips", "extras", "mod menu", "voice", "bgm", "censor", "adv mode", "nvl mode", "window opacity", "auto", "skip", "backlog", "history"]):
        if len(t) < 160 and not t.startswith("Assets."):
            print("  DLL:", repr(t))
