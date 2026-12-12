#!/usr/bin/env python3
"""Split a large file into byte-exact pieces and generate the private download page.

usage: deliver.py FILE OUTDIR [--title "Name"] [--chunk 14000000] [--batch 4]

Writes OUTDIR/index.html and OUTDIR/parts/pNN.mp4, then prints JSON with the page
path, the SHA-256 of the original, and the publish batches (at most 4 pieces,
56 MB, per publish by default). Standard library only.
"""
import argparse
import hashlib
import html
import json
import os
import sys
import zipfile

# Extensions the viewer's downloads capability will save directly. Anything else
# is wrapped in an uncompressed (stored) .zip so the bytes inside stay identical.
ALLOWED = {"gif", "png", "jpg", "jpeg", "webp", "mp4", "webm", "mov", "txt", "json", "md", "docx", "pptx",
           "epub", "csv", "ttf", "html", "svg", "pdf", "xlsx", "zip", "fig"}
MAX_CHUNK = 15_000_000            # per-file limit used for each piece
ARTIFACT_TOTAL = 240_000_000      # safe ceiling for one artifact version (the limit is about 256 MB)


def human(n):
    return f"{n / 1e9:.2f} GB" if n >= 1e9 else f"{n / 1e6:.0f} MB"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Split a file into byte-exact pieces and build its download page.")
    ap.add_argument("file", help="the file to deliver")
    ap.add_argument("outdir", help="a new or empty folder for index.html and parts/")
    ap.add_argument("--title", default=None, help="page heading (defaults to the file name)")
    ap.add_argument("--chunk", type=int, default=14_000_000, help="bytes per piece (max 15,000,000)")
    ap.add_argument("--batch", type=int, default=4, help="pieces per publish (4 x 14 MB = 56 MB, under the 64 MB cap)")
    a = ap.parse_args(argv)

    src = os.path.abspath(a.file)
    if not os.path.isfile(src):
        sys.exit("not a file: " + src)
    if not 0 < a.chunk <= MAX_CHUNK:
        sys.exit(f"--chunk must be between 1 and {MAX_CHUNK:,} bytes (Artifact per-file cap)")
    if os.path.exists(a.outdir) and os.listdir(a.outdir):
        sys.exit("outdir must be new or empty: " + a.outdir)
    os.makedirs(os.path.join(a.outdir, "parts"), exist_ok=True)

    name = os.path.basename(src)
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    note = ""
    if ext not in ALLOWED:  # save() only accepts allowlisted extensions: wrap it, stored (no compression)
        zpath = os.path.join(a.outdir, name + ".zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
            z.write(src, name)
        src, name = zpath, name + ".zip"
        note = f"wrapped in an uncompressed .zip because .{ext or '(none)'} cannot be saved directly"

    size = os.path.getsize(src)
    if size > ARTIFACT_TOTAL:
        sys.exit(f"{size:,} bytes exceeds one artifact (~{ARTIFACT_TOTAL:,}). "
                 "Make volumes of <= 230 MB and run this once per volume.")

    # Pieces carry an .mp4 name and type only because the artifact file store serves a
    # limited set of types. They are raw bytes of the original, not video.
    h, parts = hashlib.sha256(), []
    with open(src, "rb") as f:
        i = 0
        while True:
            b = f.read(a.chunk)
            if not b:
                break
            h.update(b)
            rel = f"parts/p{i:02d}.mp4"
            with open(os.path.join(a.outdir, rel), "wb") as o:
                o.write(b)
            parts.append({"path": rel, "bytes": len(b)})
            i += 1
    sha = h.hexdigest()

    title = html.escape(a.title or name.rsplit(".", 1)[0])
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "page_template.html"), encoding="utf-8") as t:
        page = t.read()
    values = {
        "__TITLE__": title,
        "__NAME_JS__": json.dumps(name).replace("<", "\\u003c"),  # safe inside <script>
        "__SHA__": sha,
        "__TOTAL__": str(size),
        "__N__": str(len(parts)),
        "__HUMAN__": human(size),
        "__EXT__": ext.upper() if ext in ALLOWED else "ZIP",
        "__NAME__": html.escape(name),
    }
    for k, v in values.items():
        page = page.replace(k, v)
    pagepath = os.path.join(a.outdir, "index.html")
    with open(pagepath, "w", encoding="utf-8") as o:
        o.write(page)

    batches = [{p["path"]: {"from": p["path"], "contentType": "video/mp4"} for p in parts[j:j + a.batch]}
               for j in range(0, len(parts), a.batch)]
    print(json.dumps({
        "page": pagepath, "root": os.path.abspath(a.outdir), "save_name": name, "bytes": size,
        "sha256": sha, "pieces": parts, "note": note, "publish_batches": batches,
        "next": "Publish index.html with batch 1 as a new artifact, declare the downloads capability, "
                "publish each later batch to the same artifact, then list its files to verify.",
    }, indent=1))


if __name__ == "__main__":
    main()
