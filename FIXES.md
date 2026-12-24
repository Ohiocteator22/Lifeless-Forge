# Lifeless-Forge — Fix & UI Bundle

Branch: `fix/bundle` (based on `main` @ 1eaefc9 "Enhance README features section")

All changes verified: **30 tests passed, 2 platform-skipped**, all 5 algorithms
round-trip through the CLI, benchmark works, GUI screenshot-tested
(light + dark, all 3 tabs).

---

## 1. Showstopper fixes

| # | File(s) | Problem → Fix |
|---|---------|---------------|
| 1 | `pyproject.toml` | `all = [...]` extra was declared **3×** → illegal TOML, `pip install -e .` and pytest both failed to parse. Kept the last (most complete) declaration. |
| 2 | `forge/utils.py` | `normalize_algorithm` only allowed `deflate/lzma/zstd` → `--algo lz4/brotli` crashed everywhere. Now allows all 5. |
| 3 | `forge/core/extraction.py` | `import zstandard as zstd` shadowed `forge.core.algorithms.zstd` → plain `.zst` extraction always raised `AttributeError`. Lib import renamed to `zstd_lib`. |
| 4 | `forge/core/algorithms/zstd.py` | Used `shutil.move` without importing `shutil` → `NameError` on non-tar `.zst` output. Import added. |
| 5 | `forge/benchmark.py` | Extension dict missing `lz4/brotli` → `forge benchmark` always died with `KeyError: 'lz4'`. Also deleted the shared input file after the first algorithm. Both fixed. |
| 6 | `forge/__main__.py`, `forge/gui/__init__.py` | CLI imported the GUI (tkinter) unconditionally → no tkinter = no CLI at all, even `--help`. GUI is now imported lazily; headless systems get a clean message instead of a traceback. |
| 7 | `forge/core/algorithms/deflate.py`, **new** `forge/core/algorithms/zipcrypto.py` | `pyzipper.WZ_ZIP` does not exist — pyzipper cannot *write* legacy ZipCrypto, so `--legacy` never worked. Implemented the traditional PKWARE cipher (key schedule, 12-byte header with CRC check byte, `BaseZipEncrypter` integration, pre-CRC pass per entry). Verified readable by Python's stdlib `zipfile` (Windows-native equivalent) and by forge's own extractor. |

## 2. Behavior / UX fixes

- `forge/cli.py`: invalid combinations (`--format pptx --algo zstd`, bad sizes, …)
  now print a clean one-line error instead of a raw traceback.
- `forge/cli.py` (`compress`): staging into the temp dir by basename silently
  **overwrote same-named files** from different folders (`a/x.txt` + `b/x.txt`).
  Duplicates now get `_2`, `_3` suffixes.
- `forge/cli.py` (`batch`): now delegates to `forge/core/batch.py::generate_batch`
  (the old inline copy duplicated it); JSON-config tasks without `output` get a
  name derived from `--output-pattern`; per-task errors report the task.
- `forge/core/batch.py`: task errors carry task number/output context.
- `forge/utils.py`: `parse_size_string("500K")` was floored to 0 and rejected;
  sub-MB sizes keep fractional precision now.
- `forge/core/info.py`: `forge info` recognizes `.lz4` / `.br` archives too.
- `forge/core/safe_extract.py`: tar extraction uses the `filter="data"` argument
  on Python ≥3.12 (removes the 3.14 deprecation warning, extra hardening).
- `forge/exceptions.py`: `ExtractionError` now also subclasses `ValueError`
  (matching what the security tests and callers expect).
- Removed `forge/extract.py` — a byte-identical dead duplicate of
  `forge/core/safe_extract.py`.
- `README.md`: "ZL4" → "LZ4" typo.

## 3. Test suite (was 0/24 green, now 30 passed / 2 skipped)

- All tests rewritten to the current `CompressionOptions` API (they still called
  the pre-refactor `generate_zip(**kwargs)` signature).
- `tests/test_security.py`: imports fixed via `forge.core` exports
  (`safe_extract_zip/tar`, `HAS_PYZIPPER`); two tests were untriggerable as
  written — `..\..\evil.txt` cannot traverse on POSIX (skipped on non-Windows),
  and `tarfile.add()` strips leading `/` at write time (fixture now builds the
  malicious header with a raw `TarInfo`).
- New coverage: lz4 + brotli single-file and folder round-trips, sub-MB size
  parsing, ZipCrypto verified through stdlib `zipfile`.

## 4. GUI redesign

Files: `forge/gui/{launcher,theme,helpers,tab_single,tab_batch,tab_extract}.py`

- New header with app title/subtitle and a **Dark/Light toggle button**
  (preference saved to `~/.lifeless-forge/config.json`, follows system theme on
  first run).
- Three tabs: **Create** (pattern/file mode radio, size+pattern, format+algorithm
  with live description, ✨ Recommend button using `forge suggest` heuristics,
  password with show/hide, legacy & store options), **Batch** (size series or
  JSON config, output pattern, per-task progress), **Extract** (password,
  custom output dir, indeterminate progress).
- Card-based layout (`Card.TLabelframe`), accent primary button, styled
  notebook tabs, terminal-style log pane, status bar with tips.
- **Thread-safety fix**: worker threads no longer touch Tk widgets directly —
  all updates go through `post(root, fn)` (`root.after`). The old code mutated
  widgets/`messagebox` from daemon threads (undefined behavior).
- Optional deps unchanged: `sv-ttk` (theming) and `tkinterdnd2` (drag & drop)
  are still optional with graceful fallbacks.
- No new dependencies.

## 5. How to apply

Option A — patch your existing checkout:

    git checkout -b fix/bundle
    git apply lifeless-forge-fixes.patch
    python -m pytest tests/        # should end: 30 passed, 2 skipped

Option B — use the bundled repo (`lifeless-forge-fixed.zip`, no `.git`):
copy the files over your working tree, or run it directly.

To open the PR after pushing the branch:

    gh pr create --base main --head fix/bundle \
      --title "Fix 7 showstopper bugs, rewrite test suite, redesign GUI" \
      --body-file FIXES.md
