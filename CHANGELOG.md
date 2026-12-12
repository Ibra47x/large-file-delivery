# Changelog

## 1.0.0 (unreleased)

- First public release.
- `deliver.py` splits a file into byte-exact 14 MB pieces, wraps unsaveable types in a stored `.zip`, and prints publish batches that stay under the 64 MB per-publish limit.
- Download page joins the pieces in the browser, checks the size and SHA-256, and saves through the `downloads` capability, with a manual `cat` fallback.
- SKILL.md covers Claude Code's built-in Artifact tool and the claude.ai artifact tools.
- Tests for the split and rejoin, and for the page's own join-and-verify code.
