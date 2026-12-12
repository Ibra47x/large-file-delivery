# Contributing

Thanks for taking a look.

- **Reports from other surfaces are the most useful thing.** If you tried the skill in a Claude surface not listed under "Tested on" in the README, open an issue saying where, the file size, and whether the button or the fallback worked.
- **Keep it dependency-free.** `deliver.py` uses only the Python standard library, and the page loads no third-party scripts. Please keep it that way.
- **Never change the bytes.** Any change must keep the delivered file identical to the original. The tests check this; run them before opening a pull request:

```bash
python3 -m unittest discover -s tests
node --test tests/page_join.test.mjs
```

- **Limits change.** If Artifact limits or the `downloads` capability change, update the numbers in SKILL.md, the README and `deliver.py` together, and note the date you tested.
