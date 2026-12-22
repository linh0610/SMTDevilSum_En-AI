import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
boot = open(os.path.join(EXT, "BOOT.BIN"), "rb").read()
reg = bp.unpack_pack(open(os.path.join(EXT, "regdata.bin"), "rb").read())

# 1. Inspect reg[0] (FONT16: 1872 x 32 bytes = 16x16 1bpp)
f16 = reg[0]
print(f"reg[0] len={len(f16)} (0x{len(f16):X}), /32 = {len(f16)/32:.1f} glyphs")
# Render glyph 0x0B ('A'), 0x0C ('B'), 0x25 ('a'), 0x29 ('e'), 0x2D ('i')
def show_glyph(idx, ch):
    g = f16[idx*32:(idx+1)*32]
    print(f"  Glyph 0x{idx:02X} ({ch!r}):")
    for row in range(16):
        val = struct.unpack_from(">H", g, row*2)[0]
        bits = "".join("#" if (val & (0x8000 >> c)) else "." for c in range(16))
        if "#" in bits:
            print(f"    {row:2d}: {bits}")

for idx, ch in [(0x0B, "A"), (0x25, "a"), (0x2D, "i")]:
    show_glyph(idx, ch)

# 2. Check MIPS references to 0x0003..0x000F font advance / 16 (0x10) / 0x00DC ('A') / 0x00CB ('0') in BOOT.BIN
print("\n=== Checking BOOT.BIN for libfont / sceFont / FONT16 references ===")
for s in [b"sceFont", b"libfont", b"pgf", b".pgf", b"jpn0", b"ltn0", b"flash0:/font"]:
    idx = boot.find(s)
    if idx != -1:
        end = boot.find(b"\x00", idx)
        print(f"  {s!r:14s} @ 0x{idx:06X}: {boot[idx:min(end, idx+48)]!r}")

# 3. Check reg[1] (336B) and reg[2] (2048B) and reg[3] (1512B) - could one be a width table?!
for ridx in [1, 2, 3]:
    b = reg[ridx]
    vals = list(b[:32])
    print(f"  reg[{ridx}] len={len(b):4d}  first32={vals}")
