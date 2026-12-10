import csv
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "sample-pages"
sys.path.insert(0, str(ROOT))
from audit_pages import read_map, require_pillow


class MapCase(unittest.TestCase):
    def setUp(self):
        private_dir = tempfile.TemporaryDirectory()
        self.addCleanup(private_dir.cleanup)
        self.work = Path(private_dir.name).resolve()
        self.map_path = self.work / "selection.csv"

    def write_map(self, rows):
        with self.map_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(("page", "image", "rotate_cw"))
            writer.writerows(rows)


class ParserTests(MapCase):
    def setUp(self):
        super().setUp()
        shutil.copyfile(SAMPLES / "p1-retake.png", self.work / "first.png")
        shutil.copyfile(SAMPLES / "p2-full.png", self.work / "second.png")

    def test_out_of_order_selection(self):
        self.write_map([(2, "second.png", 0), (1, "first.png", 0)])
        choices, issues = read_map(self.map_path, 2)
        self.assertFalse(issues, issues)
        self.assertEqual(choices, {2: (self.work / "second.png", 0), 1: (self.work / "first.png", 0)})

    def test_duplicate_page_even_when_all_pages_are_present(self):
        self.write_map([(1, "first.png", 0), (1, "second.png", 0)])
        self.assertTrue(read_map(self.map_path, 1)[1])

    def test_same_file_for_two_pages(self):
        (self.work / "retake.png").symlink_to("first.png")
        self.write_map([(1, "first.png", 0), (2, "retake.png", 90)])
        self.assertTrue(read_map(self.map_path, 2)[1])

    def test_hard_link_is_the_same_image(self):
        os.link(self.work / "first.png", self.work / "alias.png")
        self.write_map([(1, "first.png", 0), (2, "alias.png", 0)])
        choices, issues = read_map(self.map_path, 2)
        self.assertEqual(list(choices), [1])
        self.assertEqual(issues, [(2, "REUSED image from page 1")])

    def test_csv_filename_is_used_verbatim(self):
        source = self.work / '  détail, "A".png '
        source.touch()
        self.write_map([(1, source.name, 0)])
        choices, issues = read_map(self.map_path, 1)
        self.assertEqual(issues, [])
        self.assertEqual(choices[1][0], source)

    def test_unreadable_path_affects_only_its_page(self):
        (self.work / "loop").symlink_to("loop")
        os.mkfifo(self.work / "pipe")
        for path in ["loop", "missing/../first.png", "absent.png", "pipe"]:
            with self.subTest(path=path):
                self.write_map([(1, path, 0), (2, "second.png", 0)])
                choices, issues = read_map(self.map_path, 2)
                self.assertEqual(list(choices), [2])
                self.assertEqual(len(issues), 1)
                self.assertEqual(issues[0][0], 1)
                self.assertTrue(issues[0][1].startswith("UNREADABLE"), issues)

    def test_unusable_map_stops_before_publishing_a_review(self):
        review = self.work / "review"
        pipe = self.work / "pipe.csv"
        os.mkfifo(pipe)
        paths = [pipe, self.work / "missing.csv"]
        for name, data in [("empty", b""), ("wrong-header", b"page,scan,turn\n"),
                           ("bad-encoding", b"\xff"), ("bad-quotes", b'page,image,rotate_cw\n1,"')]:
            path = self.work / (name + ".csv")
            path.write_bytes(data)
            paths.append(path)
        for path in paths:
            with self.subTest(path=path.name):
                run = subprocess.run(
                    [sys.executable, "-B", str(ROOT / "audit_pages.py"), str(path),
                     "--pages", "2", "--size", "480x640", "--review-dir", str(review)],
                    cwd=self.work, capture_output=True, text=True, timeout=5
                )
                self.assertEqual(run.returncode, 2, run.stdout + run.stderr)
                self.assertIn("Cannot read page map", run.stderr)
                self.assertNotIn("Traceback", run.stderr)
                self.assertFalse(review.exists())

    def test_missing_last_page(self):
        self.write_map([(1, "first.png", 0), (2, "second.png", 0)])
        self.assertFalse(read_map(self.map_path, 2)[1])
        choices, issues = read_map(self.map_path, 3)
        self.assertEqual(len(choices), 2)
        self.assertEqual(len(issues), 1)

    def test_invalid_rotation(self):
        self.write_map([(1, "first.png", 45)])
        self.assertTrue(read_map(self.map_path, 1)[1])


