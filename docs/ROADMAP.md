# Roadmap (What's Next)

## High Priority
1. **Verify `v0.2` spacing in PPSSPP**
   - Check `10 px` X-advance visually across dialogue, battle menus, item/spell lists, and shops.
   - Tune `cell_w` / MIPS advance (`9`, `10`, `11`, or `12 px`) if any screen feels too tight or too loose.
   - Verify no remaining Japanese glyph clips awkwardly at `10 px` spacing.
2. **Track down remaining Gouma-Den / Compendium UI**
   - Capture screenshots of any Gouma-Den / Compendium / shop screen still showing Japanese text.
   - Inspect `datapack.bin`, `statusw.bin`, and `datatit.bin` (`MIG.00.1PSP` GIM textures) to see whether remaining Japanese labels are drawn images rather than text strings.
   - Patch any confirmed GIM textures or missed `BOOT.BIN` string slots.
3. **Full `BUTU_SRF` (144/144) & `BTL_SRF` (363/363) coverage**
   - Currently capped at `90/144` and `254/363` to keep `regdata.bin` at exact `248,592` bytes in-place at LBA `51456`.
   - Either shorten/deduplicate entries to fit 100% inside the original byte budget, or trace `regdata.bin`'s exact size reference in `BOOT.BIN` to safely expand it.

## Medium Priority
4. **True Variable-Width Font (VWF)**
   - Upgrade from fixed `10 px` monospace advance to a per-glyph width table (matching `second-save/devil-summoner-en`'s Saturn VWF) so narrow letters (`i`, `l`, `t`, `.`, `,`) and wide letters (`M`, `W`) look completely natural.
5. **Line-polish & QA pass**
   - Fix the 1-char clip on `ITEM[240]` (`"full H"` → `"full HP"`).
   - Playtest key story beats, shops, negotiation personalities, Gouma-Den fusion, Compendium, and EX Dungeon bosses end-to-end.
   - Translate the 3 UTF-8 system save/load dialog prompts in `BOOT.BIN` (`0x0EC46C..0x0EC4F0`).

## Platform & Release
6. **Android PPSSPP testing**
   - Verify the patched ISO (or `.chd` conversion) and `PSP/SAVEDATA/ULJM05053/` save transfer on Android PPSSPP.
7. **Cut `v0.3` / `v1.0` `.xdelta` release** once remaining Gouma-Den UI and PPSSPP visual QA are complete.
