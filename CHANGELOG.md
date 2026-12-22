# Changelog

All notable changes to **SMTDevilSum_En-AI** are documented here.

## [v0.2] - 2026-12-21
**Tighter Readable Font (`10 px`) & Expanded Line Wrapping**

- **Patch**: `SMTDevilSum_EN_v0.2.xdelta` (`382,221` bytes, SHA-1 `78925CF4A243BAE4D712BF5EB9FD25F6DD5CB4A4`)
- **Input JP ISO SHA-1**: `F5F129ABBE3A44AADD07EA548314E9D51FC25AB3`
- **Output EN ISO SHA-1**: `1DE5AE556F12F8C5BD2E893A6E2022117FD6F06B`

### Changed
- Replaced all 62 Latin/digit glyphs (`0-9`, `A-Z`, `a-z`) in `regdata.bin[0]` (`FONT16`) with crisp 1-bit `PixelOperator` (CC0) bitmaps centered in a 10 px cell (`tools/tighten_font.py`).
- Patched all 27 verified MIPS X-cursor advance instructions (`addiu rX, rX, 16 → 10`) after `jal 0x0C003266` (`draw_glyph_2`) in `BOOT.BIN` / `EBOOT.BIN` so letters sit naturally close together.
- Widened text wrapping to match `10 px` spacing: `.EVE` dialogue **28 chars/line × 3 lines/page**, `BUTU_SRF` **28 chars/line**, `BTL_SRF` **16 chars/line**.
- Kept all 4 patched files 100% in-place at their original LBAs (`eve_files.bin`, `regdata.bin`, `BOOT.BIN`, `EBOOT.BIN`).

---

## [v0.1] - 2026-12-21
**Initial Playable PSP English Patch (`.xdelta`)**

- **Patch**: `SMTDevilSum_EN_v0.1.xdelta` (`388,812` bytes, SHA-1 `6C30FC8E2F0EC0FC68B0A246D1B74D4B20AD5C32`)
- **Input JP ISO SHA-1**: `F5F129ABBE3A44AADD07EA548314E9D51FC25AB3`
- **Output EN ISO SHA-1**: `A3702BB3BB652365BB16FF36449ED2EC50E33E73`

### Added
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
- Preserved `PARAM.SFO` `DISC_ID = ULJM05053` for full save compatibility on Windows PPSSPP, Android PPSSPP, and real PSP hardware.
