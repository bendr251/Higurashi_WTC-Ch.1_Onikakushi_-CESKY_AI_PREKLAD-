#!/usr/bin/env python3
"""
Generate pixel-faithful localized Czech UI textures & dynamic labels for sharedassets0.assets (07th-Mod UI v1.3.0).
Matches EVERY original Higurashi graphic effect:
  - Crisp white rounded pill borders & outer white halos
  - Exact Normal (black text + white glow/outline), Hover (white text + black stroke or black + white glow),
    and Pressed (blurred black shadow + black text) states
  - Preserves exact white top border lines on all confirmation dialogs
  - Patches all 38 dynamic TextRefresher & TextMeshPro labels (Config, Extras, Mid-Chapter)
"""

import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

WORK_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_ORIG = os.path.join(WORK_ROOT, "work", "ui_orig")
UI_CZ = os.path.join(WORK_ROOT, "work", "ui_cz")
BACKUP_ASSETS = os.path.join(WORK_ROOT, "backup_original", "sharedassets0.assets")
GAME_DIR = os.environ.get("HIGURASHI_GAME_DIR", r"E:\Higurashi Překlad\Higurashi When They Cry")
GAME_ASSETS = os.path.join(GAME_DIR, "HigurashiEp01_Data", "sharedassets0.assets")

os.makedirs(UI_CZ, exist_ok=True)

FONTS_DIR = r"C:\Windows\Fonts"
F_SEGOE_B = os.path.join(FONTS_DIR, "segoeuib.ttf")
F_ARIAL_BD = os.path.join(FONTS_DIR, "arialbd.ttf")
F_ARIAL_NB = os.path.join(FONTS_DIR, "ARIALNB.TTF")
F_GEORGIA_B = os.path.join(FONTS_DIR, "georgiab.ttf")
F_TIMES_BD = os.path.join(FONTS_DIR, "timesbd.ttf")


def make_pill(w, h, style="normal", border_color=(255, 255, 255, 255), border_width=2, outer_glow=False):
    """
    Create Higurashi-faithful rounded pill button:
      - Exact black or crimson-center gradient fill
      - Crisp white (or dark) rounded border
      - Optional soft outer white halo (as used on TitleHigurashi!)
    """
    pad = 4 if outer_glow else 0
    iw = max(4, w - 2 * pad)
    ih = max(4, h - 2 * pad)

    arr = np.zeros((ih, iw, 4), dtype=np.uint8)
    if style == "normal":
        arr[:, :, 0:3] = 0
        arr[:, :, 3] = 255
    else:
        xs = np.linspace(-1.0, 1.0, iw)
        ys = np.linspace(-1.0, 1.0, ih)
        xv, yv = np.meshgrid(xs, ys)
        horiz = np.clip(1.0 - (xv ** 2) * 1.15, 0.0, 1.0) ** 0.85
        vert = np.clip(1.0 - (yv ** 2) * 0.25, 0.6, 1.0)
        arr[:, :, 0] = (212 * horiz * vert).clip(0, 255).astype(np.uint8)
        arr[:, :, 1] = (18 * horiz * vert).clip(0, 255).astype(np.uint8)
        arr[:, :, 2] = (18 * horiz * vert).clip(0, 255).astype(np.uint8)
        arr[:, :, 3] = 255

    inner = Image.fromarray(arr, mode="RGBA")
    rad = ih // 2
    mask = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, iw - 1, ih - 1], radius=rad, fill=255)
    inner.putalpha(mask)

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if outer_glow:
        halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(halo).rounded_rectangle(
            [pad, pad, w - pad - 1, h - pad - 1],
            radius=rad, outline=(255, 255, 255, 220), width=border_width + 2
        )
        halo = halo.filter(ImageFilter.GaussianBlur(radius=2.6))
        out.alpha_composite(halo)

    out.alpha_composite(inner, (pad, pad))

    if border_color is not None and border_width > 0:
        bd = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(bd).rounded_rectangle(
            [pad, pad, w - pad - 1, h - pad - 1],
            radius=rad, outline=border_color, width=border_width
        )
        out.alpha_composite(bd)

    return out


def fit_font(text, font_path, max_size, max_w, min_size=10, tracking=0):
    dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    sz = max_size
    while sz >= min_size:
        f = ImageFont.truetype(font_path, sz)
        w = measure_tracked(dummy, text, f, tracking)
        if w <= max_w:
            return f
        sz -= 1
    return ImageFont.truetype(font_path, min_size)


def measure_tracked(draw, text, font, tracking=0):
    if tracking == 0:
        bb = draw.textbbox((0, 0), text, font=font)
        return bb[2] - bb[0]
    total = 0
    for i, ch in enumerate(text):
        bb = draw.textbbox((0, 0), ch, font=font)
        total += (bb[2] - bb[0]) + (tracking if i < len(text) - 1 else 0)
    return total


