import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

sat_tbl = bp.load_sat_tbl(bp.DEFAULT_SATURN_TR)
boot = open(r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted\BOOT.BIN", "rb").read()

def dump_both(start, end, title):
    print(f"\n=== {title} (0x{start:06X}..0x{end:06X}) ===")
    cur = []
    cs = start
    for i in range(start, end, 2):
        w = struct.unpack_from("<H", boot, i)[0]
        if w in (0, 0x8000):
            if cur:
                s = "".join(cur).strip()
                if len(s) >= 2:
                    print(f"  0x{cs:06X}: {s!r} (w={len(cur)})")
                cur = []
            cs = i + 2
        elif w in bp.JIS_TO_CHAR:
            if not cur: cs = i
            cur.append(bp.JIS_TO_CHAR[w])
        else:
            if cur:
                s = "".join(cur).strip()
                if len(s) >= 2:
                    print(f"  0x{cs:06X}: {s!r} (w={len(cur)})")
                cur = []
            cs = i + 2

dump_both(0x1C1000, 0x1C1460, "BEFORE FUSION HEAD (0x1C1000..0x1C1460)")
dump_both(0x1C1C80, 0x1C1D24, "FUSION CHART GAP (0x1C1C80..0x1C1D24)")
dump_both(0x1C3DE0, 0x1C4200, "AFTER BAR/EQUIP (0x1C3DE0..0x1C4200)")

# Also check 0x1C1C80..0x1C1D24 as raw sat_LE hex (0x20-byte button slots!)
print("\n=== RAW sat_LE 0x1C1C80..0x1C1D24 ===")
for off in range(0x1C1C80, 0x1C1D24, 0x10):
    ws = struct.unpack_from("<8H", boot, off)
    if any(ws):
        print(f"  0x{off:06X}: {[f'{w:04X}' for w in ws]}")
