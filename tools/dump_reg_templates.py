import os
import struct
import csv
import json
import unicodedata

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
SAT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\devil-summoner-en"
TBL = os.path.join(SAT, "table", "font16.tbl")
CSV_DB = os.path.join(SAT, "csv", "database.csv")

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

reg = unpack("regdata.bin")

# Dump NORMHELP (reg[14]) -> JSON template
normhelp = {}
for i in range(0, len(reg[14]), 84):
    s = dec_sat(reg[14], i, 84).strip()
    if s:
        normhelp[s] = ""

# Dump TITLE_HELP (reg[30])
titlehelp = {}
for i in range(0, len(reg[30]), 84):
    s = dec_sat(reg[30], i, 84).strip()
    if s:
        titlehelp[s] = ""

# Dump SPELL_MSG (reg[27])
spellmsg = {}
for i in range(0, len(reg[27]), 84):
    s = dec_sat(reg[27], i, 84).strip()
    if s:
        spellmsg[s] = ""

print(f"NORMHELP unique: {len(normhelp)}, TITLE_HELP unique: {len(titlehelp)}, SPELL_MSG unique: {len(spellmsg)}")
print("=== TITLE_HELP ===")
for k in titlehelp:
    print(" ", k)
print("\n=== NORMHELP (first 25) ===")
for k in list(normhelp)[:25]:
    print(" ", k)

# Check BIO_HELP (reg[28])
bio_list = [dec_sat(reg[28], i, 84).strip() for i in range(0, len(reg[28]), 84)]
bio_nonempty = [s for s in bio_list if s]
print(f"\nBIO_HELP (reg[28]): {len(bio_nonempty)}/{len(bio_list)} non-empty")
for s in bio_nonempty[:10]:
    print(" ", s)

# Check database.csv index alignment for ITEMNAME.DAT and MAGNAME.DAT!
rows_by_file = {}
with open(CSV_DB, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        rows_by_file.setdefault(r["file"], []).append(r)

print("\ndatabase.csv files:", {k: len(v) for k, v in rows_by_file.items()})
if "ITEMNAME.DAT" in rows_by_file:
    it_rows = rows_by_file["ITEMNAME.DAT"]
    print("  ITEMNAME.DAT[0..3]:", [(r.get("id"), r.get("field"), r.get("japanese","")[:16], r.get("english","")[:16]) for r in it_rows[:6]])
if "MAGNAME.DAT" in rows_by_file:
    mg_rows = rows_by_file["MAGNAME.DAT"]
    print("  MAGNAME.DAT[0..3]:", [(r.get("id"), r.get("field"), r.get("japanese","")[:16], r.get("english","")[:16]) for r in mg_rows[:6]])

# Save JSON templates for NORMHELP, TITLE_HELP, SPELL_MSG
out_dir = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work"
json.dump(normhelp, open(os.path.join(out_dir, "tpl_normhelp.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(titlehelp, open(os.path.join(out_dir, "tpl_titlehelp.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(spellmsg, open(os.path.join(out_dir, "tpl_spellmsg.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
