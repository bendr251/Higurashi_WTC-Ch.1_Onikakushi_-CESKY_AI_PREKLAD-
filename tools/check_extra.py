import os
import glob

sa = r"E:\Higurashi Překlad\Higurashi When They Cry\HigurashiEp01_Data\StreamingAssets"
for mod in ["PIL", "UnityPy", "numpy", "fontTools"]:
    try:
        __import__(mod)
        print("Python module available:", mod)
    except ImportError:
        print("Python module NOT installed:", mod)

upd = os.path.join(sa, "Update")
skip_tokens = [
    "OutputLine", "ModPlayVoice", "DrawScene", "DrawBustshot", "ModDrawCharacter",
    "PlayBGM", "PlaySE", "DrawSprite", "ModCallScriptSection", "CallScript",
    "CallSection", "JumpSection", "GetAchievement", "DrawBG", "ModSetLayerFilter",
    "FadeBustshot", "SetScreenAspect", "ModPlayMovie", "ModPlayBGM", "FadeOutBGM",
    "MoveSprite", "MoveBustshot", "FadeSprite", "ModDrawCharacterWithFiltering",
    "DrawFragment", "DrawFilm", "Bustshot", "ChangeScene", "PlayVoice",
    "ModEnableNVLMode", "ModDisableNVLMode", "ModGenericCall"
]

other = []
for fp in sorted(glob.glob(os.path.join(upd, "*.txt"))):
    name = os.path.basename(fp)
    with open(fp, "r", encoding="utf-8-sig") as f:
        for ln, line in enumerate(f, 1):
            s = line.strip()
            if not s or s.startswith("//"):
                continue
            if any(tok in s for tok in skip_tokens):
                continue
            if '"' in s:
                other.append(f"{name}:{ln}: {s[:140]}")

print(f"\nOther string lines in Update/*.txt ({len(other)}):")
for o in other:
    print(" ", o)
