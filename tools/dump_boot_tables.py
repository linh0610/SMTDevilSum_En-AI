import os
import sys
import struct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
boot = open(os.path.join(EXT, "BOOT.BIN"), "rb").read()
sat_tbl = bp.load_sat_tbl(bp.DEFAULT_SATURN_TR)

def dump_region_sat_le(start, end, label):
    print(f"\n=== {label} (sat_LE 0x{start:06X}..0x{end:06X}) ===")
    i = start
    cur = []
    cur_start = start
    found = 0
    while i + 1 < end:
        w = struct.unpack_from("<H", boot, i)[0]
        if w == 0x8000:
            if cur:
                s = "".join(cur)
                if len(s) >= 2:
                    print(f"  0x{cur_start:06X}: {s!r}")
                    found += 1
                cur = []
            cur_start = i + 2
        elif w == 0x8001:
            cur.append("[NL]")
        elif w < 0x0600 and w in sat_tbl:
            if not cur:
                cur_start = i
            cur.append(sat_tbl[w])
        else:
            if cur:
                s = "".join(cur)
                if len(s) >= 2 and any("\u3040" <= c <= "\u9fff" for c in s):
                    print(f"  0x{cur_start:06X}: {s!r}")
                    found += 1
                cur = []
            cur_start = i + 2
        i += 2
    print(f"  (found {found} strings)")

dump_region_sat_le(0x0EF800, 0x0F0200, "BOOT.BIN menus 1")
dump_region_sat_le(0x190800, 0x191200, "BOOT.BIN races/resist/menus")
dump_region_sat_le(0x1C0400, 0x1C0800, "BOOT.BIN menus 2")

# Also dump jis_LE sample around 0x1C1598 (アイテム / 仲魔 / ステータス / 全書 / 登録)
print("\n=== BOOT.BIN jis_LE sample (0x1C1550..0x1C1660) ===")
cur = []
cs = 0x1C1550
for i in range(0x1C1550, 0x1C1660, 2):
    w = struct.unpack_from("<H", boot, i)[0]
    if w == 0x8000:
        if cur:
            print(f"  0x{cs:06X}: {''.join(cur)!r}")
            cur = []
        cs = i + 2
    elif w in bp.JIS_TO_CHAR:
        if not cur: cs = i
        cur.append(bp.JIS_TO_CHAR[w])
    else:
        if cur:
            print(f"  0x{cs:06X}: {''.join(cur)!r}")
            cur = []
        cs = i + 2
