import os
import struct
import json
import glob
import unicodedata

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
TR = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\devil-summoner-en\translations"
TBL = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\devil-summoner-en\table\font16.tbl"

def unpack(name):
    d = open(os.path.join(EXT, name), "rb").read()
    c = struct.unpack_from("<I", d, 0)[0]
    sz = struct.unpack_from(f"<{c}I", d, 4)
    off = (4 + c * 4 + 0xF) & ~0xF
    out = []
    for s in sz:
        out.append(d[off : off + s])
        off = (off + s + 0xF) & ~0xF
    return out

sat_tbl = {}
for l in open(TBL, encoding="utf-8"):
    if "=" in l:
        k, v = l.rstrip("\r\n").split("=", 1)
        sat_tbl[int(k, 16)] = v

def dec_sat(blob, start=0, max_bytes=None):
    out = []
    i = start
    end = len(blob) if max_bytes is None else min(len(blob), start + max_bytes)
    while i + 1 < end:
        w = struct.unpack_from(">H", blob, i)[0]
        i += 2
        if w == 0x8000:
            break
        elif w == 0x8001:
            out.append("[NL]")
        elif w == 0x8002:
            out.append("[CLR]")
        elif w == 0x8003:
            out.append("[WAIT]")
        elif w >= 0x8000:
            out.append(f"[{w:04X}]")
        else:
            out.append(sat_tbl.get(w, f"<{w:04X}>"))
    return "".join(out)

def nl(s):
    return unicodedata.normalize("NFKC", s).replace("−", "-").replace("　", " ").replace("[NL]", "").replace(" ", "").replace("。", "").strip()

reg = unpack("regdata.bin")

# Load Saturn translation dictionaries
def load_tr_file(fn):
    d = json.load(open(os.path.join(TR, fn), encoding="utf-8"))
    return {nl(k): v for k, v in d.items() if v}

# Check ITEMNAME / MAGNAME match with names_items.json / names_spells.json
item_tr = load_tr_file("names_items.json")
mag_tr = load_tr_file("names_spells.json")
item_miss = []
for i in range(0, len(reg[4]), 0x68):
    nm = dec_sat(reg[4], i + 4, 16).strip(" ")
    if nm and "＊" not in nm and nl(nm) not in item_tr:
        item_miss.append((i // 0x68, nm))
print(f"ITEMNAME unmatched (excluding ＊): {len(item_miss)}")
for idx, nm in item_miss[:12]:
    print(f"  [{idx:3d}] {nm}")

mag_miss = []
for i in range(0, len(reg[5]), 0x68):
    nm = dec_sat(reg[5], i + 4, 16).strip(" ")
    if nm and "＊" not in nm and nl(nm) not in mag_tr:
        mag_miss.append((i // 0x68, nm))
print(f"MAGNAME unmatched (excluding ＊): {len(mag_miss)}")
for idx, nm in mag_miss[:12]:
    print(f"  [{idx:3d}] {nm}")

# Check reg[13] (BTL_HELP: 836 / 44 = 19!)
print(f"\nreg[13] BTL_HELP: len={len(reg[13])} / 44 = {len(reg[13])/44:.2f}")
for i in range(0, len(reg[13]), 44):
    print(f"  [{i//44:2d}] {dec_sat(reg[13], i, 44).strip()}")

# Check reg[14] (NORMHELP: 4788 / 84 = 57!)
print(f"\nreg[14] NORMHELP: len={len(reg[14])} / 84 = {len(reg[14])/84:.2f}")
for i in range(0, min(len(reg[14]), 84*8), 84):
    print(f"  [{i//84:2d}] {dec_sat(reg[14], i, 84).strip()}")

# Check reg[30] (Title menu help: 504 / 84 = 6!)
print(f"\nreg[30] TITLE_HELP: len={len(reg[30])} / 84 = {len(reg[30])/84:.2f}")
for i in range(0, len(reg[30]), 84):
    print(f"  [{i//84:2d}] {dec_sat(reg[30], i, 84).strip()}")

# Check reg[17], reg[18], reg[19] (u16 ptr table + 0x400 sat_tbl)
for ridx in [17, 19]:
    b = reg[ridx]
    ptrs = []
    for p in range(0, 0x400, 2):
        v = struct.unpack_from(">H", b, p)[0]
        if v == 0xFFFF:
            break
        ptrs.append(v)
    print(f"\nreg[{ridx}] MDT: ptrs={len(ptrs)}, uniq={len(set(ptrs))}, first={dec_sat(b, 0x400 + ptrs[0]*2)!r}")
    for p in ptrs[:5]:
        print(f"    p={p:04X}: {dec_sat(b, 0x400 + p*2)!r}")

# Check reg[27] (battle spell messages)
print(f"\nreg[27] len={len(reg[27])}: splitting on 0x8000")
msgs27 = []
cur = []
for i in range(0, len(reg[27]), 2):
    w = struct.unpack_from(">H", reg[27], i)[0]
    if w == 0x8000:
        if cur:
            msgs27.append("".join(cur))
            cur = []
    elif w == 0x8001:
        cur.append("[NL]")
    elif w == 0x8002:
        cur.append("[CLR]")
    elif w == 0x8003:
        cur.append("[WAIT]")
    elif w >= 0x8000:
        cur.append(f"[{w:04X}]")
    else:
        cur.append(sat_tbl.get(w, f"<{w:04X}>"))
print(f"  count={len(msgs27)} sample={msgs27[:6]}")