class ImageTests(MapCase):
    def cli(self, page_map, count, *extra):
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "audit_pages.py"), str(page_map),
             "--pages", str(count), "--size", "480x640", *map(str, extra)],
            cwd=self.work, capture_output=True, text=True, timeout=30
        )

    def assert_status(self, run, expected):
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)

    def test_16_bit_scan_keeps_gray_levels_and_transparency(self):
        from struct import pack

        scan = Image.frombytes("I;16", (5, 1), pack("<5H", 0, 256, 16384, 32768, 65535))
        self.write_map([(1, "scan.png", 0)])
        for transparent, expected in [(None, [0, 1, 64, 128, 255]), (16384, [0, 1, 255, 128, 255])]:
            with self.subTest(transparent=transparent):
                scan.save(self.work / "scan.png", transparency=transparent)
                review = self.work / str(transparent)
                run = self.cli(self.map_path, 1, "--size", "5x1", "--review-dir", review)
                self.assert_status(run, 0)
                with Image.open(review / "page-001.png") as exported:
                    self.assertEqual(list(exported.getdata()), [(v, v, v) for v in expected])

    def test_oversized_sheet_is_rejected_before_rendering(self):
        # A missing map also keeps this test small if argument validation regresses.
        review = self.work / "oversized"
        run = self.cli(self.map_path, 897, "--review-dir", review)
        self.assert_status(run, 2)
        self.assertIn("at most 896 pages", run.stderr)
        self.assertFalse(review.exists())

    def test_missing_image_codec_is_a_command_error(self):
        from audit_pages import main
        import draw_samples

        review = self.work / "review"
        argv = ["audit_pages.py", str(ROOT / "page-map.csv"), "--pages", "4",
                "--size", "480x640", "--review-dir", str(review)]
        for missing in ("jpg", "zlib"):
            with self.subTest(missing=missing), patch.object(sys, "argv", argv):
                with patch("PIL.features.check_codec", side_effect=lambda codec: codec != missing):
                    with redirect_stderr(io.StringIO()) as errors:
                        self.assertEqual(main(), 2)
                    self.assertIn("PNG and JPEG support", errors.getvalue())
                    with patch.object(sys, "argv", ["draw_samples.py", str(review)]), redirect_stderr(io.StringIO()):
                        with self.assertRaises(SystemExit) as failure:
                            draw_samples.main()
                        self.assertEqual(failure.exception.code, 2)
                self.assertFalse(review.exists())
        with patch.object(Image, "Resampling", None), patch.object(sys, "argv", argv):
            with redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(main(), 2)
            self.assertIn("resampling", errors.getvalue())
            self.assertFalse(review.exists())

    def test_clean_selection_exports_correct_pages_and_rotation(self):
        review = self.work / "clean review"
        run = self.cli(ROOT / "page-map.csv", 4, "--review-dir", review)
        self.assert_status(run, 0)
        names = ["p1-retake.png", "p2-full.png", "p3-full.png", "p4-sideways.png"]
        for number, name in enumerate(names, 1):
            with self.subTest(page=number):
                with Image.open(SAMPLES / name) as source:
                    expected = source.convert("RGB")
                if number == 4:
                    expected = expected.rotate(-90, expand=True)
                with Image.open(review / ("page-%03d.png" % number)) as actual:
                    self.assertEqual(actual.size, (480, 640))
                    self.assertEqual(actual.convert("RGB").tobytes(), expected.tobytes())
        with Image.open(review / "contact-sheet.jpg") as sheet:
            self.assertEqual(sheet.format, "JPEG")
            sheet.load()

    def test_faults_are_reported_without_closing_the_gap(self):
        review = self.work / "fault review"
        run = self.cli(ROOT / "page-map-faults.csv", 4, "--review-dir", review)
        self.assert_status(run, 1)
        for diagnostic in ["page 2: SIZE", "page 3: MISSING", "page 4: JPEG_COARSE"]:
            self.assertIn(diagnostic, run.stdout)
        self.assertEqual(
            sorted(item.name for item in review.glob("page-*.png")),
            ["page-001.png", "page-002.png", "page-004.png"]
        )
        with Image.open(review / "contact-sheet.jpg") as sheet:
            sheet.load()

    def test_fault_follows_image_content_under_new_name(self):
        shutil.copyfile(SAMPLES / "p4-low.jpg", self.work / "capture.jpg")
        self.write_map([(1, "capture.jpg", 0)])
        run = self.cli(self.map_path, 1)
        self.assert_status(run, 1)
        self.assertIn("page 1: JPEG_COARSE", run.stdout)

    def test_exif_mirror_before_csv_rotation(self):
        jpeg = self.work / "sideways.jpg"
        capture = Image.new("RGB", (640, 480), "white")
        capture.paste("black", (9, 15, 92, 48))
        capture.paste("red", (300, 240, 450, 470))
        exif = capture.getexif()
        exif[274] = 2  # Display the image with a horizontal flip.
        capture.save(jpeg, quality=90, exif=exif)

        self.write_map([(1, jpeg.name, 90)])
        review = self.work / "oriented"
        self.assert_status(self.cli(self.map_path, 1, "--review-dir", review), 0)
        with Image.open(jpeg) as source:
            mirrored = source.convert("RGB").transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        expected = mirrored.rotate(-90, expand=True)
        with Image.open(review / "page-001.png") as actual:
            self.assertEqual(actual.size, (480, 640))
            self.assertEqual(actual.convert("RGB").tobytes(), expected.tobytes())

    def test_corrupt_image_fails_cleanly(self):
        damaged = "damaged\nscan.png"
        absent = "missing\tpage.png"
        (self.work / damaged).write_bytes(b"partial image")
        self.write_map([(1, damaged, 0), (2, absent, 0)])
        run = self.cli(self.map_path, 2)
        self.assert_status(run, 1)
        self.assertEqual(len(run.stdout.splitlines()), 3)
        self.assertIn("page 1: UNREADABLE " + repr(damaged), run.stdout)
        self.assertIn("page 2: UNREADABLE " + repr(absent), run.stdout)
        self.assertNotIn("Traceback", run.stderr)

    def test_existing_review_is_preserved(self):
        review = self.work / "occupied"
        review.mkdir()
        sentinel = review / "page-001.png"
        sentinel.write_bytes(b"existing review")
        run = self.cli(ROOT / "page-map.csv", 4, "--review-dir", review)
        self.assert_status(run, 2)
        self.assertEqual(sentinel.read_bytes(), b"existing review")
        self.assertEqual(list(review.iterdir()), [sentinel])

    def test_drawing_requires_a_scalable_font(self):
        import draw_samples

        dest = self.work / "new drawings"
        error = io.StringIO()
        with patch.object(draw_samples.ImageFont, "load_default", side_effect=TypeError), \
                patch.object(sys, "argv", ["draw_samples.py", str(dest)]), redirect_stderr(error):
            draw_samples.font.cache_clear()
            with self.assertRaises(SystemExit) as failure:
                draw_samples.main()
        self.assertEqual(failure.exception.code, 2)
        self.assertIn("FreeType", error.getvalue())
        self.assertFalse(dest.exists())

    def test_failed_drawing_rolls_back_and_can_be_retried(self):
        import draw_samples

        dest = self.work / "new drawings"
        save = Image.Image.save

        def fail_last_save(image, path, *args, **kwargs):
            if Path(path).suffix == ".jpg":
                raise OSError("disk full")
            return save(image, path, *args, **kwargs)

        # A bitmap font suffices to exercise the encoder on audit-only installations.
        with patch.object(draw_samples, "font", return_value=draw_samples.ImageFont.load_default()), \
                patch.object(sys, "argv", ["draw_samples.py", str(dest)]):
            error = io.StringIO()
            with patch.object(Image.Image, "save", fail_last_save), redirect_stderr(error):
                with self.assertRaises(SystemExit) as failure:
                    draw_samples.main()
            self.assertEqual(failure.exception.code, 1)
            self.assertIn("disk full", error.getvalue())
            self.assertEqual(list(self.work.iterdir()), [])
            draw_samples.main()
            self.assertEqual(sorted(p.name for p in dest.iterdir()), sorted(p.name for p in SAMPLES.iterdir()))


