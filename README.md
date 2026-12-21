# SMTDevilSum_En-AI

English fan translation toolkit and patch project for ***Shin Megami Tensei: Devil Summoner* (PSP, Japan Asia)**.

**No game data, ROMs, ISOs, or CHDs are included.** You must supply your own clean dump of `Shin Megami Tensei - Devil Summoner (Japan Asia)` (ISO SHA-1: `f5f129abbe3a44aadd07ea548314e9d51fc25ab3`, CRC32: `99ce4130`).

## Credits & References
- **Saturn English translation script & glossary**: [second-save/devil-summoner-en](https://github.com/second-save/devil-summoner-en) (10,029 translated strings, matching ~99% of the PSP `.EVE` dialogue files).
- **Prior WIP PSP translation entry**: [Shin Megami Tensei: Devil Summoner - English Translation on romhack.ing](https://romhack.ing/database/content/entry/lBnxBLPnRF21TFZmhVUKdg/shin-megami-tensei-devil-summoner-english-translation) (EsperKnight / `cj_iwakura`).

## PSP Format Notes
- Pack archives (`eve_files.bin`, `regdata.bin`, `datapack.bin`, etc.) use: `u32 count` + `u32 sizes[count]`, 16-byte aligned entries, terminated with `PSPCHECK\r\n`.
- `eve_files.bin`: 21 `.EVE` dialogue files matching the Saturn `0x4800` / `0x5000` layout, encoded as big-endian `u16` **JIS X 0208 linear indices** `w = (ku - 1) * 94 + (ten - 1)`.
- `regdata.bin`:
  - `reg[4]`: Item table (`287 × 0x68` bytes: `u32 flags`, `8 × u16` name, `u16` description)
  - `reg[5]`: Spell table (`255 × 0x68` bytes: `u32 flags`, `8 × u16` name, `u16` description)
  - `reg[6]`: Demon names (`319 × 8` bytes, 1 byte per tile via `reg[29]`)
  - `reg[7]`: Default character names (`6 × 8` bytes, 1 byte per tile via `reg[29]`)
  - `reg[29]`: UTF-8 glyph character table (`1,539` chars)

## Android (PPSSPP) & Save Compatibility
`PARAM.SFO` is untouched (`DISC_ID = ULJM05053`), so the patched English ISO is **100% save-compatible** with your Japanese PSP save files (Windows PPSSPP, Android PPSSPP, and real PSP hardware).

1. Install **PPSSPP** on Android.
2. Copy `build/devil_summoner_en.iso` (or convert to `.chd` with `chdman createdvd -i devil_summoner_en.iso -o devil_summoner_en.chd`) to your phone's ROMs folder.
3. Copy your existing save folder `PSP/SAVEDATA/ULJM05053/` to the same path inside your Android PPSSPP folder (e.g. `Documents/PPSSPP/PSP/SAVEDATA/ULJM05053/`).
4. Load the patched ISO in PPSSPP — your existing saves appear immediately.

## Build
```powershell
git clone https://github.com/second-save/devil-summoner-en.git
python tools/build_psp.py --iso "path/to/devil_summoner_jp.iso" --out "build/devil_summoner_en.iso"
```

*Shin Megami Tensei* and *Devil Summoner* are trademarks of Atlus. This is an unofficial, non-commercial fan project.
