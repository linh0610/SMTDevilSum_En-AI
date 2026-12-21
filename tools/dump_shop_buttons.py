import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

sat_tbl = bp.load_sat_tbl(bp.DEFAULT_SATURN_TR)
boot = open(r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted\BOOT.BIN", "rb").read()

def dump_slots(start, end, title):
    print(f"\n=== {title} (0x{start:06X}..0x{end:06X}, 0x20-byte slots) ===")
    for off in range(start, end, 0x20):
        ws = struct.unpack_from("<10H", boot, off)
        s = "".join(sat_tbl.get(w, f"<{w:X}>") for w in ws if w != 0)
        # Also try reg[29]
        print(f"  0x{off:06X}: {[f'{w:04X}' for w in ws[:6]]}  sat_LE={s!r}")

dump_slots(0x1C36FC, 0x1C377C, "SHOP BUTTONS 1 (Buy/Sell/Equip/Leave)")
dump_slots(0x1C37FC, 0x1C385C, "MAG SHOP BUTTONS (Buy MAG/Sell MAG/Leave)")
dump_slots(0x1C391C, 0x1C3A5C, "HEAL / CLINIC BUTTONS")
dump_slots(0x1C3C5C, 0x1C3D3C, "BAR BUTTONS")
