# Development Process

This document captures the full end-to-end process used to build the English translation patch for ***Shin Megami Tensei: Devil Summoner* (PSP, Japan Asia)**.

## 1. Sources & Base ROM
- **Clean PSP Dump**: `Shin Megami Tensei - Devil Summoner (Japan Asia).chd` extracted via `chdman extractdvd` (MAME 0.289) to `devil_summoner_jp.iso`:
  - Size: `409,468,928` bytes
  - SHA-1: `F5F129ABBE3A44AADD07EA548314E9D51FC25AB3`
  - `PARAM.SFO` `DISC_ID`: `ULJM05053`
- **Saturn English Script**: Cloned [second-save/devil-summoner-en](https://github.com/second-save/devil-summoner-en) (`10,029 / 10,029` translated strings across 38 JSON files, `csv/database.csv`, `csv/embedded.csv`, `table/font16.tbl`, `tools/tr_desc_rules.py`, and CC0 `table/fonts/PixelOperator.ttf`).
- **Prior WIP PSP Entry**: Checked [romhack.ing](https://romhack.ing/database/content/entry/lBnxBLPnRF21TFZmhVUKdg/shin-megami-tensei-devil-summoner-english-translation) to confirm the exact base ROM hash (`f5f129abbe3a44aadd07ea548314e9d51fc25ab3`). Downloads were behind a bot-verification check, so no patch file was downloaded.

## 2. Reverse-Engineered PSP File Formats

### Pack Archive Container
All major `.bin` packs (`eve_files.bin`, `regdata.bin`, `datapack.bin`, `datatit.bin`, `statusw.bin`, `frame.bin`, `savedata.bin`) share the same header:
- `u32 count`
- `u32 sizes[count]`
- Header padded to 16-byte alignment (`0x10`)
- Each entry padded to 16-byte alignment
- Final entry is always `b"PSPCHECK\r\n"`

### `flwdat/eve_files.bin` (Dialogue)
- Contains 21 `.EVE` files matching the Saturn `0x4800` pointer table + `0x5000` message data layout (`0x12000` bytes each originally, 8 KB larger than Saturn's `0x10000`).
- **Encoding**: Big-endian `u16` **JIS X 0208 linear index**: `w = (ku - 1) * 94 + (ten - 1)`.
- **Match rate vs Saturn**: `10,124 / 10,204` (`99.22%`) automatically matched once `[8023]` ↔ `[NAME]` was normalized.
- Remaining **71** PSP-exclusive/modified strings were translated manually into `translations/psp_extra_eve.json`.

### `regdata.bin` (Font, Names, Help, Battle Text)
| Entry | Size | Encoding | Purpose |
|---|---:|---|---|
| `reg[0]` | `59,904` B | 16×16 1bpp (`1,872` glyphs) | `FONT16` bitmap font |
| `reg[4]` | `29,848` B | `sat_tbl` (`287 × 0x68`) | `ITEMNAME` (flags + 8×u16 name + 84B desc) |
| `reg[5]` | `26,520` B | `sat_tbl` (`255 × 0x68`) | `MAGNAME` (flags + 8×u16 name + 84B desc) |
| `reg[6]` | `2,552` B | 8-bit `reg[29]` (`319 × 8`) | `DVLNAME` (demon names) |
| `reg[7]` | `48` B | 8-bit `reg[29]` (`6 × 8`) | `CHARNAME` (default names) |
| `reg[13]` | `836` B | `sat_tbl` (`19 × 44`) | `BTL_HELP` |
| `reg[14]` | `4,788` B | `sat_tbl` (`57 × 84`) | `NORMHELP` |
| `reg[17]` | `4,586` B | `u16` ptrs + `0x400` `sat_tbl` | `BUTU_SRF` (gift/item refusal lines) |
| `reg[19]` | `7,854` B | `u16` ptrs + `0x400` `sat_tbl` | `BTL_SRF` (in-battle quips) |
| `reg[27]` | `3,276` B | `sat_tbl` (`39 × 84`) | Spell-cast & recovery messages |
| `reg[28]` | `12,852` B | `sat_tbl` (`153 × 84`) | `BIO_HELP` (event/flag summary labels) |
| `reg[29]` | `4,587` B | UTF-8 | 1,539-char glyph lookup table |
| `reg[30]` | `504` B | `sat_tbl` (`6 × 84`) | Title menu help |

### `SYSDIR/BOOT.BIN` & `SYSDIR/EBOOT.BIN`
- `BOOT.BIN` is a **decrypted** PSP ELF (`2,404,599` bytes).
- `EBOOT.BIN` is encrypted (`2,404,944` bytes); replacing it with the patched decrypted ELF works directly in PPSSPP and PSP CFW.
- Embedded UI strings appear in **little-endian** `sat_LE` (`font16.tbl`) and `jis_LE` (JIS linear index) formats in the data section (`>= 0x0EC000`).
- **X-cursor advance**: Located 27 verified `addiu rX, rX, 16` instructions immediately following `jal 0x0C003266` (`draw_glyph_2`), all advancing `$a0` (X), none touching `$a1` (Y).

## 3. Build Pipeline
1. `tools/find_unmatched.py` — extracts and compares all PSP `.EVE` messages against Saturn translations.
2. `tools/tighten_font.py` — renders 62 crisp 1-bit `PixelOperator` glyphs (`0-9`, `A-Z`, `a-z`) into `regdata.bin[0]`, centered inside a 10 px cell.
3. `tools/patch_boot.py` — patches 523 embedded strings in-place (`133 sat_LE + 390 jis_LE`) and patches all 27 verified MIPS X-advance instructions from `16 px → 10 px`.
4. `tools/build_psp.py` — orchestrates extraction, `.EVE` wrapping/auto-pagination (`28 cols × 3 lines`), `regdata.bin` rebuilding (exact `248,592` bytes to stay in-place at LBA `51456`), `BOOT.BIN`/`EBOOT.BIN` patching, and in-place ISO9660 patching.
5. `xdelta3 -e -f -s jp.iso en.iso patch.xdelta` — generates the distributable `.xdelta` patch (`0.36 MB`, zero copyrighted game data).

## 4. Verification
- Round-trip decode check on every patched file read back out of the rebuilt ISO.
- Box-overflow audit (`tools/measure_boxes.py`) confirming 0 line/page overflows across all `.EVE` pages.
- `PARAM.SFO` check confirming `ULJM05053` save ID is untouched.
- Exact `xdelta3 -d` round-trip SHA-1 verification (`EN SHA1 == VER SHA1`).
