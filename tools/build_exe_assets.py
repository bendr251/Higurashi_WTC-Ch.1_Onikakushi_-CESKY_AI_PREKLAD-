#!/usr/bin/env python3
"""
Builds artwork assets and compressed payload.zip for the standalone C# WPF EXE installer:
  - banner.png     (940x290 Higurashi hero banner with 4 heroines + logo + dark fade)
  - rena_badge.png (136x136 smiling Rena portrait badge)
  - app.ico        (multi-size Windows icon for the EXE)
  - payload.zip    (all Czech translation files: Update/*.txt, tips.json, CG/*, sharedassets0.assets)
"""

import os
import glob
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

WORK_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME_DIR = os.environ.get("HIGURASHI_GAME_DIR", r"E:\Higurashi Překlad\Higurashi When They Cry")
GAME_DATA = os.path.join(GAME_DIR, "HigurashiEp01_Data")
SA_CG = os.path.join(GAME_DATA, "StreamingAssets", "CG")
SRC_DIR = os.path.join(WORK_ROOT, "tools", "installer_src")
os.makedirs(SRC_DIR, exist_ok=True)

F_SEGOE_B = r"C:\Windows\Fonts\segoeuib.ttf"
F_GEORGIA_B = r"C:\Windows\Fonts\georgiab.ttf"


def crop_to_alpha(im):
    bbox = im.getbbox()
    return im.crop(bbox) if bbox else im


