"""Audit a human-selected sequence of page images against a known page count."""

import argparse
import csv
import stat
import sys
import tempfile
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path


SHEET_COLUMNS = 4
SHEET_ROW_HEIGHT = 292
# The JPEG encoder accepts at most 65,500 pixels along either edge.
MAX_REVIEW_PAGES = SHEET_COLUMNS * (65_500 // SHEET_ROW_HEIGHT)


class MapError(ValueError):
    """The CSV cannot be read as a page map."""


def read_map(map_path, pages):
    choices = {}
    issues = []
    seen_pages = set()
    used_files = {}
    try:
        if not stat.S_ISREG(map_path.stat().st_mode):
            raise MapError("expected a regular CSV file")
        with map_path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream, strict=True)
            if next(rows, []) != ["page", "image", "rotate_cw"]:
                raise MapError("expected header page,image,rotate_cw")
            for row in rows:
                if not row:
                    continue
                if len(row) != 3:
                    issues.append((None, "row {}: expected three fields".format(rows.line_num)))
                    continue
                number, filename, turn = row
                turn = turn.strip()
                try:
                    page = int(number)
                except ValueError:
                    page = 0
                if not 1 <= page <= pages:
                    issues.append((None, "row {}: PAGE must be in 1..{}".format(rows.line_num, pages)))
                    continue
                if page in seen_pages:
                    issues.append((page, "DUPLICATE map row"))
                    continue
                seen_pages.add(page)
                if turn not in ("0", "90", "180", "270"):
                    issues.append((page, "ROTATION must be 0, 90, 180 or 270"))
                    continue
                if not filename:
                    issues.append((page, "IMAGE path is empty"))
                    continue
                source = map_path.parent / filename
                try:
                    info = source.stat()
                except (OSError, ValueError) as error:
                    issues.append((page, "UNREADABLE {!r} ({})".format(source.name, type(error).__name__)))
                    continue
                if not stat.S_ISREG(info.st_mode):
                    issues.append((page, "UNREADABLE {!r} (not a regular file)".format(source.name)))
                    continue
                identity = (info.st_dev, info.st_ino)
                if identity in used_files:
                    issues.append((page, "REUSED image from page {}".format(used_files[identity])))
                    continue
                used_files[identity] = page
                choices[page] = (source.absolute(), int(turn))
    except (OSError, UnicodeError, csv.Error) as error:
        raise MapError(str(error)) from error
    for page in range(1, pages + 1):
        if page not in seen_pages:
            issues.append((page, "MISSING map row"))
    return choices, issues


def load_page(source, turn):
    from PIL import Image, ImageOps

    warnings = []
    with Image.open(source, formats=("JPEG", "PNG")) as image:
        if getattr(image, "n_frames", 1) != 1:
            raise ValueError("use a single-frame page image")
        if image.format == "JPEG":
            table = image.quantization.get(0)
            if table:
                mean = sum(table) / len(table)
                if mean > 60:
                    warnings.append("JPEG_COARSE quantization table 0 mean {:.1f} exceeds 60".format(mean))
        upright = ImageOps.exif_transpose(image)
        if upright.mode in ("I", "I;16"):
            # Direct RGB conversion clips 16-bit grayscale PNGs at 255.
            shades = [value >> 8 for value in range(65536)]
            transparent = upright.info.get("transparency")
            if isinstance(transparent, int) and 0 <= transparent < len(shades):
                shades[transparent] = 255
            pixels = upright.convert("I").point(shades, "L").convert("RGB")
        elif "A" in upright.getbands() or "transparency" in upright.info:
            rgba = upright.convert("RGBA")
            pixels = Image.new("RGB", rgba.size, "white")
            pixels.paste(rgba, mask=rgba.getchannel("A"))
        else:
            pixels = upright.convert("RGB")
    if turn:
        # Pillow's quarter-turn names count counterclockwise.
        turns = {
            90: Image.Transpose.ROTATE_270,
            180: Image.Transpose.ROTATE_180,
            270: Image.Transpose.ROTATE_90,
        }
        pixels = pixels.transpose(turns[turn])
    pixels.info.clear()
    return pixels, warnings


