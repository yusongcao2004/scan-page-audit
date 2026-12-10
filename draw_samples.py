"""Draw the seven candidate images into a new directory."""

import argparse
from functools import lru_cache
from pathlib import Path

from audit_pages import new_output_dir, require_pillow

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None


PAPER = "#f8f6ec"
INK = "#263732"
MUTED = "#52645c"
GRID = "#dce1d4"
GREEN = "#227568"
PALE = "#c5e1ce"
PEN = "#304eaa"


@lru_cache(maxsize=None)
def font(size):
    return ImageFont.load_default(size=size)


def label(draw, x, y, words, size=15, color=INK):
    draw.text((x, y), words, font=font(size), fill=color, anchor="lt")


def foot(draw):
    draw.ellipse((154, 266, 306, 302), fill=PALE, outline=INK, width=3)
    draw.rectangle((214, 203, 244, 281), fill=PAPER, outline=INK, width=3)
    draw.rounded_rectangle((193, 258, 261, 279), 9, fill=PALE, outline=INK, width=2)
    draw.polygon([(188, 282), (204, 289), (131, 322), (111, 316)], fill=GREEN)
    draw.polygon([(253, 287), (270, 281), (346, 310), (331, 318)], fill=GREEN)
    draw.line([(169, 303), (136, 337), (117, 337)], fill=MUTED, width=2)
    label(draw, 52, 330, "left foot", 14)
    label(draw, 351, 305, "right foot", 14)


def hinge(draw):
    draw.line([(93, 325), (392, 325)], fill=MUTED, width=2)
    draw.rounded_rectangle((106, 305, 211, 322), 6, fill=GREEN, outline=INK, width=2)
    draw.polygon([(145, 307), (164, 307), (200, 247), (186, 239)], fill=PALE, outline=INK)
    draw.polygon([(191, 238), (198, 250), (325, 210), (321, 197)], fill=GREEN, outline=INK)
    draw.ellipse((177, 229, 207, 259), fill=PAPER, outline=INK, width=3)
    draw.ellipse((187, 239, 197, 249), fill=GREEN)
    draw.arc((259, 185, 345, 271), 291, 356, fill=MUTED, width=2)
    draw.line([(201, 246), (300, 275), (440, 275)], fill=INK, width=2)
    draw.ellipse((437, 272, 443, 278), fill=INK)
    label(draw, 376, 251, "hinge pin", 14)


def dial(draw):
    draw.rounded_rectangle((133, 211, 342, 325), 18, fill=PALE, outline=INK, width=3)
    draw.ellipse((188, 220, 277, 309), fill=PAPER, outline=INK, width=3)
    draw.ellipse((202, 234, 263, 295), outline=MUTED, width=1)
    draw.line((233, 265, 253, 243), fill=GREEN, width=5)
    for x, y in ((169, 265), (183, 221), (234, 204), (280, 220), (296, 265)):
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), fill=INK)
    label(draw, 90, 258, "low", 14)
    label(draw, 352, 258, "high", 14)


def indicator(draw):
    draw.rounded_rectangle((111, 212, 368, 301), 14, fill=PALE, outline=INK, width=3)
    draw.rounded_rectangle((140, 233, 338, 280), 5, fill=PAPER, outline=INK, width=2)
    for x in range(152, 327, 11):
        draw.rectangle((x, 242, x + 5, 270), fill=GREEN if x < 221 else GRID)
    draw.line([(221, 280), (221, 317), (286, 317)], fill=INK, width=2)
    label(draw, 293, 310, "first gap", 14)


SECTIONS = (
    ("Open the feet", "Unfold both feet until the base sits level.",
     "Both tips should touch the surface.", foot),
    ("Set the angle", "Hold the base while you lift the lamp arm.",
     "Keep the hinge pin inside its guide.", hinge),
    ("Turn the dial", "Turn the dial toward the high mark.",
     "The pointer should move with the dial.", dial),
    ("Read the strip", "Count the dark bars from the left edge.",
     "Stop at the first gap in the strip.", indicator),
)


def page(number):
    title, action, detail, diagram = SECTIONS[number - 1]
    image = Image.new("RGB", (480, 640), PAPER)
    draw = ImageDraw.Draw(image)
    label(draw, 30, 30, "FOLDING LAMP", 17)
    label(draw, 341, 31, "BENCH GUIDE", 15, MUTED)
    draw.line((30, 57, 450, 57), fill=INK, width=2)
    label(draw, 30, 77, "STEP %02d" % number, 13, GREEN)
    label(draw, 30, 103, title, 36)

    draw.rectangle((30, 162, 450, 372), outline=MUTED)
    for x in range(45, 445, 15):
        for y in range(177, 369, 15):
            draw.point((x, y), fill=GRID)
    label(draw, 44, 178, "FIG. %d" % number, 12, MUTED)
    diagram(draw)
    label(draw, 30, 399, action, 19)
    label(draw, 30, 432, detail, 17, MUTED)

    draw.line((30, 501, 450, 501), fill=MUTED)
    label(draw, 30, 517, "Detail strip", 14)
    for i in range(46):
        x = 119 + i * 3
        draw.line((x, 514, x, 534), fill=GREEN if i % 2 else MUTED)
    # A short blue pen stroke beside each check box is part of the drawing.
    draw.rectangle((405, 514, 425, 534), outline=MUTED)
    draw.line([(408, 523), (414, 530), (421, 518), (431, 510)], fill=PEN, width=3)
    draw.line((30, 568, 450, 568), fill=INK, width=2)
    label(draw, 30, 589, "Fold and adjust", 15, MUTED)
    label(draw, 355, 585, "Page %d / 4" % number, 20)
    return image


def draw_samples(dest):
    first = page(1)
    first.save(dest / "p1-retake.png")
    first.rotate(3, resample=Image.Resampling.BICUBIC, fillcolor="#b5b4aa").save(
        dest / "p1-skew.png"
    )
    second = page(2)
    second.save(dest / "p2-full.png")
    second.crop((0, 0, 401, 640)).save(dest / "p2-cropped.png")
    page(3).save(dest / "p3-full.png")
    fourth = page(4)
    fourth.transpose(Image.Transpose.ROTATE_90).save(dest / "p4-sideways.png")
    fourth.save(dest / "p4-low.jpg", quality=2, subsampling=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="directory to create")
    args = parser.parse_args()
    if Image is None:
        parser.exit(2, "Drawing requires Pillow 10.1 or later with FreeType, PNG and JPEG support.\n")
    try:
        require_pillow()
        font(15)
    except ImportError as exc:
        parser.exit(2, "Cannot load drawing support: {}\n".format(exc))
    except (OSError, TypeError):
        parser.exit(2, "Drawing requires the scalable default font from Pillow 10.1 or later with FreeType.\n")
    try:
        with new_output_dir(args.destination) as staged:
            draw_samples(staged)
    except OSError as exc:
        parser.exit(1, "Cannot write drawings: {}\n".format(exc))


if __name__ == "__main__":
    main()
