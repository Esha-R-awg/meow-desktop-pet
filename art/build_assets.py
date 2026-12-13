"""Rebuild the kitten parts, icon and README banner from the vector code in art.py.

Needs two extra packages that the app itself does not use:
    pip install cairosvg pillow
Run from the project folder:
    python art/build_assets.py
"""

from pathlib import Path
import sys

import cairosvg
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import art  # noqa: E402

ASSETS = HERE.parent / "assets"

# the animatable parts used by the app (assets/rig/*.png, all 600x720 and aligned)
RIG = ASSETS / "rig"
RIG.mkdir(parents=True, exist_ok=True)
for name, inner in art.parts().items():
    path = RIG / f"{name}.png"
    cairosvg.svg2png(bytestring=art.part_svg(inner).encode("utf-8"), write_to=str(path), output_width=600)
    Image.open(path).convert("RGBA").save(path, optimize=True)

icon_png = ASSETS / "icon.png"
cairosvg.svg2png(bytestring=art.icon_svg().encode("utf-8"), write_to=str(icon_png),
                 output_width=256, output_height=256)
Image.open(icon_png).convert("RGBA").save(ASSETS / "icon.ico",
                                          sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])

(ASSETS / "banner.svg").write_text(art.banner_svg(), encoding="utf-8")
print("Assets written to", ASSETS)
