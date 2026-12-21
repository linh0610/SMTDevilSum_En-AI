import os
import re
import sys
import struct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
sat_tbl = bp.load_sat_tbl(bp.DEFAULT_SATURN_TR)

def measure_pages(msgs, label):
    max_line = 0
    max_lines = 0
    line_hist = {}
    for m in msgs:
        pages = re.split(r"\[CLR\]|\[WAIT\]", m)
        for p in pages:
            if not p:
                continue
            lines = p.split("[NL]")
            max_lines = max(max_lines, len(lines))
            line_hist[len(lines)] = line_hist.get(len(lines), 0) + 1
            for ln in lines:
                # Count visible glyphs (tags count as 0 here)
                vis = len(re.sub(r"\[[^\]]+\]", "", ln))
                if vis > max_line:
                    max_line = vis
    print(f"  {label:14s}: max_line={max_line:2d}  max_lines/page={max_lines:2d}  lines_dist={dict(sorted(line_hist.items()))}")

eve_raw = open(os.path.join(EXT, "eve_files.bin"), "rb").read()
eve = bp.unpack_pack(eve_raw)

print("=== CLEAN JP BOX DIMENSIONS ===")
story_msgs = []
talk_msgs = []
for idx, blob in enumerate(eve):
    if len(blob) != 0x12000:
        continue
    ptrs = []
    for p in range(0x4800, 0x5000, 2):
        v = struct.unpack_from(">H", blob, p)[0]
        if v == 0xFFFF:
            break
        ptrs.append(v)
    msgs = [bp.decode_jis_linear(blob, 0x5000 + p * 2) for p in sorted(set(ptrs))]
    if idx in (0, 1, 2, 3, 4):
        story_msgs.extend(msgs)
    else:
        talk_msgs.extend(msgs)

measure_pages(story_msgs, "EVE story/NPC")
measure_pages(talk_msgs, "EVE talk")

reg_raw = open(os.path.join(EXT, "regdata.bin"), "rb").read()
reg = bp.unpack_pack(reg_raw)

for idx, label in [(17, "BUTU_SRF"), (19, "BTL_SRF")]:
    b = reg[idx]
    ptrs = []
    for p in range(0, 0x400, 2):
        v = struct.unpack_from(">H", b, p)[0]
        if v == 0xFFFF:
            break
        ptrs.append(v)
    msgs = [bp.dec_sat(b, sat_tbl, 0x400 + p * 2) for p in sorted(set(ptrs))]
    measure_pages(msgs, label)

for idx, rs, label in [(13, 44, "BTL_HELP"), (14, 84, "NORMHELP"), (27, 84, "SPELL_MSG"), (30, 84, "TITLE_HELP")]:
    b = reg[idx]
    msgs = [bp.dec_sat(b, sat_tbl, i * rs, rs).strip() for i in range(len(b) // rs)]
    measure_pages([m for m in msgs if m], label)

# Also measure CURRENT patched EN overflows!
en_iso = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\build\devil_summoner_en.iso"
with open(en_iso, "rb") as f:
    en_eve = bp.unpack_pack(bp.read_iso_file(f, "/PSP_GAME/USRDIR/flwdat/eve_files.bin"))
    en_reg = bp.unpack_pack(bp.read_iso_file(f, "/PSP_GAME/USRDIR/regdata.bin"))

print("\n=== CURRENT PATCHED EN OVERFLOWS (>20 chars OR >3 lines/page) ===")
over_line = 0
over_page = 0
total_pages = 0
for idx, blob in enumerate(en_eve):
    if len(blob) != 0x12000:
        continue
    ptrs = []
    for p in range(0x4800, 0x5000, 2):
        v = struct.unpack_from(">H", blob, p)[0]
        if v == 0xFFFF:
            break
        ptrs.append(v)
    for p in sorted(set(ptrs)):
        m = bp.decode_jis_linear(blob, 0x5000 + p * 2)
        for pg in re.split(r"\[CLR\]|\[WAIT\]", m):
            if not pg:
                continue
            total_pages += 1
            lns = pg.split("[NL]")
            if len(lns) > 3:
                over_page += 1
            if any(len(re.sub(r"\[[^\]]+\]", "", ln)) > 20 for ln in lns):
                over_line += 1
print(f"  EVE pages={total_pages}  >3 lines/page={over_page} ({100*over_page/total_pages:.1f}%)  >20 chars/line={over_line}")

for idx, label in [(17, "BUTU_SRF"), (19, "BTL_SRF")]:
    b = en_reg[idx]
    ptrs = []
    for p in range(0, 0x400, 2):
        v = struct.unpack_from(">H", b, p)[0]
        if v == 0xFFFF:
            break
        ptrs.append(v)
    ol = 0
    op = 0
    for p in sorted(set(ptrs)):
        m = bp.dec_sat(b, sat_tbl, 0x400 + p * 2)
        for pg in re.split(r"\[CLR\]|\[WAIT\]", m):
            lns = pg.split("[NL]")
            if len(lns) > 3:
                op += 1
            if any(len(re.sub(r"\[[^\]]+\]", "", ln)) > 18 for ln in lns):
                ol += 1
    print(f"  {label:10s}: >3 lines/page={op}  >18 chars/line={ol}")