def draw_tracked_text(draw, cx, cy, text, font, fill, stroke_width=0, stroke_fill=None, tracking=0):
    if tracking == 0:
        draw.text((cx, cy), text, font=font, fill=fill,
                  stroke_width=stroke_width, stroke_fill=stroke_fill, anchor="mm")
        return
    total_w = measure_tracked(draw, text, font, tracking)
    x = cx - total_w / 2.0
    for i, ch in enumerate(text):
        bb = draw.textbbox((0, 0), ch, font=font)
        cw = bb[2] - bb[0]
        draw.text((x + cw / 2.0, cy), ch, font=font, fill=fill,
                  stroke_width=stroke_width, stroke_fill=stroke_fill, anchor="mm")
        x += cw + tracking


def draw_higurashi_text(img, rect, text, text_mode="ghost_black", font_path=F_ARIAL_BD,
                        max_size=26, pad_x=24, tracking=0, y_shift=0):
    """
    Exact Higurashi text effect modes:
      - 'ghost_black'   : Black text fill + bright crisp white glowing halo (Title normal, Prompt normal, Config normal, Menu normal/hover, MainUI normal)
      - 'white_outline' : Crisp white text fill + dark black stroke (Title hover, Config hover, MainUI hover, Tips hover)
      - 'pressed_black' : Heavy dark Gaussian-blurred shadow + solid black text (all pressed states)
    """
    x, y, w, h = rect
    cx = x + w // 2
    cy = y + h // 2 + y_shift
    f = fit_font(text, font_path, max_size, w - pad_x, tracking=tracking)

    if text_mode == "pressed_black":
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        draw_tracked_text(gd, cx, cy, text, f, fill=(0, 0, 0, 240), stroke_width=3, stroke_fill=(0, 0, 0, 240), tracking=tracking)
        glow = glow.filter(ImageFilter.GaussianBlur(radius=3.5))
        img.alpha_composite(glow)
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw_tracked_text(ImageDraw.Draw(layer), cx, cy, text, f, fill=(5, 5, 5, 255), stroke_width=1, stroke_fill=(0, 0, 0, 255), tracking=tracking)
        img.alpha_composite(layer)

    elif text_mode == "ghost_black":
        # Wide soft white outer glow + sharp white rim + crisp black core (exact Higurashi look!)
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        sw_glow = max(2, int(round(f.size * 0.14)))
        draw_tracked_text(gd, cx, cy, text, f, fill=(255, 255, 255, 255), stroke_width=sw_glow, stroke_fill=(255, 255, 255, 255), tracking=tracking)
        glow_blur = glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, f.size * 0.11)))
        img.alpha_composite(glow_blur)

        rim = Image.new("RGBA", img.size, (0, 0, 0, 0))
        rd = ImageDraw.Draw(rim)
        sw_rim = max(1, int(round(f.size * 0.06)))
        draw_tracked_text(rd, cx, cy, text, f, fill=(255, 255, 255, 255), stroke_width=sw_rim, stroke_fill=(255, 255, 255, 255), tracking=tracking)
        img.alpha_composite(rim)

        core = Image.new("RGBA", img.size, (0, 0, 0, 0))
        draw_tracked_text(ImageDraw.Draw(core), cx, cy, text, f, fill=(10, 10, 10, 255), tracking=tracking)
        img.alpha_composite(core)

    else:  # white_outline
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sw = max(2, int(round(f.size * 0.09)))
        draw_tracked_text(ImageDraw.Draw(layer), cx, cy, text, f, fill=(255, 255, 255, 255),
                          stroke_width=sw, stroke_fill=(0, 0, 0, 255), tracking=tracking)
        img.alpha_composite(layer)


def build_title_higurashi():
    """
    32_TitleHigurashi.png (512x1024):
    Original buttons have crisp white 2px rounded border + soft white outer glow!
    Normal:  black pill + white border/glow + wide-tracked ghost_black serif text
    Hover:   red pill   + white border/glow + wide-tracked white_outline serif text
    Pressed: red pill   + white border/glow + wide-tracked pressed_black serif text
    """
    im = Image.open(os.path.join(UI_ORIG, "32_TitleHigurashi.png")).convert("RGBA")
    buttons = [
        (246, "POKRAČOVAT", "normal",  "ghost_black"),
        (298, "EXTRA",      "pressed", "pressed_black"),
        (350, "NASTAVENÍ",  "hover",   "white_outline"),
        (402, "NOVÁ HRA",   "hover",   "white_outline"),
        (454, "POKRAČOVAT", "pressed", "pressed_black"),
        (506, "NOVÁ HRA",   "pressed", "pressed_black"),
        (558, "NOVÁ HRA",   "normal",  "ghost_black"),
        (610, "POKRAČOVAT", "hover",   "white_outline"),
        (662, "KONEC",      "pressed", "pressed_black"),
        (714, "KONEC",      "normal",  "ghost_black"),
        (766, "EXTRA",      "hover",   "white_outline"),
        (818, "KONEC",      "hover",   "white_outline"),
        (870, "NASTAVENÍ",  "pressed", "pressed_black"),
        (922, "NASTAVENÍ",  "normal",  "ghost_black"),
        (974, "EXTRA",      "normal",  "ghost_black"),
    ]
    for y, label, st, tmode in buttons:
        # Clear exact pill slot (1, y, 292, 49)
        im.paste(Image.new("RGBA", (292, 49), (0, 0, 0, 0)), (1, y))
        pill = make_pill(292, 49, style=st, border_color=(255, 255, 255, 255), border_width=2, outer_glow=True)
        im.alpha_composite(pill, (1, y))
        tr = 4 if len(label) <= 6 else 2
        draw_higurashi_text(im, (1, y, 292, 49), label, text_mode=tmode,
                            font_path=F_TIMES_BD, max_size=26, pad_x=44, tracking=tr)
    im.save(os.path.join(UI_CZ, "32_TitleHigurashi.png"))


