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

# Check ASCII / punct slots in sat_tbl
print("=== sat_tbl ASCII / punctuation (0x00..0x3F, 0xAD..0xCC) ===")
for k in sorted(sat_tbl):
    if k <= 0x3F or (0xAD <= k <= 0xCC):
        if k in (0, 1, 0xA, 0xB, 0x24, 0x25, 0x3E) or k >= 0xAD:
            print(f"  {k:04X}: {sat_tbl[k]!r}", end="  ")
print()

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

# Load ALL Saturn translations
sat_all = {}
for p in glob.glob(os.path.join(TR, "*.json")):
    d = json.load(open(p, encoding="utf-8"))
    for k, v in d.items():
        if v:
            sat_all.setdefault(nl(k), v)

reg = unpack("regdata.bin")

def check_fixed(idx, rec_size, label):
    b = reg[idx]
    n = len(b) // rec_size
    hit = 0
    for i in range(n):
        s = dec_sat(b, i * rec_size, rec_size).strip()
        if not s or nl(s) in sat_all:
            hit += 1
    print(f"  reg[{idx:2d}] {label:12s}: {hit:3d}/{n:3d} matched (rec={rec_size}B)")

def check_mdt(idx, label):
    b = reg[idx]
    ptrs = []
    for p in range(0, 0x400, 2):
        v = struct.unpack_from(">H", b, p)[0]
        if v == 0xFFFF:
            break
        ptrs.append(v)
    uniq = sorted(set(ptrs))
    hit = sum(1 for p in uniq if nl(dec_sat(b, 0x400 + p * 2)) in sat_all)
    print(f"  reg[{idx:2d}] {label:12s}: {hit:3d}/{len(uniq):3d} matched (MDT)")

print("\n=== regdata.bin match rates against Saturn translations ===")
check_fixed(13, 44, "BTL_HELP")
check_fixed(14, 84, "NORMHELP")
check_fixed(27, 84, "SPELL_MSG")
check_fixed(28, 84, "BIO_HELP")
check_fixed(30, 84, "TITLE_HELP")
check_mdt(17, "BUTU_SRF")
check_mdt(19, "BTL_SRF")

# Check ITEMNAME & MAGNAME descriptions vs Saturn desc_rules.json / CSV
csv_db = os.path.join(os.path.dirname(TR), "csv", "database.csv")
print(f"\nChecking Saturn database.csv: exists={os.path.exists(csv_db)}")
if os.path.exists(csv_db):
    import csv
    db_map = {}
    with open(csv_db, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            jp = row.get("japanese", "")
            en = row.get("english", "")
            if jp and en:
                db_map.setdefault(nl(jp), en)
    item_n_hit = sum(1 for i in range(0, len(reg[4]), 0x68) if nl(dec_sat(reg[4], i+4, 16)) in db_map)
    item_d_hit = sum(1 for i in range(0, len(reg[4]), 0x68) if nl(dec_sat(reg[4], i+20, 84)) in db_map)
    mag_n_hit = sum(1 for i in range(0, len(reg[5]), 0x68) if nl(dec_sat(reg[5], i+4, 16)) in db_map)
    mag_d_hit = sum(1 for i in range(0, len(reg[5]), 0x68) if nl(dec_sat(reg[5], i+20, 84)) in db_map)
    print(f"  ITEMNAME via database.csv: names={item_n_hit}/287  descs={item_d_hit}/287")
    print(f"  MAGNAME  via database.csv: names={mag_n_hit}/255  descs={mag_d_hit}/255")
