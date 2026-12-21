import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

boot = open(r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted\BOOT.BIN", "rb").read()

print("=== FUSION HEAD jis_LE (0x1C1460..0x1C1504) ===")
cur = []
cs = 0x1C1460
for i in range(0x1C1460, 0x1C1504, 2):
    w = struct.unpack_from("<H", boot, i)[0]
    if w in (0, 0x8000):
        if cur:
            print(f"  0x{cs:06X}: {''.join(cur)!r} (w={len(cur)})")
            cur = []
        cs = i + 2
    elif w in bp.JIS_TO_CHAR:
        if not cur: cs = i
        cur.append(bp.JIS_TO_CHAR[w])
    else:
        if cur:
            print(f"  0x{cs:06X}: {''.join(cur)!r} (w={len(cur)})")
            cur = []
        cs = i + 2

for title, s, e in [
    ("FUSION CHART BUTTONS sat_LE", 0x1C1D24, 0x1C1DD0),
    ("COMPENDIUM BUTTONS sat_LE", 0x1C1EF0, 0x1C1F50),
]:
    print(f"\n=== {title} (0x{s:06X}..0x{e:06X}) ===")
    for off in range(s, e, 0x20):
        ws = struct.unpack_from("<10H", boot, off)
        print(f"  0x{off:06X}: {[f'{w:04X}' for w in ws[:8]]}")
