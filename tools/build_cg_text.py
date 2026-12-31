#!/usr/bin/env python3
"""
Generate localized Czech text graphics for:
  - StreamingAssets/CG/text/     (monologue_oni1..3, si_onikakusi, tyuui, tyuui2, oni_usoda)
  - StreamingAssets/CG/scenario/ (description, shortcuts, title)
  - StreamingAssets/CG/tips/     (onik001..onik014_02)
Outputs to Překlad/work/cg_cz/ AND copies to the game's StreamingAssets/CG/.
"""

import os
import math
import random
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

WORK_ROOT = r"E:\Higurashi Překlad\Překlad"
BACKUP_ROOT = os.path.join(WORK_ROOT, "backup_original")
OUT_ROOT = os.path.join(WORK_ROOT, "work", "cg_cz")
GAME_CG = r"E:\Higurashi Překlad\Higurashi When They Cry\HigurashiEp01_Data\StreamingAssets\CG"

FONTS_DIR = r"C:\Windows\Fonts"
F_GEORGIA = os.path.join(FONTS_DIR, "georgia.ttf")
F_GEORGIA_I = os.path.join(FONTS_DIR, "georgiai.ttf")
F_GEORGIA_B = os.path.join(FONTS_DIR, "georgiab.ttf")
F_SEGOE_SC = os.path.join(FONTS_DIR, "segoesc.ttf")
F_SEGOE_SC_B = os.path.join(FONTS_DIR, "segoescb.ttf")
F_SEGOE_B = os.path.join(FONTS_DIR, "segoeuib.ttf")
F_ARIAL_NB = os.path.join(FONTS_DIR, "ARIALNB.TTF")
F_ARIAL_BD = os.path.join(FONTS_DIR, "arialbd.ttf")
F_IMPACT = os.path.join(FONTS_DIR, "impact.ttf")
F_PALATINO_I = os.path.join(FONTS_DIR, "palai.ttf")

for sub in ["text", "scenario", "tips"]:
    os.makedirs(os.path.join(OUT_ROOT, sub), exist_ok=True)


def draw_outlined_text(draw, pos, text, font, fill=(255, 255, 255, 255),
                       stroke_color=(0, 0, 0, 255), stroke_width=4, anchor="la"):
    draw.text(pos, text, font=font, fill=fill,
              stroke_width=stroke_width, stroke_fill=stroke_color, anchor=anchor)


