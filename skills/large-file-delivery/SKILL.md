---
name: large-file-delivery
description: Deliver a file the user needs to download that is too big for a normal chat attachment or browser download (roughly over 15 MB, especially videos, renders, archives, datasets, audio, 3D files) from a sandboxed or remote Claude session. Splits the file into byte-exact pieces, publishes them on a private Artifact page, and gives the user one button that rejoins them in the browser, verifies the SHA-256 and saves the identical original. Use whenever a finished deliverable is larger than the attachment path can carry. Delivers the original bytes; never compresses or re-encodes unless the user asks.
---

# Large file delivery

A sandboxed session often cannot hand a big file to the user: attachment paths have size caps, connectors that upload files usually take only small inline payloads, outbound uploads to file hosts are often blocked, and an Artifact page cannot start its own downloads. This skill works around all of that with the Artifact publishing the session already has.

## Rules
1. **Full quality only.** Deliver the exact original bytes. Do not re-encode, downscale or offer a "smaller version", and do not ask whether to compress, unless the user asks for that.
2. **Do it without being asked** once a deliverable is too large to attach. Say in one line that you are using the large-file page, then do it.
3. **Skip known dead ends:** no base64 into upload connectors, no third-party file hosts, no tunnels, and no network-allowlist changes for hosts that exist only to host files.
4. **Keep it private** (the Artifact default). Tell the user the link opens only for their signed-in claude.ai account unless they share it.

## Why it works
- An Artifact holds files up to about **15 MB each, 64 MB per publish, and about 256 MB per artifact version** (as tested; see the README for the date).
- A page that declares the `downloads` capability can call `downloads.save({filename, data: Blob})`. The Blob is passed through untouched, so a page can fetch pieces, join them and save the whole file. Plain `<a download>` links and script-started saves are blocked in the viewer, which is why the capability is required.

## Procedure
1. **Locate the file** (absolute path) and confirm its size. If it is under about 15 MB, attach or publish it the normal way instead.
2. **Generate the pieces and the page** with the bundled script. `<skill-dir>` is this skill's base directory (shown when the skill loads). Use a new, empty output folder inside the working directory, because some sessions cannot publish files from `/tmp`:
   ```bash
   python3 <skill-dir>/deliver.py /abs/path/to/file.ext ./large-file-out/<name> --title "Short Name"
   ```
   It splits the file into 14,000,000-byte pieces (`parts/pNN.mp4`; the `.mp4` name and type are only a carrier the file store accepts, the bytes are the original's), computes the SHA-256, writes `index.html`, and prints `publish_batches` as JSON: groups of at most 4 pieces (56 MB) per publish. If the extension is not one the viewer can save (gif png jpg jpeg webp mp4 webm mov txt json md docx pptx epub csv ttf html svg pdf xlsx zip fig), the script wraps the file in an uncompressed `.zip` first and says so in `note`.
3. **Publish batch 1** as a new artifact: the printed `index.html` as the page, plus batch 1's files at the paths printed, with `icon: "download"` and a one-sentence description. Note the returned URL or slug.
   - **Claude Code (built-in `Artifact` tool):** `file_path` = the page, `root` = the output folder, `files` = batch 1 exactly as printed, `capabilities: {"downloads": true}`. Claude Code asks for approval before a publish that declares a capability.
   - **claude.ai artifact tools (`publish_files` and `declare_capabilities`):** publish `index.html` as `index.html` and each piece at its `parts/pNN.mp4` path, then declare `{"downloads": true}` on the new artifact.
4. **Publish each remaining batch** to the same artifact with that batch's files. Leave the capability and icon alone after the first publish; they carry forward.
5. **Verify once:** list the artifact's files and check that every piece is present with the printed byte size. You cannot press the button yourself, so say that the download itself has not been tried.
6. **Hand over** the link plus: it is private (their claude.ai login); the button joins the pieces, checks the SHA-256 shown on the page and saves the identical file; a desktop browser is the most reliable (some mobile apps refuse or cap saves); the page also lists the pieces for a manual join with `cat p*.mp4 > name.ext`.

## Limits and edge cases
- **Over about 240 MB total:** one artifact cannot hold it and the script refuses. Split the original into volumes of at most 230 MB (`split -b 230000000 -d`, or a stored multi-part archive), run the script once per volume into its own output folder, publish each as its own page, and name them clearly (Part 1 of N). Tell the user how to join the saved volumes in order with `cat`.
- **A wrapped `.zip`** stays in the output folder when the extension needed wrapping; only `index.html` and `parts/` are published.
- **Many small files:** zip them first with no compression (`zip -0`), then deliver the zip.
- **The browser blocks the save:** the pieces list is the fallback, and the SHA-256 on the page is how the user checks a manual join (`sha256sum`).
- **Sharing:** people outside the user's organization cannot save from the page, even with a public link. Inside a Team or Enterprise organization, viewers need a role above Viewer to save.
- Keep the page as generated; do not restyle it unless asked, and do not add third-party scripts.

## Reporting
One short message: the link, the file name and size, that it is byte-identical (give the first 8 characters of the SHA-256), the privacy note, and the browser advice.
