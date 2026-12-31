import os
import struct
import UnityPy

BACKUP_ASSETS = r"E:\Higurashi Překlad\Překlad\backup_original\sharedassets0.assets"
env = UnityPy.load(BACKUP_ASSETS)

# Map scripts & fonts in sharedassets0 / resources
script_names = {}
for obj in env.objects:
    if obj.type.name == "MonoScript":
        d = obj.read(check_read=False)
        script_names[obj.path_id] = getattr(d, "m_ClassName", None) or getattr(d, "m_Name", "")

def read_unity_str(raw, pos):
    if pos + 4 > len(raw):
        return None, pos
    slen, = struct.unpack_from("<i", raw, pos)
    if slen < 0 or slen > 500 or pos + 4 + slen > len(raw):
        return None, pos
    s = raw[pos + 4 : pos + 4 + slen].decode("utf-8", errors="replace")
    aligned = (pos + 4 + slen + 3) & ~3
    return s, aligned

# Inspect all MonoBehaviours whose MonoScript is related to Text / Config / UI
for obj in env.objects:
    if obj.type.name == "MonoBehaviour":
        raw = obj.get_raw_data()
        if len(raw) < 28:
            continue
        # m_Script is at bytes 16..28 (fileID int32, pathID int64)
        file_id, script_pid = struct.unpack_from("<iq", raw, 16)
        sname = script_names.get(script_pid, f"ext({file_id}:{script_pid})")
        # Look for our known PIDs or similar script_pid
        if obj.path_id in (1941, 1943, 1944, 1946, 1952, 1953, 1956, 1958, 1959, 1961, 1962, 1964, 2079, 2169, 2171, 2172, 2174, 2175, 2178, 2180, 2182, 2183, 2185):
            # Read string at offset 32 (right after m_Name empty string at 28..32)
            s1, nxt = read_unity_str(raw, 32)
            s2, nxt2 = read_unity_str(raw, nxt) if len(raw) < 200 else (None, nxt)
            # For 520-byte TextMeshPro, check m_fontAsset PPtr (usually near offset nxt + ...)
            print(f"MB [{obj.path_id:4d}] len={len(raw):4d} script={sname:25s} s1={s1!r} s2={s2!r}")
            if obj.path_id in (1941, 1943, 1944, 2175):
                print("   HEX:", raw.hex())
