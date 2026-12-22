# Technical Difficulties & Lessons Learned

This document records the main obstacles encountered while porting the English translation to the PSP version of *Shin Megami Tensei: Devil Summoner*, along with how each was solved or remains open.

## 1. Mixed Text Encodings Across the Same Game
Unlike a single-encoding game, the PSP port mixes **four** separate text representations:
- **`.EVE` dialogue (`eve_files.bin`)**: Big-endian `u16` JIS X 0208 linear indices `w = (ku - 1) * 94 + (ten - 1)`.
- **`regdata.bin` text tables (`ITEMNAME`, `MAGNAME`, help, battle)**: Big-endian `u16` Saturn `font16.tbl` indices.
- **`regdata.bin` 8-bit name tables (`DVLNAME`, `CHARNAME`)**: 1 byte per tile indexed via `reg[29]` (UTF-8 table, 1,539 chars).
- **`BOOT.BIN` embedded UI**: Little-endian `sat_LE` and `jis_LE`, plus `0x20`-byte shop/Gouma-Den button slots using a slightly shifted kanji mapping (while still sharing `0x000B..0x003E` for ASCII `A-Z a-z`).
- **System save/load prompts (`BOOT.BIN` `0x0EC46C..`)**: Standard UTF-8.

**Solution**: Built separate encoders/decoders per table inside `tools/build_psp.py` and `tools/patch_boot.py`.

## 2. The Silent `regdata.bin` LBA Relocation Bug
Early builds appended `regdata.bin` to the end of the ISO (LBA `199936`) when `BUTU_SRF` + `BTL_SRF` grew by ~6 KB (`248,592 → 254,896` bytes). Even with updated ISO9660 directory entries and PVD volume size, the game in PPSSPP continued showing **English dialogue** (from in-place `eve_files.bin`) alongside **Japanese demon/item/spell names** (reading old `regdata.bin` at LBA `51456`).

**Solution**: Added a `max_bytes` budget in `rebuild_mdt()` so `regdata.bin` stays **exact original size (`248,592` bytes)** and patches **100% in-place at LBA `51456`**. Tradeoff: `BUTU_SRF` (`90/144`) and `BTL_SRF` (`254/363`) are temporarily capped at original byte sizes until we either compact/deduplicate them further or relocate safely with loader verification.

## 3. Box Overflows & Multi-Line Pagination
The first `.EVE` injector wrapped text at 20 chars/line without paginating pages exceeding 3 lines, producing 5–6 line blocks inside a 3-line dialogue box. In addition:
- Runtime placeholders (`[8006]`, `[8007]`, `[8019]`, `[NAME]`, etc.) expand to 4–8 characters, pushing near-full lines past the right edge.
- `BTL_SRF` (in-battle quips) originally used a very narrow `11`-char × `2`-line box.

**Solution**: Measured exact clean JP box limits via `tools/measure_boxes.py`, reserved realistic widths for placeholders, added hard-splitting for oversized words, and auto-paginated `.EVE` pages with `[WAIT][CLR]` (and MDT pages with `[8010]`/`[CLR]`). Result: **0 line overflows, 0 page overflows**.

## 4. Missing Punctuation & Clipped Fixed-Size Descriptions
- Fixed-size 84-byte (`41`-word) description fields clipped longer Saturn strings (`Attack spell front Pow 49\nFire damage to one foe` → cut off at 41 chars).
- `encode_sat_char()` initially lacked `+`, `-` (using katakana `ー` `0x00AD` instead of minus `−` `0x010D`), `=`, `%`, `|`, `;`, and `…`, silently turning `"Str +1"` into `"Str  1"`.
- Rule-translated descriptions produced `"1 hits"` on single-hit weapons, and `tr_desc_rules.py` threw a `KeyError: '耐'` on one PSP item.

**Solution**: Added `compact_desc()` with `"1 hits" → "1 hit"`, wrapped `tr_desc_rules.translate()` with safe fallback to `database.csv`, and mapped the proper `font16.tbl` symbol indices (`0x0100`, `0x0107–0x010F`, `0x00AF`).

## 5. Wide Full-Width Letter Spacing ("Far Apart" Text)
Default `FONT16` draws every character in a fixed `16 px` cell, leaving 6–10 px of empty space around narrow Latin glyphs (`i`, `l`, `t`, `a`, `e`).

**Solution**:
1. Rendered all 62 Latin/digit glyphs (`0-9`, `A-Z`, `a-z`) from CC0 `PixelOperator.ttf` into `regdata.bin[0]` centered inside a 10 px cell (`tools/tighten_font.py`).
2. Located and patched all **27** verified MIPS `addiu rX, rX, 16` X-cursor advance instructions right after `jal 0x0C003266` (`draw_glyph_2`) to `10 px` (`0x000A`).
3. Re-wrapped `.EVE` dialogue to `28 chars/line × 3 lines/page` (well within the 320 px box).

## 6. External Source & Distribution Constraints
- **`romhack.ing` WIP PSP patch**: Download button is behind a bot-verification check; stopped cleanly without attempting to bypass it.
- **No copyrighted ROMs on GitHub**: Cannot upload the full ISO/CHD even in a private repo. Distributed as a `0.36 MB` `.xdelta` patch verified byte-for-byte against the clean JP ISO instead.
- **Android port**: Recompiling the closed-source PSP engine as a native Android APK is out of scope; running the patched ISO in **PPSSPP for Android** with `DISC_ID = ULJM05053` preserves 100% save compatibility.

## 7. Open Issue: Remaining Gouma-Den / Compendium UI
Even after patching 523 `BOOT.BIN`/`EBOOT.BIN` strings (and verifying 0 remaining hits of `全書`, `登録`, `魔晶` across all packs and `EBOOT.BIN`), the user reported Gouma-Den / Demon Compendium UI still showing Japanese text. A **screenshot** is needed to confirm whether those labels are drawn **`MIG.00.1PSP` GIM texture graphics**, a different runtime encoding, or an unpatched overlay/cache.