def add_thumbnail(sheet, page, columns, pixels, flags):
    from PIL import Image, ImageDraw

    x = ((page - 1) % columns) * 224
    y = ((page - 1) // columns) * SHEET_ROW_HEIGHT
    draw = ImageDraw.Draw(sheet)
    if pixels is None:
        draw.text((x + 12, y + 100), "No page image", fill="black")
    else:
        thumb = pixels.copy()
        thumb.thumbnail((208, 250), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x + (224 - thumb.width) // 2, y + 5))
    draw.text((x + 8, y + 254), "Page {}".format(page), fill="black")
    if flags:
        draw.text((x + 8, y + 271), " ".join(flags), fill="darkred")


def require_pillow():
    try:
        from PIL import Image, features
    except ImportError as error:
        raise ImportError("Pillow is unavailable") from error
    if getattr(Image, "Resampling", None) is None or getattr(Image, "Transpose", None) is None:
        raise ImportError("Pillow with rotation and resampling support is required")
    if not (features.check_codec("jpg") and features.check_codec("zlib")):
        raise ImportError("Pillow with PNG and JPEG support is required")
    return Image


def audit(args, review_dir=None):
    choices, issues = read_map(args.map, args.pages)
    Image = require_pillow()
    sheet = None
    columns = min(SHEET_COLUMNS, args.pages)
    if review_dir is not None:
        rows = (args.pages + columns - 1) // columns
        sheet = Image.new("RGB", (columns * 224, rows * SHEET_ROW_HEIGHT), "#e5e5e5")
    notes = defaultdict(list)
    for page, message in issues:
        notes[page].append(message)
    for message in notes[None]:
        print(message)
    for page in range(1, args.pages + 1):
        pixels = None
        if page in choices:
            source, turn = choices[page]
            try:
                pixels, warnings = load_page(source, turn)
                notes[page].extend(warnings)
            except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
                notes[page].append("UNREADABLE {!r} ({})".format(source.name, type(error).__name__))
            if pixels is not None and pixels.size != args.size:
                notes[page].append("SIZE {}x{} expected {}x{}".format(*pixels.size, *args.size))
        for message in notes[page]:
            print("page {}: {}".format(page, message))
        if sheet is not None:
            if pixels is not None:
                pixels.save(review_dir / "page-{:03d}.png".format(page))
            add_thumbnail(sheet, page, columns, pixels, [message.split()[0] for message in notes[page]])
    if sheet is not None:
        sheet.save(review_dir / "contact-sheet.jpg", quality=88)
    count = sum(len(details) for details in notes.values())
    print("{} expected pages, {} selected, {} findings".format(args.pages, len(choices), count))
    return int(bool(count))


def pixel_size(value):
    try:
        width, height = (int(part) for part in value.lower().split("x"))
        if min(width, height) > 0:
            return width, height
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use positive pixel dimensions such as 480x640")


@contextmanager
def new_output_dir(dest):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError("output directory already exists: {}".format(dest))
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / "pages"
        staged.mkdir()
        yield staged
        # A concurrent creator gets to keep its directory, even if it is empty.
        dest.mkdir()
        try:
            staged.replace(dest)
        except OSError:
            dest.rmdir()
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map", type=Path, help="CSV with page,image,rotate_cw")
    parser.add_argument("--pages", type=int, required=True, help="expected number of pages")
    parser.add_argument("--size", type=pixel_size, required=True, help="expected upright size in pixels")
    parser.add_argument("--review-dir", type=Path, help="new directory for numbered PNGs and a contact sheet")
    args = parser.parse_args()
    if args.pages < 1:
        parser.error("--pages must be positive")
    if args.review_dir is not None and args.pages > MAX_REVIEW_PAGES:
        parser.error("the JPEG contact sheet fits at most {} pages".format(MAX_REVIEW_PAGES))
    try:
        dest = args.review_dir
        if dest is None:
            return audit(args)
        with new_output_dir(dest) as staged:
            return audit(args, staged)
    except MapError as error:
        print("Cannot read page map: {}".format(error), file=sys.stderr)
    except ImportError as error:
        print("Cannot audit images: {}".format(error), file=sys.stderr)
    except OSError as error:
        print("Cannot write review output: {}".format(error), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
