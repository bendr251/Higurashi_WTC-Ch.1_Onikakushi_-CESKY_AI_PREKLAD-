import os
import shutil
import UnityPy

DATA_DIR = r"E:\Higurashi Překlad\Higurashi When They Cry\HigurashiEp01_Data"
WORK_ROOT = r"E:\Higurashi Překlad\Překlad"
BACKUP_ASSETS = os.path.join(WORK_ROOT, "backup_original", "sharedassets0.assets")
UI_ORIG_DIR = os.path.join(WORK_ROOT, "work", "ui_orig")

os.makedirs(UI_ORIG_DIR, exist_ok=True)
if not os.path.exists(BACKUP_ASSETS):
    shutil.copy2(os.path.join(DATA_DIR, "sharedassets0.assets"), BACKUP_ASSETS)
    print("Backed up sharedassets0.assets")

env = UnityPy.load(BACKUP_ASSETS)
exported = []
for obj in env.objects:
    if obj.type.name == "Texture2D":
        try:
            d = obj.read(check_read=False)
        except Exception as ex:
            print(f"  [SKIP {obj.path_id}] {ex}")
            continue
        name = getattr(d, "m_Name", None) or getattr(d, "name", "")
        # Skip _jp textures and pure background/font atlases
        if name.endswith("_jp") or "SDF" in name or "msgothic" in name:
            continue
        out_fn = f"{obj.path_id}_{name}.png"
        out_path = os.path.join(UI_ORIG_DIR, out_fn)
        img = d.image
        img.save(out_path)
        exported.append((obj.path_id, name, img.size, str(d.m_TextureFormat)))

for pid, name, sz, fmt in sorted(exported):
    print(f"  [{pid:2d}] {name:25s} {sz[0]}x{sz[1]:<5d} fmt={fmt}")
