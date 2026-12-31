import os
import UnityPy

DATA_DIR = r"E:\Higurashi Překlad\Higurashi When They Cry\HigurashiEp01_Data"

for asset_name in ["sharedassets0.assets", "resources.assets"]:
    path = os.path.join(DATA_DIR, asset_name)
    env = UnityPy.load(path)
    tex_names = []
    text_assets = []
    for obj in env.objects:
        t = obj.type.name
        if t == "Texture2D":
            try:
                d = obj.read()
                name = getattr(d, "m_Name", None) or getattr(d, "name", "")
                w = getattr(d, "m_Width", 0)
                h = getattr(d, "m_Height", 0)
                tex_names.append((name, w, h, obj.path_id))
            except Exception as ex:
                pass
        elif t == "TextAsset":
            try:
                d = obj.read()
                name = getattr(d, "m_Name", None) or getattr(d, "name", "")
                text_assets.append((name, obj.path_id))
            except Exception:
                pass
    print(f"=== {asset_name}: {len(tex_names)} Texture2D, {len(text_assets)} TextAsset ===")
    for name, w, h, pid in sorted(tex_names):
        if any(k in name.lower() for k in [
            "btn", "button", "menu", "title", "config", "save", "load", "tip", "extra",
            "chapter", "start", "quit", "exit", "ui", "window", "icon", "panel", "text",
            "auto", "skip", "log", "back", "yes", "no", "ok", "cancel", "option", "setting",
            "en", "jp", "eng", "lang", "font", "atlas", "sprite", "gui", "hud"
        ]):
            print(f"  TEX [{pid}]: {name} ({w}x{h})")
    if text_assets:
        print("  TextAssets:", text_assets[:30])