class CliTests(MapCase):
    def test_runner_finds_its_suite_through_an_option_like_path(self):
        test_dir = self.work / "-test folder"
        test_dir.mkdir()
        shutil.copy2(ROOT / "tests" / "run.sh", test_dir / "run.sh")
        # A tiny stand-in lets us run the real shell entry point without recursion.
        (test_dir / "test_audit.py").write_text(
            "from pathlib import Path\nprint(Path(__file__).resolve())\n", encoding="utf-8"
        )
        run = subprocess.run(
            [test_dir.name + "/run.sh"], cwd=self.work, capture_output=True, text=True,
            env=dict(os.environ, PYTHON=sys.executable), timeout=5
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), str((test_dir / "test_audit.py").resolve()))

    def test_drawing_help_and_diagnostic_without_pillow(self):
        dest = self.work / "new drawings"
        for arg, status, message in [("--help", 0, "usage:"), (str(dest), 2, "Pillow")]:
            with self.subTest(arg=arg):
                run = subprocess.run(
                    [sys.executable, "-B", "-E", "-S", str(ROOT / "draw_samples.py"), arg],
                    cwd=self.work, capture_output=True, text=True, timeout=30
                )
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertIn(message, run.stdout + run.stderr)
                self.assertNotIn("Traceback", run.stderr)
                self.assertFalse(dest.exists())


if __name__ == "__main__":
    loader = unittest.defaultTestLoader
    suite = loader.loadTestsFromTestCase(ParserTests)
    suite.addTests(loader.loadTestsFromTestCase(CliTests))
    skip_reason = ""
    try:
        Image = require_pillow()
    except ImportError as error:
        skip_reason = str(error)
    image_tests = loader.loadTestsFromTestCase(ImageTests)
    skipped = 0
    if skip_reason:
        skipped = image_tests.countTestCases()
        print("SKIP: {} ({} image tests)".format(skip_reason, skipped))
    else:
        suite.addTests(image_tests)
    result = unittest.TestResult()
    suite.run(result)
    for test, details in result.failures + result.errors:
        print("{}\n{}".format(test, details), file=sys.stderr)
    failed = len(result.failures) + len(result.errors)
    print("{} tests run, {} failed, {} skipped".format(result.testsRun, failed, skipped))
    sys.exit(0 if result.wasSuccessful() else 1)
