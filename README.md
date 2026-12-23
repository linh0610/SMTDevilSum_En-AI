# SMTDevilSum_En-AI

English fan translation toolkit and patch project for ***Shin Megami Tensei: Devil Summoner* (PSP, Japan Asia)**.

**No game data, ROMs, ISOs, or CHDs are included.** You must supply your own clean dump of `Shin Megami Tensei - Devil Summoner (Japan Asia)` (ISO SHA-1: `F5F129ABBE3A44AADD07EA548314E9D51FC25AB3`, Size: `409,468,928` bytes, CRC32: `99ce4130`).

---

## Latest release (v0.4)

Apply this **22,662-byte upgrade to the v0.2 English ISO**. If you are starting with a Japanese dump, follow the v0.2 instructions below first. [Download the v0.4 patch](https://github.com/linh0610/SMTDevilSum_En-AI/releases/download/v0.4/SMTDevilSum_EN_v0.4_from_v0.2.xdelta)

```powershell
xdelta3 -d -s "base-v02.iso" "SMTDevilSum_EN_v0.4_from_v0.2.xdelta" "Devil Summoner EN v0.4.iso"
```

| Check | Expected digest |
|---|---|
| Input v0.2 ISO (SHA-1) | `1de5ae556f12f8c5bd2e893a6e2022117fd6f06b` |
| Downloaded patch (SHA-256) | `acefada64f4e83e5a0abfcc95bb9a7aac5c5b9d212e9736ea2677980725c6e06` |
| Patched v0.4 ISO (SHA-256) | `d0949c7cc15af89deb8013f79213281358f8b524fa0b297b99f6924adea86589` |

## Prepare the v0.2 English base

- Download **`SMTDevilSum_EN_v0.2.xdelta`** from [Releases](https://github.com/linh0610/SMTDevilSum_En-AI/releases/tag/v0.2) (`382,221` bytes / `0.36 MB`, SHA-1: `78925CF4A243BAE4D712BF5EB9FD25F6DD5CB4A4`).
- Apply to your clean JP ISO (`SHA-1: F5F129ABBE3A44AADD07EA548314E9D51FC25AB3`) with **Delta Patcher**, **xdelta UI**, or `xdelta3`:
  ```powershell
  xdelta3 -d -s "Shin Megami Tensei - Devil Summoner (Japan Asia).iso" "SMTDevilSum_EN_v0.2.xdelta" "Shin Megami Tensei - Devil Summoner (EN).iso"
  ```
- Output EN ISO SHA-1: `1DE5AE556F12F8C5BD2E893A6E2022117FD6F06B`

## Android (PPSSPP) & Save Compatibility
`PARAM.SFO` is untouched (`DISC_ID = ULJM05053`), so the patched English ISO is **100% save-compatible** with your Japanese PSP save files (Windows PPSSPP, Android PPSSPP, and real PSP hardware).

1. Install **PPSSPP** on Android.
2. Copy the patched `.iso` (or convert to `.chd` with `chdman createdvd -i game.iso -o game.chd`) to your phone's ROMs folder.
3. Copy your existing save folder `PSP/SAVEDATA/ULJM05053/` to the same path inside your Android PPSSPP folder (e.g. `Documents/PPSSPP/PSP/SAVEDATA/ULJM05053/`).
4. Load the patched ISO from a fresh boot / normal save (avoid old savestates from before patching).

## Build a private English translation

The current source adds English Gouma-Den choices and city overview labels, tighter dialogue spacing, and complete compact gift and battle response tables. The build can mix your own lines with the existing English dialogue and the compatible English records from the local patch 615 image. The Spanish version served as a layout and encoding reference.

### 1. Prepare the local inputs

From the root of this repository, install Python 3.11 or newer, Pillow, the Keystone assembler binding, and the xdelta3 command-line tool. These PowerShell examples use an isolated Python environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install keystone-engine==0.9.2 "Pillow>=10.1"
New-Item -ItemType Directory -Force work, build | Out-Null
```

Place the clean Japanese ISO at `work/jp.iso`. Place your v0.2 English ISO at `build/base-v02.iso`. You can create that base by applying the v0.2 release in the instructions above. The builder checks each input by its contents.

| Local input | SHA-1 |
|---|---|
| Clean Japanese ISO | `f5f129abbe3a44aadd07ea548314e9d51fc25ab3` |
| English v0.2 base | `1de5ae556f12f8c5bd2e893a6e2022117fd6f06b` |
| Optional patch 615 English reference ISO | `24d644024f998fd71793dc2c715c7a6f50399681` |

### 2. Find a line and supply your wording

Search the base dialogue by phrase. Each match starts with a bank and slot number.

```powershell
.\.venv\Scripts\python tools/private_build.py --base build/base-v02.iso --find "Fuse demons"
```

Create a UTF-8 file at `work/my-dialogue.json`. For example, this changes the right-hand choice in Victor's menu.

```json
{
  "0/272": "Fusion"
}
```

Each key changes one slot. Check the search results for other occurrences if you want to change them too. Keep numbered runtime placeholders such as `[8007]` in their original order. The game substitutes names and values for these. Use `[NL]` for a line break and `[WAIT][CLR]` for a page break. The builder wraps private lines at 20 columns and paginates after three lines. For a choice, use a short single-line label.

### 3. Build the ISO

```powershell
.\.venv\Scripts\python tools/private_build.py --base build/base-v02.iso --jp work/jp.iso --edits work/my-dialogue.json --partial "work/patch-615.iso" --out build/my-english.iso
```

Both `--partial` and `--edits` are optional. Your edits take priority. The importer reads known compact English records from the matching patch 615 image, checks runtime placeholders against the base slot, and uses the v0.2 line for other records. The builder reports imported records and Japanese glyph counts per bank and reads back every changed archive. Choose a new output filename each time.

To edit the AI-authored gift replies and battle quips, change the corresponding line in `translations/gift_lines.txt` or `translations/battle_lines.txt`. Line order and intentional blank lines identify the records. The builder checks the timing markers and byte budget. In the battle line containing `|`, that character marks a pause inside the original message.

### 4. Export and verify a local patch

Use the **same v0.2 English base** when creating and applying this overlay. A private patch can contain any third-party dialogue you imported. Keep it under `build/` alongside your local ISO.

```powershell
xdelta3 -e -s build/base-v02.iso build/my-english.iso build/my-private.xdelta
xdelta3 -d -s build/base-v02.iso build/my-private.xdelta work/roundtrip.iso
if ((Get-FileHash build/my-english.iso).Hash -ne (Get-FileHash work/roundtrip.iso).Hash) {
    throw "Patch verification failed"
}
```

Boot the resulting ISO from a fresh emulator session and load a normal in-game save. A pre-patch emulator savestate can restore the old menus and dialogue from memory.

### Coverage of this build

The city overview abbreviates the park, mountain, Yarai and hill labels to fit four glyphs. It shows Asahi and City Map for the default names and preserves custom place names. English dialogue and choice drawing uses a 12-pixel horizontal advance. The patch 615 import accepted 366 records with the supplied reference. The v0.2 event fallback covers the other dialogue banks. The separate gift and battle tables cover 144 and 363 original message offsets respectively, including intentional silent responses. An automated scan checks for remaining Japanese glyphs in event dialogue. Gameplay branches and text drawn as artwork still require in-game review.

## Credits & References
- **Saturn English translation script, glossary & `PixelOperator.ttf` (CC0)**: [second-save/devil-summoner-en](https://github.com/second-save/devil-summoner-en) (`10,029 / 10,029` translated strings).
- **Prior WIP PSP translation entry**: [Shin Megami Tensei: Devil Summoner - English Translation on romhack.ing](https://romhack.ing/database/content/entry/lBnxBLPnRF21TFZmhVUKdg/shin-megami-tensei-devil-summoner-english-translation) (EsperKnight / `cj_iwakura`).

---

## Changelog

### v0.4 — Status, Compendium and map labels

| Compendium commands | Demon races in the Summon list |
| --- | --- |
| [![Compendium menu showing Register, Summon and Back](docs/screenshots/v0.4/compendium.png)](docs/screenshots/v0.4/compendium.png) | [![Summon list showing Flight, Fairy, Beast, Jirae and Night beside demon names](docs/screenshots/v0.4/races.png)](docs/screenshots/v0.4/races.png) |

Captured in PPSSPP 1.20.4 for Windows. Select either screenshot to view it at full size.

- Shortened the agency commands to fit their two columns.
- Added English status graphics for characters and demons, including the stat graph, loyalty and traits.
- Added English race labels and changed the fusion menu to Compendium, Register and Summon. Narrow two-cell fields use abbreviations.
- Restored Ginza and expanded location labels including Asahi Park, Rinkai Park and Mt. Kasagi.
- Expanded spell names including Megidolaon, Samarecarm, Tetrakarn and Makarakarn.
- Tested selected screens in PPSSPP. Some signs, custom names and dialogue may still need work. Full negotiation and spell coverage remains unverified.

### v0.3 — Fusion, city map and demon responses

- Victor's two-column menu now uses **Fuse**. The Gouma-Den fusion selector, help labels and prompt are in English.
- The city overview uses short English labels. Default place names display as **Asahi** and **City Map**, and player-entered names are preserved.
- Dialogue and choice text advances 12 pixels per character. Gift replies and battle quips cover all 144 and 363 original record offsets, including silent responses.
- The public upgrade preserves the v0.2 event dialogue except for the shortened fusion choice. The private builder can import compatible patch 615 dialogue and your own edits. [Private build and patch export tutorial](https://github.com/linh0610/SMTDevilSum_En-AI#build-a-private-english-translation)
- Verified the public patch by applying it to v0.2 and comparing the full output ISO byte for byte. The reported screens and live negotiation still need in-game visual review.

### [v0.2] - 2026-12-21 — Tighter Readable Font (`10 px`) & Expanded Line Wrapping
- **Patch**: `SMTDevilSum_EN_v0.2.xdelta` (`382,221` bytes, SHA-1 `78925CF4A243BAE4D712BF5EB9FD25F6DD5CB4A4`)
- **Output EN ISO SHA-1**: `1DE5AE556F12F8C5BD2E893A6E2022117FD6F06B`
- Replaced all 62 Latin/digit glyphs (`0-9`, `A-Z`, `a-z`) in `regdata.bin[0]` (`FONT16`) with crisp 1-bit `PixelOperator` (CC0) bitmaps centered in a 10 px cell (`tools/tighten_font.py`).
- Patched all 27 verified MIPS X-cursor advance instructions (`addiu rX, rX, 16 → 10`) after `jal 0x0C003266` (`draw_glyph_2`) in `BOOT.BIN` / `EBOOT.BIN` so letters sit naturally close together.
- Widened text wrapping to match `10 px` spacing: `.EVE` dialogue **28 chars/line × 3 lines/page**, `BUTU_SRF` **28 chars/line**, `BTL_SRF` **16 chars/line**.
- Kept all 4 patched files 100% in-place at their original LBAs (`eve_files.bin`, `regdata.bin`, `BOOT.BIN`, `EBOOT.BIN`).

### [v0.1] - 2026-12-21 — Initial Playable PSP English Patch (`.xdelta`)
- **Patch**: `SMTDevilSum_EN_v0.1.xdelta` (`388,812` bytes, SHA-1 `6C30FC8E2F0EC0FC68B0A246D1B74D4B20AD5C32`)
- **Output EN ISO SHA-1**: `A3702BB3BB652365BB16FF36449ED2EC50E33E73`
- **`.EVE` dialogue (`eve_files.bin`)**: **10,204 / 10,204** unique messages ported from `second-save/devil-summoner-en` + **71** PSP-exclusive lines (`translations/psp_extra_eve.json`: Demon Compendium, Mystic Change, hidden agency room, Guan Yu sidequest, Hokuto/Nanto Seikun, EX Dungeon bosses David/Enoch/Leviathan/Squall).
- **Strict box wrapping & 3-line auto-pagination** (`[WAIT][CLR]`) with reserved placeholder widths (0 overflows across 19,234 pages).
- **`regdata.bin` (patched in-place at LBA `51456`, exact `248,592` bytes)**:
  - `DVLNAME`: `319 / 319` · `CHARNAME`: `6 / 6`
  - `ITEMNAME`: `287 / 287` names + `287 / 287` descriptions
  - `MAGNAME`: `255 / 255` names + `255 / 255` descriptions
  - `BTL_HELP`: `19 / 19` · `NORMHELP`: `57 / 57` · `SPELL_MSG`: `39 / 39` · `BIO_HELP`: `153 / 153` · `TITLE_HELP`: `6 / 6`
  - `BUTU_SRF`: `90 / 144` · `BTL_SRF`: `253 / 363`
- **`BOOT.BIN` / `EBOOT.BIN` (in-place)**: **523** embedded strings (`133 sat_LE + 390 jis_LE`) covering shop/MAG/clinic/bar buttons & descriptions, Gouma-Den/fusion/compendium menus, races, resistances, equipment stats, and field prompts.
- Proper `font16.tbl` punctuation/symbol mappings (`+`, `−`, `=`, `%`, `|`, `×`, `÷`, `;`, `…`), `"1 hits" → "1 hit"` grammar fix, and compacted item/spell/help descriptions.
- Preserved `PARAM.SFO` `DISC_ID = ULJM05053`.

---

## Development Process

### Sources & Base ROM
- **Clean PSP Dump**: `Shin Megami Tensei - Devil Summoner (Japan Asia).chd` extracted via `chdman extractdvd` (MAME 0.289) to `devil_summoner_jp.iso` (`409,468,928` bytes, SHA-1 `F5F129ABBE3A44AADD07EA548314E9D51FC25AB3`, `DISC_ID = ULJM05053`).
- **Saturn English Script**: Cloned [second-save/devil-summoner-en](https://github.com/second-save/devil-summoner-en) (`10,029 / 10,029` translated strings, `csv/database.csv`, `csv/embedded.csv`, `table/font16.tbl`, `tools/tr_desc_rules.py`, and CC0 `table/fonts/PixelOperator.ttf`).
- **Prior WIP PSP Entry**: Checked [romhack.ing](https://romhack.ing/database/content/entry/lBnxBLPnRF21TFZmhVUKdg/shin-megami-tensei-devil-summoner-english-translation) to confirm base ROM hash match. Downloads were behind a bot-verification check, so no patch file was downloaded.

### Reverse-Engineered PSP File Formats
- **Pack Archive Container**: `eve_files.bin`, `regdata.bin`, `datapack.bin`, `datatit.bin`, `statusw.bin`, `frame.bin`, and `savedata.bin` all use `u32 count` + `u32 sizes[count]`, 16-byte aligned header and entries, terminated with `b"PSPCHECK\r\n"`.
- **`flwdat/eve_files.bin`**: 21 `.EVE` files matching Saturn's `0x4800` pointer table + `0x5000` message data layout (`0x12000` bytes each originally), encoded as big-endian `u16` **JIS X 0208 linear index** `w = (ku - 1) * 94 + (ten - 1)`. Match rate vs Saturn: **`10,124 / 10,204` (`99.22%`)** after normalizing `[8023]` ↔ `[NAME]`.
- **`regdata.bin`**:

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

- **`SYSDIR/BOOT.BIN` & `SYSDIR/EBOOT.BIN`**: `BOOT.BIN` is a decrypted PSP ELF (`2,404,599` bytes); replacing encrypted `EBOOT.BIN` with the patched decrypted ELF boots directly in PPSSPP and PSP CFW. Embedded UI strings appear in little-endian `sat_LE` and `jis_LE` (`>= 0x0EC000`). All 27 verified `addiu rX, rX, 16` instructions immediately after `jal 0x0C003266` (`draw_glyph_2`) advance `$a0` (X).

### Build Pipeline
1. `tools/find_unmatched.py` — compares all PSP `.EVE` messages against Saturn translations.
2. `tools/tighten_font.py` — renders 62 crisp 1-bit `PixelOperator` glyphs (`0-9`, `A-Z`, `a-z`) into `regdata.bin[0]`, centered in a 10 px cell.
3. `tools/patch_boot.py` — patches 523 embedded strings in-place (`133 sat_LE + 390 jis_LE`) and patches all 27 verified MIPS X-advance instructions (`16 px → 10 px`).
4. `tools/build_psp.py` — wraps/paginates `.EVE` (`28 cols × 3 lines`), rebuilds `regdata.bin` at exact `248,592` bytes, patches `BOOT.BIN`/`EBOOT.BIN`, and writes everything in-place into the ISO.
5. `xdelta3 -e -f -s jp.iso en.iso patch.xdelta` — generates the distributable `.xdelta` patch.

### Verification
- Round-trip decode checks on every patched file read back out of the rebuilt ISO.
- Box-overflow audit (`tools/measure_boxes.py`) confirming 0 line/page overflows.
- `PARAM.SFO` check confirming `ULJM05053` save ID is untouched.
- Exact `xdelta3 -d` round-trip SHA-1 verification (`EN SHA1 == VER SHA1`).

---

## Technical Difficulties & Lessons Learned through v0.2

1. **Mixed text encodings**: The PSP port mixes four separate encodings (`.EVE` big-endian JIS linear, `regdata.bin` `font16.tbl` big-endian, 8-bit `reg[29]` UTF-8 table, and `BOOT.BIN` little-endian `sat_LE`/`jis_LE` + shifted button slots + UTF-8 save/load prompts). Solved with dedicated per-table encoders/decoders.
2. **Silent `regdata.bin` LBA relocation bug**: Growing `regdata.bin` by ~6 KB appended it to LBA `199936`, causing the game in PPSSPP to show English dialogue (from in-place `eve_files.bin`) alongside Japanese demon/item/spell names (reading old `regdata.bin` at LBA `51456`). Solved by capping `rebuild_mdt()` with `max_bytes` so `regdata.bin` stays exact `248,592` bytes in-place at LBA `51456`.
3. **Box overflows & multi-line pagination**: Initial wrapping produced 5–6 line pages inside 3-line boxes, ignored runtime placeholder expansion (`[8006]`, `[8007]`, `[8019]`, `[NAME]`), and left narrow 11-char `BTL_SRF` quips unwrapped. Solved with measured JP limits, reserved placeholder widths, hard-splitting, and `[WAIT][CLR]`/`[8010]` auto-pagination (**0 overflows**).
4. **Missing punctuation & clipped descriptions**: Fixed-size 84-byte fields clipped longer descriptions; `encode_sat_char()` initially lacked `+`, proper minus `−` (`0x010D`), `=`, `%`, `|`, `;`, and `…`; `tr_desc_rules.py` produced `"1 hits"` and hit a `KeyError: '耐'` on one PSP item. Solved with `compact_desc()`, safe `database.csv` fallback, and proper `font16.tbl` symbol indices.
5. **Wide 16 px full-width spacing ("far apart" text)**: Default `FONT16` left 6–10 px blank around narrow Latin glyphs. Solved with CC0 `PixelOperator` glyphs in `regdata.bin[0]` and 27 verified MIPS `addiu rX, rX, 16 → 10` patches in `BOOT.BIN`/`EBOOT.BIN`.
6. **External & distribution constraints**: `romhack.ing` downloads are behind a bot-verification check (stopped cleanly, no bypass). Full copyrighted ISOs/CHDs are never uploaded to GitHub; releases distribute only `.xdelta` diffs. Native Android APK recompilation is out of scope — PPSSPP for Android with `ULJM05053` saves is the working solution.
7. **Open issue — remaining Gouma-Den / Compendium UI**: Even with 523 `BOOT.BIN`/`EBOOT.BIN` patches and 0 remaining hits for `全書`, `登録`, or `魔晶` across all packs and `EBOOT.BIN`, Gouma-Den / Compendium UI was still reported in Japanese. A screenshot is needed to confirm whether those labels are drawn `MIG.00.1PSP` GIM textures or another runtime source.

---

## Roadmap recorded at v0.2

### High Priority
1. **Verify `v0.2` spacing in PPSSPP**: Check `10 px` X-advance across dialogue, battle menus, item/spell lists, and shops; dial to `9`, `11`, or `12 px` if needed.
2. **Track down remaining Gouma-Den / Compendium UI**: Capture screenshots of any remaining Japanese labels and inspect `datapack.bin` / `statusw.bin` / `datatit.bin` (`MIG.00.1PSP` GIM textures) or missed `BOOT.BIN` slots.
3. **Full `BUTU_SRF` (144/144) & `BTL_SRF` (363/363) coverage**: Currently capped at `90/144` and `254/363` to keep `regdata.bin` at exact `248,592` bytes in-place at LBA `51456`. Shorten/deduplicate entries or trace `regdata.bin`'s exact size reference in `BOOT.BIN` to safely expand it.

### Medium Priority
4. **True Variable-Width Font (VWF)**: Upgrade from fixed `10 px` advance to a per-glyph width table (like the Saturn VWF).
5. **Line-polish & QA pass**: Fix the 1-char clip on `ITEM[240]` (`"full H"` → `"full HP"`), translate the 3 UTF-8 system save/load prompts in `BOOT.BIN` (`0x0EC46C..0x0EC4F0`), and playtest key story beats, shops, negotiation, Gouma-Den, and EX Dungeon bosses end-to-end.

### Platform & Release
6. **Android PPSSPP testing**: Verify the patched ISO (or `.chd`) and `PSP/SAVEDATA/ULJM05053/` save transfer on Android.
7. For every version, commit the changelog, verify a public-only xdelta round trip and publish the matching GitHub release.

---

*Shin Megami Tensei* and *Devil Summoner* are trademarks of Atlus. This is an unofficial, non-commercial fan project.
