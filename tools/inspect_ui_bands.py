import os
import numpy as np
from PIL import Image

UI_ORIG = r"E:\Higurashi Překlad\Překlad\work\ui_orig"

def inspect_rows(fn, step=1):
    im = Image.open(os.path.join(UI_ORIG, fn)).convert("RGBA")
    arr = np.array(im)
    alpha = arr[:, :, 3] > 20
    # Find non-empty horizontal bands
    row_has = alpha.any(axis=1)
    bands = []
    in_b = False
    for y, v in enumerate(row_has):
        if v and not in_b:
            s = y; in_b = True
        elif not v and in_b:
            bands.append((s, y)); in_b = False
    if in_b: bands.append((s, len(row_has)))
    print(f"=== {fn} {im.size}: {len(bands)} y-bands ===")
    for y0, y1 in bands:
        xs = np.nonzero(alpha[y0:y1].any(axis=0))[0]
        print(f"  y={y0:4d}..{y1:4d} (h={y1-y0:3d})  x={int(xs[0]):4d}..{int(xs[-1])+1:4d}")

for fn in ["23_ConfigHigurashi.png", "20_Backlog.png", "41_PromptHigurashi.png", "25_saveloadhigurashi.png", "21_ChapterPreview.png", "51_MainUI.png"]:
    inspect_rows(fn)
