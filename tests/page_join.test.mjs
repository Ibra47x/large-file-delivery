// Runs the generated page's own download code in Node, with a stand-in for the
// viewer's downloads capability, and checks the saved file is byte-identical.
// usage: node --test tests/page_join.test.mjs   (Node 20+; no dependencies)
import { test, after } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash, randomBytes } from "node:crypto";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const script = path.join(here, "..", "skills", "large-file-delivery", "deliver.py");
const python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");

const made = [];
after(() => made.forEach((d) => fs.rmSync(d, { recursive: true, force: true })));

function buildPage(size) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "lfd-"));
  made.push(dir);
  const src = path.join(dir, "sample.mp4");
  fs.writeFileSync(src, randomBytes(size));
  const out = path.join(dir, "out");
  const r = JSON.parse(execFileSync(python, [script, src, out], { encoding: "utf8" }));
  return { dir, src, out, r };
}

// A tiny DOM: just what the page script touches.
function fakeDom() {
  const els = {};
  const el = () => ({ innerHTML: "", textContent: "", className: "", disabled: false, style: {}, handlers: {},
    addEventListener(type, fn) { this.handlers[type] = fn; } });
  return { els, document: { querySelector: (s) => (els[s] ??= el()) } };
}

async function runPage({ out, tamper = false, decline = false, checksumUnavailable = false }) {
  const html = fs.readFileSync(path.join(out, "index.html"), "utf8");
  const code = html.match(/<script>([\s\S]*)<\/script>/)[1];
  const { els, document } = fakeDom();
  let saved = null;
  const claude = {
    use: async (name) => name !== "downloads" ? null : {
      save: async ({ filename, data }) => {
        if (decline) throw Object.assign(new Error("declined"), { code: "declined" });
        saved = { filename, bytes: Buffer.from(await data.arrayBuffer()) };
      },
    },
  };
  const fetch = async (rel) => {
    let buf = fs.readFileSync(path.join(out, rel));
    if (tamper && rel.endsWith("p00.mp4")) { buf = Buffer.from(buf); buf[0] ^= 0xff; }
    return new Response(buf);
  };
  const crypto = checksumUnavailable ? { subtle: { digest: async () => { throw new Error("unavailable"); } } } : globalThis.crypto;
  new Function("document", "claude", "fetch", "crypto", code)(document, claude, fetch, crypto);
  await els["#go"].handlers.click();
  return { saved, msg: els["#msg"].textContent, cls: els["#msg"].className };
}

const sha = (b) => createHash("sha256").update(b).digest("hex");

test("button joins the pieces and saves the identical file", async () => {
  const { src, out, r } = buildPage(30_000_001);
  const { saved, msg, cls } = await runPage({ out });
  assert.equal(saved.filename, "sample.mp4");
  assert.equal(sha(saved.bytes), sha(fs.readFileSync(src)));
  assert.equal(sha(saved.bytes), r.sha256);
  assert.match(msg, /Checksum matched/);
  assert.equal(cls, "ok");
});

test("a corrupted piece is caught before saving", async () => {
  const { out } = buildPage(15_000_000);
  const { saved, msg, cls } = await runPage({ out, tamper: true });
  assert.equal(saved, null);
  assert.match(msg, /does not match/);
  assert.equal(cls, "bad");
});

test("a declined save says so and can be retried", async () => {
  const { out } = buildPage(2_000_000);
  const { msg } = await runPage({ out, decline: true });
  assert.match(msg, /Save cancelled/);
});

test("a checksum that cannot be verified blocks saving", async () => {
  const { out } = buildPage(256);
  const { saved, msg, cls } = await runPage({ out, checksumUnavailable: true });
  assert.equal(saved, null);
  assert.match(msg, /checksum verification unavailable/);
  assert.equal(cls, "bad");
});
