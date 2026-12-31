import os
import json
import numpy as np
from PIL import Image

UI_ORIG = r"E:\Higurashi Překlad\Překlad\work\ui_orig"

def find_boxes(img_path, min_area=200):
    im = Image.open(img_path).convert("RGBA")
    alpha = np.array(im)[:, :, 3] > 15
    h, w = alpha.shape
    visited = np.zeros_like(alpha, dtype=bool)
    boxes = []
    # Fast scan using scipy-free BFS/stack on downsampled? No, images are small (<=1024x1024), use row-run union-find or simple BFS
    # Actually simple numpy row/col projection or iterative flood fill in Python is slow on 1024x1024; let's do 2x downsample for component finding then refine!
    ds = alpha[::2, ::2]
    dh, dw = ds.shape
    vis = np.zeros_like(ds, dtype=bool)
    ys, xs = np.nonzero(ds)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if vis[sy, sx]:
            continue
        stack = [(sy, sx)]
        vis[sy, sx] = True
        minx = maxx = sx
        miny = maxy = sy
        cnt = 0
        while stack:
            cy, cx = stack.pop()
            cnt += 1
            if cx < minx: minx = cx
            if cx > maxx: maxx = cx
            if cy < miny: miny = cy
            if cy > maxy: maxy = cy
            for ny, nx in ((cy-1, cx), (cy+1, cx), (cy, cx-1), (cy, cx+1)):
                if 0 <= ny < dh and 0 <= nx < dw and ds[ny, nx] and not vis[ny, nx]:
                    vis[ny, nx] = True
                    stack.append((ny, nx))
        if cnt * 4 >= min_area:
            x0, y0, x1, y1 = max(0, minx*2-2), max(0, miny*2-2), min(w, maxx*2+3), min(h, maxy*2+3)
            # Tighten to exact alpha
            sub = alpha[y0:y1, x0:x1]
            ry, rx = np.nonzero(sub)
            if len(rx):
                bx0 = int(x0 + rx.min())
                by0 = int(y0 + ry.min())
                bx1 = int(x0 + rx.max() + 1)
                by1 = int(y0 + ry.max() + 1)
                boxes.append((bx0, by0, bx1 - bx0, by1 - by0))
    boxes.sort(key=lambda b: (b[1], b[0]))
    return im.size, boxes

for fn in ["32_TitleHigurashi.png", "55_HigurashiMenu.png", "23_ConfigHigurashi.png",
           "41_PromptHigurashi.png", "21_ChapterPreview.png", "20_Backlog.png", "51_MainUI.png"]:
    sz, boxes = find_boxes(os.path.join(UI_ORIG, fn))
    print(f"=== {fn} {sz}: {len(boxes)} boxes ===")
    for i, b in enumerate(boxes):
        print(f"  [{i:2d}] x={b[0]:4d} y={b[1]:4d} w={b[2]:4d} h={b[3]:4d}")