def draw_centered_block(img, paragraphs, font_path, font_size, fill, line_gap=1.35, para_gap=1.8, y_offset=0):
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(font_path, font_size)
    w, h = img.size

    # Measure total height
    line_h = int(font_size * line_gap)
    p_gap = int(font_size * para_gap)
    total_h = 0
    for pi, lines in enumerate(paragraphs):
        total_h += len(lines) * line_h
        if pi < len(paragraphs) - 1:
            total_h += p_gap - line_h

    y = (h - total_h) // 2 + y_offset
    for pi, lines in enumerate(paragraphs):
        for line in lines:
            draw.text((w // 2, y), line, font=font, fill=fill, anchor="mt")
            y += line_h
        y += (p_gap - line_h)


def build_cg_text():
    out_dir = os.path.join(OUT_ROOT, "text")

    # 1. monologue_oni1.png (1920x1080, black bg, white serif)
    im = Image.new("RGB", (1920, 1080), (0, 0, 0))
    draw_centered_block(
        im,
        [
            ["Zpočátku jsem byl jen trochu neklidný."],
            ["Ublížit někomu mě tehdy ani ve snu nenapadlo."],
            ["Jenže neklid brzy vystřídala", "osamělost, pochybnosti a ještě horší věci."],
            ["A potom... mou mysl nakonec nadobro", "ovládl onen zvrácený vražedný úmysl."],
        ],
        F_GEORGIA, 50, (255, 255, 255), line_gap=1.3, para_gap=2.0
    )
    im.save(os.path.join(out_dir, "monologue_oni1.png"))

    # 2. monologue_oni2.png (1920x1080, black bg, white serif)
    im = Image.new("RGB", (1920, 1080), (0, 0, 0))
    draw_centered_block(
        im,
        [
            ["Chlapec udělal první krok vstříc nenávratně ztraceným všedním dnům,"],
            ["aniž by tušil, že kráčí přímo do propasti."],
        ],
        F_GEORGIA, 50, (255, 255, 255), line_gap=1.3, para_gap=2.2
    )
    im.save(os.path.join(out_dir, "monologue_oni2.png"))

    # 3. monologue_oni3.png (2560x1440, transparent/white bg? Wait: check original alpha!)
    orig3 = Image.open(os.path.join(BACKUP_ROOT, "CG_text", "monologue_oni3.png")).convert("RGBA")
    # Check corner alpha of monologue_oni3 to match whether it's transparent with black text or white bg
    corner = orig3.getpixel((0, 0))
    if corner[3] < 10:
        im = Image.new("RGBA", orig3.size, (0, 0, 0, 0))
    else:
        im = Image.new("RGBA", orig3.size, (255, 255, 255, 255))
    draw_centered_block(
        im,
        [
            ["Tragédie zrozená z touhy věřit."],
            ["Jsou to slzy pokání, nebo slzy zášti?"],
        ],
        F_GEORGIA_I, 66, (0, 0, 0, 255), line_gap=1.3, para_gap=2.3
    )
    im.save(os.path.join(out_dir, "monologue_oni3.png"))

    # 4. tyuui.png (2560x1440, black bg, white italic serif)
    im = Image.new("RGB", (2560, 1440), (0, 0, 0))
    draw_centered_block(
        im,
        [
            ["Tento příběh je smyšlený."],
            ["Jakákoli podobnost se skutečnými osobami", "či organizacemi je čistě náhodná."],
        ],
        F_GEORGIA_I, 66, (255, 255, 255), line_gap=1.3, para_gap=2.3
    )
    im.save(os.path.join(out_dir, "tyuui.png"))

    # 5. tyuui2.png (2560x1440, black bg, white italic serif)
    im = Image.new("RGB", (2560, 1440), (0, 0, 0))
    draw = ImageDraw.Draw(im)
    f_big = ImageFont.truetype(F_GEORGIA_I, 108)
    f_sub = ImageFont.truetype(F_GEORGIA_I, 64)
    draw.text((1280, 600), "Léta Páně 1983", font=f_big, fill=(255, 255, 255), anchor="mm")
    draw.text((1280, 770), "Časné léto 58. roku éry Shouwa.", font=f_sub, fill=(255, 255, 255), anchor="mm")
    im.save(os.path.join(out_dir, "tyuui2.png"))

    # 6. si_onikakusi.png (1920x1080, black bg, script poem + Frederica Bernkastel signature)
    # Keep bottom-right signature area from original!
    orig_si = Image.open(os.path.join(BACKUP_ROOT, "CG_text", "si_onikakusi.png")).convert("RGBA")
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 255))
    # Copy bottom-right Frederica Bernkastel signature (x >= 1350, y >= 920)
    sig = orig_si.crop((1350, 920, 1920, 1080))
    im.paste(sig, (1350, 920), sig)
    draw_centered_block(
        im,
        [
            ["Prosím, nezoufej nad sebou.", "I kdyby ti svět neodpustil, já ti odpustím."],
            ["Prosím, nezoufej nad sebou.", "I kdybys ty neodpustil světu, já ti odpustím."],
            ["Tak mi prosím pověz.", "Co musím udělat, abys odpustil ty mně?"],
        ],
        F_SEGOE_SC, 46, (255, 255, 255, 255), line_gap=1.45, para_gap=2.2, y_offset=-20
    )
    im.save(os.path.join(out_dir, "si_onikakusi.png"))

    # 7. oni_usoda.png (1920x1080, transparent bg, huge dramatic black brush-style "LŽEŠ!")
    orig_uso = Image.open(os.path.join(BACKUP_ROOT, "CG_text", "oni_usoda.png")).convert("RGBA")
    im = Image.new("RGBA", orig_uso.size, (0, 0, 0, 0))
    # Render tall dramatic "LŽEŠ!" onto a high-res mask and apply subtle organic rough brush edge displacement
    mask = Image.new("L", (1920, 1080), 0)
    md = ImageDraw.Draw(mask)
    font_uso = ImageFont.truetype(F_IMPACT, 620)
    # Draw letter by letter slightly jittered for raw horror hand-brushed feel
    letters = [("L", -630, 20, -2), ("Ž", -280, -15, 2), ("E", 100, 15, -1), ("Š", 460, -10, 3), ("!", 760, 0, 5)]
    for ch, dx, dy, ang in letters:
        tmp = Image.new("L", (600, 1000), 0)
        td = ImageDraw.Draw(tmp)
        td.text((300, 540), ch, font=font_uso, fill=255, anchor="mm")
        # Stretch vertically slightly like original tall brush strokes
        tmp = tmp.resize((520, 1080), Image.Resampling.LANCZOS)
        tmp = tmp.rotate(ang, resample=Image.Resampling.BICUBIC, expand=False)
        px = 960 + dx - tmp.width // 2
        py = dy
        mask.paste(tmp, (px, py), tmp)

    # Organic ink-brush roughening via smooth noise displacement on edges
    arr = np.array(mask, dtype=np.float32)
    rng = np.random.default_rng(1983)
    noise = rng.normal(0, 1, (1080 // 6, 1920 // 6)).astype(np.float32)
    noise_img = Image.fromarray(((noise * 40) + 128).clip(0, 255).astype(np.uint8)).resize((1920, 1080), Image.Resampling.BICUBIC)
    noise_arr = (np.array(noise_img, dtype=np.float32) - 128.0) / 128.0
    # Blur mask slightly and threshold with noise for brushy edges
    blurred = np.array(mask.filter(ImageFilter.GaussianBlur(radius=6)), dtype=np.float32)
    rough = ((blurred + noise_arr * 85.0) > 120.0).astype(np.uint8) * 255
    rough_img = Image.fromarray(rough).filter(ImageFilter.GaussianBlur(radius=1.2))
    black_layer = Image.new("RGBA", (1920, 1080), (0, 0, 0, 255))
    im.paste(black_layer, (0, 0), rough_img)
    im.save(os.path.join(out_dir, "oni_usoda.png"))

    print("Built CG/text PNGs successfully.")


def build_cg_scenario():
    out_dir = os.path.join(OUT_ROOT, "scenario")

    # 1. description.png (1920x1080, transparent bg, white bold italic text with black outline, red 'C' optional)
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    f_hdr = ImageFont.truetype(F_GEORGIA_B, 34)
    f_txt = ImageFont.truetype(F_GEORGIA_I, 36)
    x = 360
    y = 405
    draw_outlined_text(draw, (x, y), "- Kapitola Uneseni démony -", f_hdr, stroke_width=5)
    y += 85
    lines1 = [
        "Vítej ve světě Higurashi When They Cry.",
        "Kapitola Onikakushi je branou, která tě do tohoto světa zavede.",
        "Pohodlně se usaď a vychutnej si život v Hinamizawě naplno.",
    ]
    for ln in lines1:
        draw_outlined_text(draw, (x, y), ln, f_txt, stroke_width=5)
        y += 48
    y += 38
    lines2 = [
        "Obtížnost této kapitoly je mimořádně vysoká,",
        "ale věříme, že si odměnu za rozluštění užiješ.",
    ]
    for ln in lines2:
        draw_outlined_text(draw, (x, y), ln, f_txt, stroke_width=5)
        y += 48
    im.save(os.path.join(out_dir, "description.png"))

    # 2. shortcuts.png (1920x1080, transparent bg)
    im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    f_hdr = ImageFont.truetype(F_SEGOE_B, 34)
    f_main = ImageFont.truetype(F_SEGOE_B, 34)
    f_sub = ImageFont.truetype(F_SEGOE_B, 22)

    draw_outlined_text(draw, (360, 405), "- Klávesové zkratky 07th-Modu -", f_hdr, stroke_width=5)

    left = [
        ("M = Zvýšit hlasitost dabingu", 490),
        ("N = Snížit hlasitost dabingu", 535),
        ("Levý Shift + M = Hlasitost dabingu 100", 580),
        ("Levý Shift + N = Hlasitost dabingu 0", 625),
        ("F1 = Přepnout režim NVL / ADV", 675),
        ("F2 = Úroveň shody dabingu (min 0, max 5)", 720),
    ]
    for txt, yy in left:
        draw_outlined_text(draw, (360, yy), txt, f_main, stroke_width=5)

    sub_left = [
        ("Max = Plný PS3 scénář s dabingem (místy cenzurováno)", 768),
        ("Min = Původní PC scénář s dabingem, kde sedí (bez cenzury)", 798),
        ("Výchozí úroveň (2) nabízí nejvyváženější zážitek", 828),
    ]
    for txt, yy in sub_left:
        draw_outlined_text(draw, (450, yy), txt, f_sub, stroke_width=4)

    right = [
        ("F5 = Rychlé uložení", 490),
        ("F7 = Rychlé načtení", 535),
        ("7 = Zapnout/vypnout pohyb rtů", 580),
        ("F10 = Menu 07th-Modu", 655),
    ]
    for txt, yy in right:
        draw_outlined_text(draw, (1080, yy), txt, f_main, stroke_width=5)
    draw_outlined_text(draw, (1145, 622), "(pouze pro PS3 sprity)", f_sub, stroke_width=4)
    im.save(os.path.join(out_dir, "shortcuts.png"))

    # 3. title.png (keep "Onikakushi" calligraphy from original, replace "~ Opening ~" with "~ Úvod ~")
    orig_title = Image.open(os.path.join(BACKUP_ROOT, "CG_scenario", "title.png")).convert("RGBA")
    im = orig_title.copy()
    # Clear the "~ Opening ~" region (y: 205..280, x: 250..620)
    clear_box = Image.new("RGBA", (370, 80), (0, 0, 0, 0))
    im.paste(clear_box, (250, 200))
    draw = ImageDraw.Draw(im)
    f_sub = ImageFont.truetype(F_GEORGIA_I, 40)
    draw_outlined_text(draw, (410, 232), "~ Úvod ~", f_sub, stroke_width=4, anchor="mm")
    im.save(os.path.join(out_dir, "title.png"))

    print("Built CG/scenario PNGs successfully.")


def make_red_pill(w, h):
    """Create glossy dark-to-crimson horizontal gradient rounded pill matching original Higurashi tips cards."""
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    xs = np.linspace(-1.0, 1.0, w)
    ys = np.linspace(-1.0, 1.0, h)
    xv, yv = np.meshgrid(xs, ys)
    # Center bright crimson fading to very dark red at left/right edges
    radial = np.clip(1.0 - (xv ** 2) * 0.78, 0.15, 1.0)
    # Subtle vertical gloss (darker top/bottom edge, brighter lower-middle)
    vert = np.clip(1.0 - ((yv - 0.15) ** 2) * 0.55, 0.35, 1.0)
    r = (195 * radial * vert).clip(0, 255).astype(np.uint8)
    g = (18 * radial * vert).clip(0, 255).astype(np.uint8)
    b = (18 * radial * vert).clip(0, 255).astype(np.uint8)
    arr[:, :, 0] = r
    arr[:, :, 1] = g
    arr[:, :, 2] = b
    arr[:, :, 3] = 255
    pill = Image.fromarray(arr, mode="RGBA")

    # Rounded mask
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=255)
    pill.putalpha(mask)
    return pill


def build_cg_tips():
    out_dir = os.path.join(OUT_ROOT, "tips")
    cards = {
        "onik001.png": [
            "Máme smíšené ročníky?",
            "Nemáme školní uniformy?",
        ],
        "onik002.png": [
            "Sídlo rodiny Maebara",
            "Brutální vražda na stavbě přehrady (novinový článek)",
        ],
        "onik003.png": [
            "Projekt přehrady v Hinamizawě",
            "Speciální reportáž z týdeníku",
        ],
        "onik004.png": [
            "Co je to vlastně za jméno, Rena?",
        ],
        "onik005.png": [
            "Obecní oběžník",
        ],
        "onik009_02.png": [
            "Smrtelný pád manželů Houjouových",
            "Úmrtí šintoistického kněze ze svatyně Furude",
            "Vražda ženy v domácnosti",
            "Záznam z vysílačky",
        ],
        "onik010.png": [
            "Pachatelů bylo víc než čtyři?",
            "Záznam z vyšetřování",
        ],
        "onik011.png": [
            "Sdělení náčelníka policie",
        ],
        "onik012.png": [
            "Jaká droga vyvolává sebevražedné sklony?",
            "Výhrůžka",
        ],
        "onik013.png": [
            "Není mu zrovna nejlíp",
        ],
        "onik014_02.png": [
            "Rozdvojená osobnost???",
            "V obchodě Seventh Mart",
        ],
    }

    f_hdr = ImageFont.truetype(F_ARIAL_NB, 84)
    f_sub = ImageFont.truetype(F_ARIAL_BD, 40)

    for fn, titles in cards.items():
        im = Image.new("RGB", (1920, 1080), (0, 0, 0))
        draw = ImageDraw.Draw(im)

        # Header matching original "NEW TIPS UNLOCKED / TIPS ACQUIRED"
        # Decorative white curved underline bar + text
        draw.rounded_rectangle([620, 220, 1300, 345], radius=60, outline=(255, 255, 255), width=6)
        # Mask top part of box so text sits cleanly on top
        draw.rectangle([610, 210, 1310, 290], fill=(0, 0, 0))
        draw.text((960, 268), "NOVÉ TIPY ODEMČENY", font=f_hdr, fill=(0, 0, 0),
                  stroke_width=5, stroke_fill=(255, 255, 255), anchor="mm")
        # Clear area for subtitle on bottom edge of curve
        draw.rectangle([805, 315, 1115, 365], fill=(0, 0, 0))
        draw.text((960, 340), "ZÍSKANÉ TIPY", font=f_sub, fill=(255, 255, 255),
                  stroke_width=3, stroke_fill=(0, 0, 0), anchor="mm")

        # Draw red pills
        pill_w = 720
        pill_h = 72
        gap = 22
        start_y = 400
        for idx, title in enumerate(titles):
            pill = make_red_pill(pill_w, pill_h)
            px = (1920 - pill_w) // 2
            py = start_y + idx * (pill_h + gap)
            im.paste(pill, (px, py), pill)

            # Auto-fit font size inside pill width
            fsize = 36
            while fsize > 20:
                ft = ImageFont.truetype(F_ARIAL_NB, fsize)
                bbox = draw.textbbox((0, 0), title, font=ft)
                if (bbox[2] - bbox[0]) <= pill_w - 64:
                    break
                fsize -= 2
            draw.text((960, py + pill_h // 2), title, font=ft, fill=(255, 255, 255),
                      stroke_width=3, stroke_fill=(0, 0, 0), anchor="mm")

        im.save(os.path.join(out_dir, fn))

    print(f"Built {len(cards)} CG/tips PNGs successfully.")


def deploy_to_game():
    for sub in ["text", "scenario", "tips"]:
        src_dir = os.path.join(OUT_ROOT, sub)
        dst_dir = os.path.join(GAME_CG, sub)
        for fn in os.listdir(src_dir):
            if fn.endswith(".png"):
                shutil.copy2(os.path.join(src_dir, fn), os.path.join(dst_dir, fn))
    print("Deployed all Czech CG text/scenario/tips PNGs to game StreamingAssets/CG/.")


if __name__ == "__main__":
    build_cg_text()
    build_cg_scenario()
    build_cg_tips()
    deploy_to_game()
