# large-file-delivery

**A Claude skill that gets big files out of a sandboxed Claude session, byte for byte.**

[![tests](https://github.com/Ibra47x/large-file-delivery/actions/workflows/test.yml/badge.svg)](https://github.com/Ibra47x/large-file-delivery/actions/workflows/test.yml)
[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![tested: December 2026](https://img.shields.io/badge/tested-Dec%202026-informational)

When Claude works in a cloud sandbox, a finished render, dataset or archive can be stuck there. Attachments have size caps, upload connectors usually take only small inline payloads, file hosts are often blocked, and Artifact pages can't start downloads on their own. Most people end up compressing the file or giving up.

This skill splits the file into pieces, publishes them on a **private** Artifact page, and gives you one button. Your browser fetches the pieces, joins them, checks the SHA-256 against the original and saves the **identical file**. Nothing is re-encoded.

<p align="center">
  <img src="docs/images/page-ready-light.png" width="49%" alt="The download page for a 98 MB sample file, with a single download button and the original's SHA-256">
  <img src="docs/images/page-downloading-dark.png" width="49%" alt="The same page in dark mode while it fetches piece 5 of 8">
</p>

## Who it's for

Anyone whose Claude session runs somewhere other than their own disk: Claude Code on the web and other cloud sessions, claude.ai sessions that can run code and publish Artifacts, and remote sessions you check in on from a phone. If Claude runs locally on your machine, you already have the file and don't need this.

## How it works

![The file is split into 14 MB pieces in the session, published to a private Artifact page, then joined and checked in your browser](docs/images/how-it-works.svg)

1. `deliver.py` cuts the file into 14,000,000-byte pieces, records the SHA-256, and writes a small download page.
2. Claude publishes the page and pieces as one private Artifact, in batches that stay under the per-publish limit, and turns on the page's `downloads` capability.
3. You press **Download full-quality file**. The page fetches every piece, checks the total size and the SHA-256, then hands the joined file to the viewer's save dialog.

If your browser won't save from the page, every piece is listed underneath, along with the one command that joins them.

<p align="center">
  <img src="docs/images/page-verified-light.png" width="49%" alt="The page after saving: Saved. Checksum matched the original, byte for byte.">
  <img src="docs/images/page-fallback-dark.png" width="49%" alt="The fallback list of eight pieces and the cat command that joins them">
</p>

### What's different about it

There are good splitting skills already. Most of them cut text into chunks so a model can read it, or split media to send through a chat app. As far as I could find, none of them handle the last step: getting one large binary from a sandbox to a person, with no extra service, and proving it arrived intact.

| | This skill | Chunking skills for context | Split and send to a chat app | `split` and `cat` by hand |
|---|---|---|---|---|
| Keeps the original bytes | Yes | No, splits on text boundaries | Often re-zips or cuts by time | Yes |
| Rejoins for you | In the browser, one button | No | No | You run `cat` |
| Checks integrity | SHA-256 against the original | Size or record counts | No | Only if you add it |
| Needs another service | No, uses Artifacts | No | Yes | Somewhere to host the pieces |

## Install

**Claude Code (plugin)**

```
/plugin marketplace add Ibra47x/large-file-delivery
/plugin install large-file-delivery@large-file-delivery
```

**With the skills CLI**

```bash
npx skills add Ibra47x/large-file-delivery
```

**By hand.** Copy `skills/large-file-delivery/` into `~/.claude/skills/` (or your project's `.claude/skills/`). On claude.ai, zip that folder and upload it as a custom skill in your settings.

## Usage

You don't need to call it. When a finished file is too big to attach, Claude says it's using the large-file page and does the rest. You can also ask for it:

> Send me the final render with the large-file page.

Under the hood, the script is plain Python with no dependencies:

```bash
python3 skills/large-file-delivery/deliver.py ./render.mov ./large-file-out/render --title "Final render"
```

It prints JSON with the page path, the SHA-256 and the publish batches. [SKILL.md](skills/large-file-delivery/SKILL.md) has the full procedure Claude follows, for both Claude Code's built-in Artifact tool and the claude.ai artifact tools.

## Limits

- **It depends on today's Artifact limits.** As tested: about 15 MB per file, 64 MB per publish and about 256 MB per artifact. If Anthropic changes those or how the `downloads` capability works, this may need an update, or stop being needed at all.
- **About 240 MB per page.** Bigger files go out as several pages (Part 1 of N); SKILL.md covers the steps.
- **Private by default.** The page opens only for your signed-in claude.ai account. People outside your organization can't save from it, even with a public link. In Team and Enterprise organizations, a viewer needs a role above Viewer to save.
- **Desktop browsers work best.** Some mobile apps refuse or cap saves; the pieces list always works.
- **Memory.** The page holds the whole file in memory while it joins and hashes it. That's fine at these sizes, but it's why there is a cap.
- **Piece names.** Pieces are stored as `pNN.mp4` because the Artifact file store serves a limited set of types. They are raw bytes of your file, not video.
- **Fonts.** The page loads Inter Tight and JetBrains Mono from Google Fonts, which Artifact pages allow. Nothing else is fetched from outside.

## Tests

```bash
python3 -m unittest discover -s tests        # split, rejoin and compare, zip wrapping, batching
node --test tests/page_join.test.mjs         # runs the page's own download code against real pieces
```

The Node test runs the generated page's script with a stand-in for the viewer's save call. It checks that the saved file matches the original byte for byte, that a corrupted piece is caught before saving, that an unavailable checksum verifier blocks saving, and that a cancelled save says so. The button itself has only been tried in the real claude.ai viewer by hand.

## Tested on

December 2026, Claude cloud sessions on claude.ai. Pages of up to about 145 MB in one artifact, and larger files split across two pages. If you try it elsewhere, an issue saying what worked is very welcome.

## Contributing

Issues and pull requests are welcome, especially reports from other Claude surfaces. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