def place_sprite(canvas, sprite_path, center_x, top_y, target_h, flip=False, shadow=True):
    sp = Image.open(sprite_path).convert("RGBA")
    sp = crop_to_alpha(sp)
    if flip:
        sp = sp.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    scale = target_h / sp.height
    new_w = int(round(sp.width * scale))
    sp = sp.resize((new_w, target_h), Image.Resampling.LANCZOS)
    px = int(center_x - new_w // 2)
    py = int(top_y)

    if shadow:
        sh = Image.new("RGBA", sp.size, (0, 0, 0, 0))
        alpha = sp.split()[3]
        sh_fill = Image.new("RGBA", sp.size, (10, 4, 8, 160))
        sh.paste(sh_fill, (0, 0), alpha)
        sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
        canvas.alpha_composite(sh, (px + 4, py + 4))

    canvas.alpha_composite(sp, (px, py))


def build_banner():
    W, H = 940, 290
    # 1. Background: golden evening Hinamizawa village (hi1_01.png)
    bg = Image.open(os.path.join(SA_CG, "background", "hi1_01.png")).convert("RGBA")
    # Crop panoramic strip slightly above center so mountains + village roofs look awesome
    bg_scale = W / bg.width
    bh = int(round(bg.height * bg_scale))
    bg = bg.resize((W, bh), Image.Resampling.LANCZOS)
    bg = bg.crop((0, 75, W, 75 + H))
    # Slight warm crimson-evening richness & subtle contrast
    bg = ImageEnhance.Color(bg).enhance(1.12)
    bg = ImageEnhance.Brightness(bg).enhance(0.84)

    # Add subtle atmospheric radial/crimson tint at edges
    arr = np.array(bg, dtype=np.float32)
    ys = np.linspace(0, 1, H)[:, None]
    xs = np.linspace(-1, 1, W)[None, :]
    vignette = np.clip(1.0 - (xs ** 2) * 0.25 - (ys ** 2) * 0.35, 0.45, 1.0)
    arr[:, :, 0] *= vignette
    arr[:, :, 1] *= vignette * 0.94
    arr[:, :, 2] *= vignette * 0.92
    canvas = Image.fromarray(arr.clip(0, 255).astype(np.uint8), mode="RGBA")

    # 2. Place 4 Higurashi heroines cleanly framed on left & right!
    # Left outer: Mion, Left inner: Rika | Right inner: Satoko, Right outer: Rena
    sp_dir = os.path.join(SA_CG, "sprite")
    place_sprite(canvas, os.path.join(sp_dir, "ri1_warai_a1_0.png"),     center_x=218, top_y=44, target_h=335)
    place_sprite(canvas, os.path.join(sp_dir, "me1a_warai_a1_0.png"),    center_x=96,  top_y=28, target_h=378)
    place_sprite(canvas, os.path.join(sp_dir, "sa1a_akuwarai_a1_0.png"), center_x=726, top_y=40, target_h=345)
    place_sprite(canvas, os.path.join(sp_dir, "re1a_warai_a1_0.png"),    center_x=848, top_y=26, target_h=382)

    # 3. Bottom smooth fade into dark installer card color #141018
    fade = np.zeros((H, W, 4), dtype=np.uint8)
    fade[:, :, 0] = 20
    fade[:, :, 1] = 16
    fade[:, :, 2] = 24
    # Fade starts at y=165..290 smoothly
    alpha_y = np.clip((np.arange(H) - 160) / 130.0, 0.0, 1.0) ** 1.65
    fade[:, :, 3] = (alpha_y[:, None] * 255).astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(fade, mode="RGBA"))

    # Soft dark center halo behind logo so the title pops dramatically!
    halo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([240, 48, 700, 232], fill=(16, 10, 18, 175))
    halo = halo.filter(ImageFilter.GaussianBlur(radius=28))
    canvas.alpha_composite(halo)

    # 4. Crisp Higurashi logo in the center (with generous breathing room above card)
    logo = Image.open(os.path.join(SA_CG, "logo.png")).convert("RGBA")
    logo = crop_to_alpha(logo)
    lw = 355
    lh = int(round(logo.height * (lw / logo.width)))
    logo = logo.resize((lw, lh), Image.Resampling.LANCZOS)
    canvas.alpha_composite(logo, ((W - lw) // 2, 54))

    # Subtitle pill below logo
    draw = ImageDraw.Draw(canvas)
    sub_txt = "Ch.1 Onikakushi  •  Český překlad"
    f_sub = ImageFont.truetype(F_SEGOE_B, 16)
    bb = draw.textbbox((0, 0), sub_txt, font=f_sub)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    px0 = (W - tw) // 2 - 20
    py0 = 54 + lh + 10
    draw.rounded_rectangle([px0, py0, px0 + tw + 40, py0 + th + 14],
                           radius=14, fill=(28, 14, 20, 215), outline=(205, 42, 54, 220), width=2)
    draw.text((W // 2, py0 + (th + 14) // 2 - 1), sub_txt, font=f_sub,
              fill=(250, 240, 242, 255), anchor="mm")

    out = os.path.join(SRC_DIR, "banner.png")
    canvas.save(out)
    print(f"Built banner.png ({W}x{H})")


def build_rena_expressions():
    """
    Generate 3 identically-framed transparent Rena bust PNGs (NO circular border!)
    with soft bottom alpha fade so she sits cleanly beside the install/uninstall buttons
    and switches expression seamlessly on hover.
    """
    sp_dir = os.path.join(SA_CG, "sprite")
    exprs = {
        "rena_normal.png": "re1a_def_a1_0.png",
        "rena_happy.png":  "re1a_warai_a1_0.png",
        "rena_sad.png":    "re1a_komaru_a1_0.png",
    }
    # Compute shared bounding box from normal sprite so all 3 align pixel-for-pixel!
    ref = Image.open(os.path.join(sp_dir, "re1a_def_a1_0.png")).convert("RGBA")
    bbox = ref.getbbox()
    # Crop head + sailor collar + yellow ribbon (~54% of sprite height)
    x0, y0, x1, y1 = bbox
    sw = x1 - x0
    sh = y1 - y0
    crop_h = int(sh * 0.52)
    # Center horizontally with slight padding so hair never clips
    cx = (x0 + x1) // 2
    crop_w = int(crop_h * 0.92)
    cx0 = max(0, cx - crop_w // 2)
    cx1 = min(ref.width, cx0 + crop_w)
    cy0 = max(0, y0 - 8)
    cy1 = min(ref.height, cy0 + crop_h)

    out_w, out_h = 128, 138
    for out_name, src_name in exprs.items():
        sp = Image.open(os.path.join(sp_dir, src_name)).convert("RGBA")
        bust = sp.crop((cx0, cy0, cx1, cy1))
        bust = bust.resize((out_w, out_h), Image.Resampling.LANCZOS)
        # Apply smooth bottom fade on last 20px so torso blends cleanly into card
        arr = np.array(bust, dtype=np.float32)
        fade_rows = 22
        grad = np.linspace(1.0, 0.0, fade_rows)[:, None]
        arr[out_h - fade_rows :, :, 3] *= grad
        bust = Image.fromarray(arr.clip(0, 255).astype(np.uint8), mode="RGBA")
        bust.save(os.path.join(SRC_DIR, out_name))
    print("Built rena_normal.png, rena_happy.png, rena_sad.png (128x138 transparent busts)")


def build_ico():
    # Crisp 256x256 Higurashi CZ icon: dark obsidian rounded square + crimson border + bold "H" + red "CZ" badge
    sz = 256
    im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle([8, 8, sz - 9, sz - 9], radius=48, fill=(20, 14, 22, 255), outline=(210, 38, 48, 255), width=12)
    f_big = ImageFont.truetype(F_GEORGIA_B, 148)
    f_sm = ImageFont.truetype(F_SEGOE_B, 46)
    draw.text((112, 118), "H", font=f_big, fill=(250, 245, 245, 255), stroke_width=4, stroke_fill=(0, 0, 0, 255), anchor="mm")
    # Crimson CZ pill in bottom-right corner
    draw.rounded_rectangle([136, 164, 238, 234], radius=18, fill=(208, 34, 46, 255), outline=(255, 255, 255, 220), width=4)
    draw.text((187, 198), "CZ", font=f_sm, fill=(255, 255, 255, 255), anchor="mm")

    out = os.path.join(SRC_DIR, "app.ico")
    im.save(out, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print("Built app.ico")


def build_payload_zip():
    zip_path = os.path.join(SRC_DIR, "payload.zip")
    upd_src = os.path.join(GAME_DATA, "StreamingAssets", "Update")
    cg_src = os.path.join(WORK_ROOT, "work", "cg_cz")
    assets_src = os.path.join(WORK_ROOT, "work", "sharedassets0.assets")
    tips_src = os.path.join(GAME_DATA, "tips.json")

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        cnt = 0
        for fn in sorted(os.listdir(upd_src)):
            if fn.endswith(".txt"):
                zf.write(os.path.join(upd_src, fn), "Update/" + fn)
                cnt += 1
        zf.write(tips_src, "tips.json")
        cnt += 1
        for sub in ["text", "scenario", "tips"]:
            sub_dir = os.path.join(cg_src, sub)
            for fn in sorted(os.listdir(sub_dir)):
                if fn.endswith(".png"):
                    zf.write(os.path.join(sub_dir, fn), f"CG/{sub}/{fn}")
                    cnt += 1
        zf.write(assets_src, "sharedassets0.assets")
        cnt += 1
        dll_src = os.path.join(WORK_ROOT, "work", "Assembly-CSharp_cz.dll")
        if os.path.exists(dll_src):
            zf.write(dll_src, "Assembly-CSharp_cz.dll")
            cnt += 1

    mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"Built payload.zip: {cnt} files, {mb:.2f} MB")


if __name__ == "__main__":
    build_banner()
    build_rena_expressions()
    build_ico()
    build_payload_zip()