def build_higurashi_menu():
    """
    55_HigurashiMenu.png (1024x1024):
    Keep original pill + white border + left icon 100% intact!
    Clean STRICTLY INSIDE the pill (y+5 .. y+bh-5, x+64 .. x+bw-22) so the white 2px pill border is NEVER touched!
    Normal & Hover: ghost_black text (matching original!), Pressed: pressed_black text!
    """
    im = Image.open(os.path.join(UI_ORIG, "55_HigurashiMenu.png")).convert("RGBA")
    en_buttons = [
        # Left col (x=0)
        (0,  25, 342, 52, "ULOŽIT / NAČÍST", "pressed", "pressed_black"),
        (0, 143, 342, 52, "UKONČIT HRU",     "normal",  "ghost_black"),
        (0, 259, 342, 56, "UKONČIT HRU",     "hover",   "ghost_black"),
        (0, 379, 342, 52, "UKONČIT HRU",     "pressed", "pressed_black"),
        (0, 497, 342, 52, "HLAVNÍ MENU",     "normal",  "ghost_black"),
        (0, 615, 342, 52, "HLAVNÍ MENU",     "hover",   "ghost_black"),
        (0, 910, 342, 52, "NASTAVENÍ",       "normal",  "ghost_black"),
        (0, 969, 342, 52, "NASTAVENÍ",       "pressed", "pressed_black"),
        # Right col (x=343)
        (343, 320, 342, 52, "ZPĚT K TIPŮM",    "normal",  "ghost_black"),
        (343, 436, 342, 56, "ZPĚT K TIPŮM",    "hover",   "ghost_black"),
        (343, 556, 342, 52, "ZPĚT K TIPŮM",    "pressed", "pressed_black"),
        (343, 615, 342, 52, "ULOŽIT / NAČÍST", "normal",  "ghost_black"),
        (343, 674, 342, 52, "ULOŽIT / NAČÍST", "hover",   "ghost_black"),
        (343, 732, 342, 52, "HLAVNÍ MENU",     "pressed", "pressed_black"),
        (343, 792, 342, 52, "SKRÝT TEXT",      "normal",  "ghost_black"),
        (343, 851, 342, 52, "SKRÝT TEXT",      "hover",   "ghost_black"),
        (343, 911, 342, 52, "SKRÝT TEXT",      "pressed", "pressed_black"),
        (343, 969, 342, 52, "NASTAVENÍ",       "hover",   "ghost_black"),
    ]
    orig = im.copy()
    for bx, by, bw, bh, label, st, tmode in en_buttons:
        sub = orig.crop((bx, by, bx + bw, by + bh))
        arr = np.array(sub)
        # Keep top 5px and bottom 5px (white border + glow!) 100% UNTOUCHED!
        m_top = 7 if bh >= 55 else 5
        m_bot = 7 if bh >= 55 else 5
        if st == "normal":
            # Solid black interior inside the white border
            arr[m_top:bh - m_bot, 64:bw - 20, 0:3] = 0
        else:
            # Sample clean red horizontal gradient strictly inside the border (row m_top and bh - m_bot - 1)
            ref_top = arr[m_top, 64:bw - 20, 0:3].astype(np.float32)
            ref_bot = arr[bh - m_bot - 1, 64:bw - 20, 0:3].astype(np.float32)
            clean_row = ((ref_top + ref_bot) / 2.0).astype(np.uint8)
            arr[m_top:bh - m_bot, 64:bw - 20, 0:3] = clean_row

        clean_btn = Image.fromarray(arr, mode="RGBA")
        im.paste(clean_btn, (bx, by))
        draw_higurashi_text(im, (bx + 62, by, bw - 78, bh), label, text_mode=tmode,
                            font_path=F_ARIAL_BD, max_size=23, pad_x=16)

    im.save(os.path.join(UI_CZ, "55_HigurashiMenu.png"))


