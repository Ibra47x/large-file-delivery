"""Round-trip tests for deliver.py: split, rejoin with cat-style concatenation, compare SHA-256."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "skills", "large-file-delivery", "deliver.py")


def run(*args):
    out = subprocess.run([sys.executable, SCRIPT, *args], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


class RoundTrip(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, name, size):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as f:
            f.write(os.urandom(size))
        return path

    def rejoin(self, result):
        joined = os.path.join(self.dir, "joined")
        with open(joined, "wb") as out:
            for p in result["pieces"]:
                with open(os.path.join(result["root"], p["path"]), "rb") as f:
                    out.write(f.read())
        return joined

    def test_split_and_rejoin_is_byte_identical(self):
        src = self.make("render.mov", 31_000_123)  # three pieces, the last one short
        r = run(src, os.path.join(self.dir, "out"), "--title", "Render")
        self.assertEqual(len(r["pieces"]), 3)
        self.assertEqual(r["sha256"], sha(src))
        self.assertEqual(sha(self.rejoin(r)), sha(src))
        self.assertEqual(r["note"], "")

    def test_batches_stay_under_publish_cap(self):
        src = self.make("data.csv", 70_000_000)  # five pieces -> batches of 4 and 1
        r = run(src, os.path.join(self.dir, "out"))
        self.assertEqual([len(b) for b in r["publish_batches"]], [4, 1])
        for batch in r["publish_batches"]:
            self.assertLessEqual(sum(os.path.getsize(os.path.join(r["root"], k)) for k in batch), 64_000_000)

    def test_unsaveable_extension_is_wrapped_without_compression(self):
        src = self.make("scene.blend", 2_000_000)
        r = run(src, os.path.join(self.dir, "out"))
        self.assertEqual(r["save_name"], "scene.blend.zip")
        self.assertIn("wrapped", r["note"])
        with zipfile.ZipFile(self.rejoin(r)) as z:
            info = z.getinfo("scene.blend")
            self.assertEqual(info.compress_type, zipfile.ZIP_STORED)
            with open(src, "rb") as f:
                self.assertEqual(z.read("scene.blend"), f.read())

    def test_page_has_no_leftover_placeholders(self):
        src = self.make("clip.mp4", 1_000_000)
        r = run(src, os.path.join(self.dir, "out"))
        with open(r["page"], encoding="utf-8") as f:
            page = f.read()
        self.assertNotRegex(page, r"__[A-Z_]+__")
        self.assertIn(r["sha256"], page)

    def test_refuses_non_empty_outdir(self):
        src = self.make("a.mp4", 1000)
        out = os.path.join(self.dir, "out")
        os.makedirs(out)
        open(os.path.join(out, "x"), "w").close()
        p = subprocess.run([sys.executable, SCRIPT, src, out], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
