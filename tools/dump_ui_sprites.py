import os
import json
import UnityPy

WORK_ROOT = r"E:\Higurashi Překlad\Překlad"
BACKUP_ASSETS = os.path.join(WORK_ROOT, "backup_original", "sharedassets0.assets")

env = UnityPy.load(BACKUP_ASSETS)

# Map Texture2D path_id -> (name, width, height)
tex_info = {}
for obj in env.objects:
    if obj.type.name == "Texture2D":
        try:
            d = obj.read(check_read=False)
            name = getattr(d, "m_Name", None) or getattr(d, "name", "")
            tex_info[obj.path_id] = (name, d.m_Width, d.m_Height)
        except Exception:
            pass

# Read all Sprite objects
by_tex = {}
for obj in env.objects:
    if obj.type.name == "Sprite":
        try:
            d = obj.read(check_read=False)
            name = getattr(d, "m_Name", None) or getattr(d, "name", "")
            rd = d.m_RD
            tex_pid = rd.texture.path_id if rd and rd.texture else None
            rect = d.m_Rect
            tname, tw, th = tex_info.get(tex_pid, ("?", 0, 0))
            # Unity rects have y=0 at BOTTOM; convert to PIL top-left coordinates!
            pil_x = int(round(rect.x))
            pil_y = int(round(th - (rect.y + rect.height)))
            pil_w = int(round(rect.width))
            pil_h = int(round(rect.height))
            by_tex.setdefault((tex_pid, tname, tw, th), []).append({
                "name": name,
                "x": pil_x,
                "y": pil_y,
                "w": pil_w,
                "h": pil_h,
            })
        except Exception as ex:
            print("Sprite err:", obj.path_id, ex)

out = {}
for (pid, tname, tw, th), sprites in sorted(by_tex.items()):
    sprites.sort(key=lambda s: (s["y"], s["x"]))
    out[f"{pid}_{tname}"] = {"path_id": pid, "texture": tname, "w": tw, "h": th, "sprites": sprites}
    print(f"=== [{pid}] {tname} ({tw}x{th}): {len(sprites)} sprites ===")
    for s in sprites:
        print(f"  {s['name']:30s} x={s['x']:4d} y={s['y']:4d} w={s['w']:4d} h={s['h']:4d}")

with open(os.path.join(WORK_ROOT, "work", "ui_sprites.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
