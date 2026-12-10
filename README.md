# Scan page audit

English · [简体中文](README.zh-CN.md) · [Deutsch](README.de.md)

I use a CSV to choose one image for each printed page. The audit checks my selection against a known page count and an upright image size. It can also write numbered PNGs and a contact sheet in reading order.

I tested these commands from the repository root on macOS with Python 3.9.6 and Pillow 11.3.0. I use the system interpreter in the examples. To use another interpreter, I export its path in `PYTHON`. The audit needs Pillow with its rotation, resampling, PNG and JPEG support. To redraw the samples I need Pillow 10.1 or later with FreeType for the scalable default font.

## Try the faulty selection

```sh
"${PYTHON:-/usr/bin/python3}" audit_pages.py page-map-faults.csv --pages 4 --size 480x640 --review-dir review-faults
```

I expect exit status 1 and three findings. Page two is 401 pixels wide, page three is missing, and page four uses coarse JPEG compression. In `review-faults/contact-sheet.jpg`, the third slot stays empty. The tilted heading on page one is visible even though that page passes the size check.

## Try the corrected selection

```sh
"${PYTHON:-/usr/bin/python3}" audit_pages.py page-map.csv --pages 4 --size 480x640 --review-dir review-fixed
```

I get `4 expected pages, 4 selected, 0 findings` and exit status 0. The CSV lists page four first. In `review-fixed/page-004.png`, it appears right side up after a 90-degree clockwise turn. I inspect the numbered PNGs at full size for missing marks, a tilted page or the wrong page in a slot. [Worked visual review](visual-review.md) and [sample file sizes](size-budget.md).

## Check another set

I save the map as UTF-8 CSV with the header `page,image,rotate_cw`. Each row has a printed page number, an image path and a clockwise turn of 0, 90, 180 or 270 degrees. I keep spaces that belong to a filename and quote fields containing a comma. Relative paths start at the CSV's directory.

I use single-frame PNG or JPEG files. For `--pages` I give the total from the original, including any missing last page. For `--size` I give the expected width and height in pixels after the image's EXIF orientation and the CSV turn have both been applied.

I get a finding for a missing or duplicate page, a reused file, an unreadable image or a size mismatch. A JPEG warning means the mean value of quantization table 0 exceeds 60. I use that warning to decide where to look for lost detail. The audit cannot identify a swapped page or measure legibility.

I use a new directory for each export. A contact sheet fits up to 896 pages. I can omit `--review-dir` to run the check again without writing files. Status 1 reports findings from a readable map. Status 2 means the command could not complete, for example because the map was unreadable or the output directory already existed.

## Run the tests and redraw the samples

```sh
tests/run.sh
```

I run the tests offline with a POSIX shell and a writable temporary directory. The CSV and command-line tests use the standard library. The runner reports how many image tests it skips when the installed Python lacks the Pillow support needed for the audit.

I drew the lamp guide, diagrams and pen marks in the included script. To recreate all seven candidates, I give it a new directory.

```sh
"${PYTHON:-/usr/bin/python3}" draw_samples.py review-drawings
```