def replace_close_pill(im, rect, st):
    """Exact Higurashi CLOSE button: white 2px rounded pill slightly below top edge, bold ZAVŘÍT overlapping top slightly."""
    x, y, w, h = rect
    im.paste(Image.new("RGBA", (w, h), (0, 0, 0, 0)), (x, y))
    # Original CLOSE pill occupies bottom ~36px of the 43px band so top of letters rises slightly over border!
    pill_h = 34
    pill_y = y + h - pill_h - 1
    pill = make_pill(w, pill_h, style=st, border_color=(255, 255, 255, 255), border_width=2, outer_glow=False)
    im.alpha_composite(pill, (x, pill_y))
    tmode = "ghost_black" if st == "normal" else ("white_outline" if st == "hover" else "pressed_black")
    draw_higurashi_text(im, (x, y, w, h), "ZAVŘÍT", text_mode=tmode,
                        font_path=F_ARIAL_BD, max_size=31, pad_x=24, y_shift=-1)


def build_close_atlas(fn, close_rows):
    im = Image.open(os.path.join(UI_ORIG, fn)).convert("RGBA")
    for y, st in close_rows:
        replace_close_pill(im, (1, y, 206, 43), st)
    im.save(os.path.join(UI_CZ, fn))


def build_chapter_preview():
    im = Image.open(os.path.join(UI_ORIG, "21_ChapterPreview.png")).convert("RGBA")
    rows = [(580, "Spustit"), (692, "Spustit"), (749, "Zpět"), (805, "Zpět")]
    arr_full = np.array(im)
    f = ImageFont.truetype(F_SEGOE_B, 28)
    for y0, label in rows:
        bar = arr_full[y0:y0+46, 0:485, :].copy()
        clean_rgb = bar[6, 20:240, 0:3].copy()
        bar[:, 20:240, 0:3] = clean_rgb
        arr_full[y0:y0+46, 0:485, :] = bar
    im = Image.fromarray(arr_full, mode="RGBA")
    draw = ImageDraw.Draw(im)
    for y0, label in rows:
        draw.text((38, y0 + 23), label, font=f, fill=(255, 255, 255, 255), anchor="lm")
    im.save(os.path.join(UI_CZ, "21_ChapterPreview.png"))


def build_prompt_higurashi():
    """
    41_PromptHigurashi.png (256x512):
    CRITICAL FIX:
      - Normal:  Black pill WITH crisp 1px WHITE rounded border + ghost_black text!
      - Hover:   Red pill   WITH crisp 1px BLACK border         + ghost_black text!
      - Pressed: Red pill   WITH crisp 1px BLACK border         + pressed_black text!
    """
    im = Image.open(os.path.join(UI_ORIG, "41_PromptHigurashi.png")).convert("RGBA")
    cells = [
        (0,  0, "ČEŠTINA", "pressed"),
        (1,  1, "ANO",     "normal"),
        (2,  0, "PŮVODNÍ", "pressed"),
        (2,  1, "NOVÁ",    "hover"),
        (3,  0, "NE",      "normal"),
        (3,  1, "PŮVODNÍ", "normal"),
        (4,  0, "NE",      "pressed"),
        (4,  1, "ČEŠTINA", "hover"),
        (5,  0, "ANO",     "hover"),
        (5,  1, "NOVÁ",    "normal"),
        (6,  0, "ČEŠTINA", "normal"),
        (7,  0, "NOVÁ",    "pressed"),
        (7,  1, "PŮVODNÍ", "hover"),
        (8,  1, "OK",      "normal"),
        (9,  1, "ANO",     "pressed"),
        (11, 0, "OK",      "pressed"),
        (12, 1, "OK",      "hover"),
        (13, 0, "NE",      "hover"),
    ]
    for r, c, label, st in cells:
        x = 0 if c == 0 else 91
        y = 219 + r * 21
        im.paste(Image.new("RGBA", (90, 20), (0, 0, 0, 0)), (x, y))
        bd_col = (255, 255, 255, 235) if st == "normal" else (15, 10, 12, 230)
        pill = make_pill(90, 20, style=st, border_color=bd_col, border_width=1, outer_glow=False)
        im.alpha_composite(pill, (x, y))
        tmode = "pressed_black" if st == "pressed" else "ghost_black"
        draw_higurashi_text(im, (x, y, 90, 20), label, text_mode=tmode,
                            font_path=F_ARIAL_NB, max_size=14, pad_x=12)
    im.save(os.path.join(UI_CZ, "41_PromptHigurashi.png"))


