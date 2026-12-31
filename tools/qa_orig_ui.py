import os
from PIL import Image, ImageDraw

UI_ORIG = r"E:\Higurashi Překlad\Překlad\work\ui_orig"
OUT = r"E:\Higurashi Překlad\Překlad\work\ui_qa_orig_samples.png"

# Put samples on a mid-gray checkerboard/dark-gray background so white borders & glows are 100% visible!
canvas = Image.new("RGBA", (960, 720), (48, 52, 60, 255))
draw = ImageDraw.Draw(canvas)

def paste_crop(fn, box, dst_xy, label, scale=1):
    im = Image.open(os.path.join(UI_ORIG, fn)).convert("RGBA")
    crop = im.crop(box)
    if scale != 1:
        crop = crop.resize((crop.width * scale, crop.height * scale), Image.Resampling.NEAREST)
    canvas.alpha_composite(crop, dst_xy)
    draw.text((dst_xy[0], dst_xy[1] - 14), label, fill=(255, 240, 120, 255))

# 1. TitleHigurashi: START normal (y=558), hover (y=402), pressed (y=506)
paste_crop("32_TitleHigurashi.png", (0, 554, 296, 610), (15, 25), "Title START normal")
paste_crop("32_TitleHigurashi.png", (0, 398, 296, 454), (15, 98), "Title START hover")
paste_crop("32_TitleHigurashi.png", (0, 502, 296, 558), (15, 171), "Title START pressed")

# 2. PromptHigurashi: YES normal (91,240), hover (0,324), pressed (91,408) @ 2x
paste_crop("41_PromptHigurashi.png", (90, 239, 182, 261), (335, 25), "Prompt YES normal 2x", scale=2)
paste_crop("41_PromptHigurashi.png", (0, 323, 92, 345),   (335, 90), "Prompt YES hover 2x", scale=2)
paste_crop("41_PromptHigurashi.png", (90, 407, 182, 429), (335, 155), "Prompt YES pressed 2x", scale=2)

# 3. ConfigHigurashi: CLOSE normal (y=248), hover (y=424), pressed (y=380)
paste_crop("23_ConfigHigurashi.png", (0, 246, 208, 292), (550, 25), "Config CLOSE normal")
paste_crop("23_ConfigHigurashi.png", (0, 422, 208, 468), (550, 95), "Config CLOSE hover")
paste_crop("23_ConfigHigurashi.png", (0, 378, 208, 424), (550, 165), "Config CLOSE pressed")

# 4. MainUI: QUICK SAVE normal, hover, pressed @ 2x
paste_crop("51_MainUI.png", (0, 160, 119, 190),   (15, 255), "MainUI QSAVE normal 2x", scale=2)
paste_crop("51_MainUI.png", (118, 160, 238, 190), (275, 255), "MainUI QSAVE hover 2x", scale=2)
paste_crop("51_MainUI.png", (0, 228, 119, 256),   (535, 255), "MainUI QSAVE pressed 2x", scale=2)

# 5. HigurashiMenu: QUIT GAME normal (0,143), hover (0,259), pressed (0,379)
paste_crop("55_HigurashiMenu.png", (0, 141, 344, 197), (15, 345), "Menu QUIT normal")
paste_crop("55_HigurashiMenu.png", (0, 257, 344, 317), (15, 420), "Menu QUIT hover")
paste_crop("55_HigurashiMenu.png", (0, 377, 344, 433), (15, 500), "Menu QUIT pressed")

# 6. dialog_areyousure & dialog_load
paste_crop("31_dialog_areyousure.png", (0, 0, 349, 74), (390, 345), "dialog_areyousure")
paste_crop("33_dialog_load.png", (0, 0, 486, 195), (390, 445), "dialog_load")

# 7. TipsPrefab EXIT buttons
paste_crop("24_TipsPrefab.png", (476, 1368, 725, 1442), (15, 595), "Tips EXIT hover")
paste_crop("24_TipsPrefab.png", (1676, 1515, 1922, 1595), (280, 595), "Tips EXIT normal")

canvas.save(OUT)
print("Saved original QA samples to", OUT)
