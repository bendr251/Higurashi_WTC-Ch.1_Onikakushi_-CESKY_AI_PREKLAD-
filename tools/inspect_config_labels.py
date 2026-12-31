import os
import re
import struct
import UnityPy

BACKUP_ASSETS = r"E:\Higurashi Překlad\Překlad\backup_original\sharedassets0.assets"
env = UnityPy.load(BACKUP_ASSETS)

keywords = [b"Show Menu", b"Hide Window", b"Standard 1280x720", b"Fullscreen", b"English", b"Remake", b"Console", b"\x02\x00\x00\x00ON", b"\x03\x00\x00\x00OFF"]

hits = []
for obj in env.objects:
    if obj.type.name == "MonoBehaviour":
        raw = obj.get_raw_data()
        for kw in keywords:
            if kw in raw:
                # Extract length-prefixed UTF-8 strings (Unity string format: int32 len + utf8 bytes + 4-byte align)
                strs = []
                i = 0
                while i + 4 < len(raw):
                    slen, = struct.unpack_from("<i", raw, i)
                    if 2 <= slen <= 80 and i + 4 + slen <= len(raw):
                        chunk = raw[i + 4 : i + 4 + slen]
                        if all(32 <= b < 127 or b >= 0xC2 for b in chunk):
                            try:
                                txt = chunk.decode("utf-8")
                                if any(c.isalpha() for c in txt):
                                    strs.append((i, slen, txt))
                            except Exception:
                                pass
                    i += 4
                hits.append((obj.path_id, len(raw), strs))
                break

print(f"Found {len(hits)} MonoBehaviours with Config strings:")
for pid, rlen, strs in hits:
    print(f"  MB [{pid:4d}] len={rlen:4d}: {[(o, t) for o, l, t in strs if len(t) <= 40]}")