def build_main_ui():
    """
    51_MainUI.png (256x256):
    Quick Save / Quick Load pills WITH crisp 2px WHITE rounded border!
    Normal: ghost_black, Hover: white_outline, Pressed: pressed_black!
    """
    im = Image.open(os.path.join(UI_ORIG, "51_MainUI.png")).convert("RGBA")
    pills = [
        (0,   164, 118, 23, "RYCHLÉ ULOŽENÍ", "normal",  "ghost_black"),
        (119, 164, 118, 23, "RYCHLÉ ULOŽENÍ", "hover",   "white_outline"),
        (0,   199, 118, 23, "RYCHLÉ NAČTENÍ", "normal",  "ghost_black"),
        (119, 198, 118, 24, "RYCHLÉ NAČTENÍ", "pressed", "pressed_black"),
        (0,   232, 118, 24, "RYCHLÉ ULOŽENÍ", "pressed", "pressed_black"),
        (119, 233, 118, 23, "RYCHLÉ NAČTENÍ", "hover",   "white_outline"),
    ]
    for x, y, w, h, label, st, tmode in pills:
        im.paste(Image.new("RGBA", (w, h), (0, 0, 0, 0)), (x, y))
        # Pill sits on bottom 19px of the 23px band with 2px crisp white border
        pill = make_pill(w, 19, style=st, border_color=(255, 255, 255, 255), border_width=2, outer_glow=False)
        im.alpha_composite(pill, (x, y + h - 19))
        draw_higurashi_text(im, (x, y, w, h), label, text_mode=tmode,
                            font_path=F_ARIAL_NB, max_size=13, pad_x=10, y_shift=-1)
    im.save(os.path.join(UI_CZ, "51_MainUI.png"))


def build_saveload_higurashi():
    im = Image.open(os.path.join(UI_ORIG, "25_saveloadhigurashi.png")).convert("RGBA")
    replace_close_pill(im, (1,   892, 206, 43), "pressed")
    replace_close_pill(im, (1,   936, 206, 43), "normal")
    replace_close_pill(im, (212, 980, 206, 43), "hover")
    im.save(os.path.join(UI_CZ, "25_saveloadhigurashi.png"))


def build_tips_prefab_and_back():
    # 45_tipsback.png
    im = Image.open(os.path.join(UI_ORIG, "45_tipsback.png")).convert("RGBA")
    pill = make_pill(442, 78, style="hover", border_color=(0, 0, 0, 255), border_width=4, outer_glow=False)
    im.alpha_composite(pill, (2, 12))
    draw = ImageDraw.Draw(im)
    f_big = ImageFont.truetype(F_ARIAL_BD, 46)
    f_sub = ImageFont.truetype(F_ARIAL_BD, 18)
    draw.text((223, 38), "TIPY", font=f_big, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255), anchor="mm")
    draw.text((223, 70), "MENU TIPŮ", font=f_sub, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="mm")
    im.save(os.path.join(UI_CZ, "45_tipsback.png"))

    # 24_TipsPrefab.png: 3 EXIT pills WITH crisp 2px WHITE border!
    tp = Image.open(os.path.join(UI_ORIG, "24_TipsPrefab.png")).convert("RGBA")
    arr = np.array(tp)
    for (rx0, ry0, rx1, ry1, st) in [
        (476, 1368, 725, 1442, "hover"),
        (1436, 1515, 1682, 1595, "hover"),
        (1676, 1515, 1922, 1595, "normal"),
    ]:
        sub = arr[ry0:ry1, rx0:rx1, 3] > 20
        ys, xs = np.nonzero(sub)
        if len(xs):
            bx0, by0 = rx0 + int(xs.min()), ry0 + int(ys.min())
            bw, bh = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
            tp.paste(Image.new("RGBA", (bw, bh), (0, 0, 0, 0)), (bx0, by0))
            pill_h = max(36, bh - 12)
            pill = make_pill(bw, pill_h, style=st, border_color=(255, 255, 255, 255), border_width=2, outer_glow=False)
            tp.alpha_composite(pill, (bx0, by0 + bh - pill_h - 1))
            tmode = "ghost_black" if st == "normal" else "white_outline"
            draw_higurashi_text(tp, (bx0, by0, bw, bh), "ZPĚT", text_mode=tmode,
                                font_path=F_ARIAL_BD, max_size=46, pad_x=28, y_shift=-2)
    tp.save(os.path.join(UI_CZ, "24_TipsPrefab.png"))


