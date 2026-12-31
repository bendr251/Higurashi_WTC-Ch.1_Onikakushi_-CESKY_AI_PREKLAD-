import os
import shutil
import UnityPy
from PIL import Image

WORK_ROOT = r"E:\Higurashi Překlad\Překlad"
BACKUP_ASSETS = os.path.join(WORK_ROOT, "backup_original", "sharedassets0.assets")
TEST_OUT = os.path.join(WORK_ROOT, "work", "test_sharedassets0.assets")

env = UnityPy.load(BACKUP_ASSETS)
# Try saving unmodified copy first via UnityPy to verify roundtrip compatibility with Unity 5.2.2f1
with open(TEST_OUT, "wb") as f:
    f.write(env.file.save())

print(f"Orig size: {os.path.getsize(BACKUP_ASSETS):,}")
print(f"Saved size: {os.path.getsize(TEST_OUT):,}")