def build_config_bg_red():
    """47_configbg.png (1024x768) - active 07th-Mod red Config screen."""
    im = Image.open(os.path.join(UI_ORIG, "47_configbg.png")).convert("RGBA")
    hdr = make_pill(270, 74, style="hover", border_color=None, border_width=0)
    im.paste(hdr.crop((34, 0, 270, 74)), (0, 27), hdr.crop((34, 0, 270, 74)))
    draw = ImageDraw.Draw(im)
    f_h1 = ImageFont.truetype(F_ARIAL_BD, 33)
    f_h2 = ImageFont.truetype(F_ARIAL_BD, 14)
    draw.text((14, 54), "NASTAVENÍ", font=f_h1, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="lm")
    draw.text((16, 82), "SYSTÉMOVÉ VOLBY", font=f_h2, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255), anchor="lm")

    arr = np.array(im)
    labels = [
        "PRŮHLEDNOST TEXTOVÉHO POLE",
        "HLASITOST DABINGU",
        "HLASITOST HUDBY",
        "HLASITOST ZVUKOVÝCH EFEKTŮ",
        "RYCHLOST TEXTU",
        "RYCHLOST AUTOMATICKÉHO ČTENÍ",
        "PŘESKAKOVAT NEPŘEČTENÝ TEXT",
        "SKRÝT ROZHRANÍ",
        "MENU PRAVÝM TLAČÍTKEM",
        "ZOBRAZOVAT POTVRZENÍ",
        "GRAFIKA POSTAV",
        "JAZYK",
        "ROZLIŠENÍ",
    ]
    red_col = (arr[:, 255, 0].astype(int) - arr[:, 255, 1].astype(int)) > 80
    bars = []
    in_b = False
    for y, v in enumerate(red_col):
        if v and not in_b:
            s = y; in_b = True
        elif not v and in_b:
            if y - s > 20:
                bars.append((s, y))
            in_b = False
    if in_b and len(red_col) - s > 20:
        bars.append((s, len(red_col)))

    assert len(bars) == 13, f"Expected 13 config bars, found {len(bars)}: {bars}"

    for (y0, y1), label in zip(bars, labels):
        clean = ((arr[y0+2:y0+5, 245:690, :].astype(np.float32).mean(axis=0) +
                  arr[y1-5:y1-2, 245:690, :].astype(np.float32).mean(axis=0)) / 2.0).astype(np.uint8)
        arr[y0+2:y1-2, 245:690, :] = clean

    bg_gray = arr[720, 500, :].copy()
    arr[668:705, 440:1024, :] = bg_gray

    im = Image.fromarray(arr, mode="RGBA")
    draw = ImageDraw.Draw(im)
    for (y0, y1), label in zip(bars, labels):
        f = fit_font(label, F_ARIAL_BD, 21, 420)
        draw.text((264, (y0 + y1) // 2), label, font=f, fill=(255, 255, 255, 255),
                  stroke_width=2, stroke_fill=(0, 0, 0, 220), anchor="lm")

    f_foot = ImageFont.truetype(F_ARIAL_BD, 15)
    draw.text((1012, 682), "* Některé herní prvky jsou ve vyšších rozlišeních škálovány.", font=f_foot,
              fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 230), anchor="rm")
    draw.text((22, 682), "Přeložil bendr251 pomocí Gemini Neon  •  v1.5.4", font=f_foot,
              fill=(255, 235, 238, 255), stroke_width=2, stroke_fill=(0, 0, 0, 235), anchor="lm")
    im.save(os.path.join(UI_CZ, "47_configbg.png"))


def build_saveload_bg():
    im = Image.open(os.path.join(UI_ORIG, "39_saveloadbg.png")).convert("RGBA")
    arr = np.array(im)

    clean_top = ((arr[17:20, 0:300, :].astype(np.float32).mean(axis=0) +
                  arr[42:45, 0:300, :].astype(np.float32).mean(axis=0)) / 2.0).astype(np.uint8)
    arr[17:45, 10:300, :] = clean_top[10:300, :]

    qbars = [(644, 670), (680, 706), (715, 741)]
    for (y0, y1) in qbars:
        clean_rgb = arr[y0 - 2, 40:360, 0:3].copy()
        for row in range(y0, y1):
            arr[row, 40:360, 0:3] = clean_rgb

    im = Image.fromarray(arr, mode="RGBA")
    draw = ImageDraw.Draw(im)
    f_hdr = ImageFont.truetype(F_ARIAL_BD, 24)
    draw.text((18, 31), "ULOŽIT A NAČÍST", font=f_hdr, fill=(255, 255, 255, 255),
              stroke_width=2, stroke_fill=(0, 0, 0, 230), anchor="lm")

    f_qs = ImageFont.truetype(F_ARIAL_BD, 21)
    for idx, (y0, y1) in enumerate(qbars, 1):
        draw.text((48, (y0 + y1) // 2), f"Rychlé uložení {idx}", font=f_qs, fill=(255, 255, 255, 255),
                  stroke_width=2, stroke_fill=(0, 0, 0, 230), anchor="lm")

    im.save(os.path.join(UI_CZ, "39_saveloadbg.png"))


def build_sg_menu():
    im = Image.open(os.path.join(UI_ORIG, "35_SGMenu990000.png")).convert("RGBA")
    arr = np.array(im)

    clean_top = ((arr[18:21, 0:300, :].astype(np.float32).mean(axis=0) +
                  arr[43:46, 0:300, :].astype(np.float32).mean(axis=0)) / 2.0).astype(np.uint8)
    arr[18:46, 10:300, :] = clean_top[10:300, :]

    bg_row = arr[600, :, :].copy()
    arr[130:530, 20:540, :] = bg_row[20:540, :]

    im = Image.fromarray(arr, mode="RGBA")
    draw = ImageDraw.Draw(im)
    f_hdr = ImageFont.truetype(F_ARIAL_BD, 24)
    draw.text((18, 32), "SYSTÉMOVÉ MENU", font=f_hdr, fill=(255, 255, 255, 255),
              stroke_width=2, stroke_fill=(0, 0, 0, 230), anchor="lm")

    f_title = ImageFont.truetype(F_SEGOE_B, 21)
    f_main = ImageFont.truetype(F_SEGOE_B, 21)
    f_sub = ImageFont.truetype(F_SEGOE_B, 14)

    draw.text((38, 150), "- Klávesové zkratky 07th-Modu -", font=f_title, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    draw.text((38, 205), "F1 = Přepnout režim NVL / ADV", font=f_main, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    draw.text((38, 233), "F2 = Úroveň shody dabingu (min 0, max 5)", font=f_main, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    draw.text((92, 261), "Max = Plný PS3 scénář s dabingem (místy cenzurováno)", font=f_sub, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    draw.text((92, 279), "Min = Původní PC scénář s dabingem, kde sedí (bez cenzury)", font=f_sub, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))
    draw.text((92, 297), "Výchozí úroveň (2) nabízí nejvyváženější zážitek", font=f_sub, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))

    draw.text((38, 330), "F5 = Rychlé uložení", font=f_main, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    draw.text((38, 358), "F7 = Rychlé načtení", font=f_main, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))

    draw.text((46, 404), "7 = Zapnout/vypnout pohyb rtů", font=f_main, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    draw.text((98, 431), "Pouze pro konzolové sprity", font=f_sub, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))

    draw.text((46, 456), "P = Přepnout styl grafiky", font=f_main, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 255))
    draw.text((98, 483), "Konzolová, Remake, Původní", font=f_sub, fill=(255, 255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0, 255))

    im.save(os.path.join(UI_CZ, "35_SGMenu990000.png"))


def build_dialogs():
    """
    CRITICAL FIX: Preserve the crisp 2px WHITE TOP BORDER line of every dialog box!
    Sample the exact vertical slice of the clean top white border (at x=34 where there's no text!)
    and tile it horizontally across the cleared text area BEFORE drawing the white-glowing black title!
    """
    small = [
        ("31_dialog_areyousure.png", "OPRAVDU?"),
        ("34_dialog_delete.png",     "SMAZAT ULOŽENÍ?"),
        ("50_dialog_exit.png",       "UKONČIT KAPITOLU?"),
    ]
    for fn, label in small:
        im = Image.open(os.path.join(UI_ORIG, fn)).convert("RGBA")
        arr = np.array(im)
        # Column x=35 has clean transparent top + crisp 2px white border + solid black interior!
        clean_col = arr[0:44, 35, :].copy()
        for col in range(36, 304):
            arr[0:44, col, :] = clean_col
        im = Image.fromarray(arr, mode="RGBA")
        draw_higurashi_text(im, (0, 2, 349, 44), label, text_mode="ghost_black",
                            font_path=F_ARIAL_BD, max_size=28, pad_x=40)
        im.save(os.path.join(UI_CZ, fn))

    big = [
        ("33_dialog_load.png", "NAČÍST POZICI?"),
        ("44_dialog_save.png", "ULOŽIT POZICI?"),
        ("28_dialog_edit.png", "UPRAVIT POPIS?"),
    ]
    for fn, label in big:
        im = Image.open(os.path.join(UI_ORIG, fn)).convert("RGBA")
        arr = np.array(im)
        # Column x=60 has clean transparent top + crisp 2px white border + solid black interior!
        clean_col = arr[0:40, 60, :].copy()
        for col in range(110, 376):
            arr[0:40, col, :] = clean_col
        im = Image.fromarray(arr, mode="RGBA")
        draw_higurashi_text(im, (0, 2, 486, 40), label, text_mode="ghost_black",
                            font_path=F_ARIAL_BD, max_size=25, pad_x=60)
        im.save(os.path.join(UI_CZ, fn))

    # Language dialog (349x173): clear entire top English text area cleanly and align 2px white top border seamlessly
    im = Image.open(os.path.join(UI_ORIG, "27_dialog_language.png")).convert("RGBA")
    arr = np.array(im)
    # Find exact white top border row near x=20..30 (actually original dialog rounded box starts at y=47..49)
    arr[0:48, :, :] = 0
    arr[48:50, 34:315, :] = [255, 255, 255, 255]
    arr[50:60, 34:315, :] = [0, 0, 0, 255]
    # Remove any stray dark pixels from old "P" / "." just outside corners (y=42..52, x=0..25 & x=324..349)
    arr[35:48, 0:349, :] = 0
    im = Image.fromarray(arr, mode="RGBA")
    draw_higurashi_text(im, (0, 26, 349, 44), "VYBER JAZYK.", text_mode="ghost_black",
                        font_path=F_ARIAL_BD, max_size=25, pad_x=40)
    im.save(os.path.join(UI_CZ, "27_dialog_language.png"))


def _pack_unity_str(text):
    b = text.encode("utf-8")
    pad = (4 - (len(b) % 4)) % 4
    return int(len(b)).to_bytes(4, "little") + b + (b"\x00" * pad)


def _read_unity_str(raw, pos):
    slen = int.from_bytes(raw[pos:pos+4], "little")
    s = raw[pos+4:pos+4+slen].decode("utf-8", errors="replace")
    nxt = (pos + 4 + slen + 3) & ~3
    return s, nxt


def pack_to_sharedassets():
    import UnityPy
    env = UnityPy.load(BACKUP_ASSETS)
    cz_by_pid = {}
    for fn in os.listdir(UI_CZ):
        if fn.endswith(".png") and "_" in fn:
            pid = int(fn.split("_", 1)[0])
            cz_by_pid[pid] = os.path.join(UI_CZ, fn)

    script_names = {}
    for obj in env.objects:
        if obj.type.name == "MonoScript":
            d = obj.read(check_read=False)
            script_names[obj.path_id] = getattr(d, "m_ClassName", "")

    ui_label_map = {
        "All-Cast Review Session": "Závěrečná debata",
        "Chapter Jump":            "Výběr kapitoly",
        "View TIPS":               "Zobrazit TIPY",
        "Back":                    "Zpět",
        "Fullscreen":              "Celá obrazovka",
        "English":                 "Čeština",
        "Remake":                  "Remake",
        "Console":                 "Konzole",
        "ON":                      "ZAP",
        "OFF":                     "VYP",
        "Hide Window":             "Skrýt okno",
        "Standard 1280x720":       "Výchozí 1280x720",
        "Show Menu":               "Zobrazit menu",
        "Continue":                "Pokračovat",
        "Save & Load":             "Uložit / Načíst",
        "View All TIPS":           "Všechny TIPY",
        "View New TIPS":           "Nové TIPY",
    }

    replaced_tex = 0
    replaced_mb = 0
    for obj in env.objects:
        if obj.type.name == "Texture2D" and obj.path_id in cz_by_pid:
            d = obj.read(check_read=False)
            new_img = Image.open(cz_by_pid[obj.path_id]).convert("RGBA")
            assert new_img.size == (d.m_Width, d.m_Height), f"Size mismatch for {obj.path_id}: {new_img.size} vs {(d.m_Width, d.m_Height)}"
            d.image = new_img
            d.save()
            replaced_tex += 1
        elif obj.type.name == "MonoBehaviour":
            raw = obj.get_raw_data()
            if len(raw) < 36:
                continue
            spid = int.from_bytes(raw[20:28], "little", signed=True)
            cls = script_names.get(spid, "")
            if cls == "TextRefresher":
                s1, p2 = _read_unity_str(raw, 32)
                s2, p3 = _read_unity_str(raw, p2)
                if s1 in ui_label_map:
                    new_s1 = ui_label_map[s1]
                    new_s2 = "Čeština" if s1 == "English" else s2
                    new_raw = raw[:32] + _pack_unity_str(new_s1) + _pack_unity_str(new_s2) + raw[p3:]
                    obj.set_raw_data(new_raw)
                    replaced_mb += 1
            elif cls == "TextMeshPro":
                s1, p2 = _read_unity_str(raw, 32)
                if s1 in ui_label_map:
                    new_s1 = ui_label_map[s1]
                    new_raw = raw[:32] + _pack_unity_str(new_s1) + raw[p2:]
                    obj.set_raw_data(new_raw)
                    replaced_mb += 1

    out_work = os.path.join(WORK_ROOT, "work", "sharedassets0.assets")
    with open(out_work, "wb") as f:
        f.write(env.file.save())
    import shutil
    shutil.copy2(out_work, GAME_ASSETS)
    print(f"Successfully packed {replaced_tex} UI textures + {replaced_mb} UI labels into sharedassets0.assets!")


if __name__ == "__main__":
    build_title_higurashi()
    build_higurashi_menu()
    build_close_atlas("23_ConfigHigurashi.png", [(248, "normal"), (380, "pressed"), (424, "hover")])
    build_close_atlas("20_Backlog.png", [(292, "pressed"), (380, "hover"), (468, "normal")])
    build_chapter_preview()
    build_prompt_higurashi()
    build_main_ui()
    build_saveload_higurashi()
    build_tips_prefab_and_back()
    build_config_bg_red()
    build_saveload_bg()
    build_sg_menu()
    build_dialogs()
    print("Generated all pixel-faithful Czech UI textures in:", UI_CZ)
    if "--pack" in sys.argv:
        pack_to_sharedassets()
