import os
import sys
import struct
import json
import csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
SAT = bp.DEFAULT_SATURN_TR
ISO_JP = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\devil_summoner_jp.iso"
sat_tbl = bp.load_sat_tbl(SAT)

# 1. Read PARAM.SFO to get exact DISC_ID for save compatibility
with open(ISO_JP, "rb") as f:
    sfo = bp.read_iso_file(f, "/PSP_GAME/PARAM.SFO")
magic, ver, key_tbl_off, data_tbl_off, count = struct.unpack_from("<4sIIII", sfo, 0)
print("=== PARAM.SFO ===")
for i in range(count):
    koff, fmt, dlen, dmax, doff = struct.unpack_from("<HHIII", sfo, 20 + i * 16)
    kend = sfo.index(b"\x00", key_tbl_off + koff)
    key = sfo[key_tbl_off + koff : kend].decode("ascii", "ignore")
    raw = sfo[data_tbl_off + doff : data_tbl_off + doff + dlen]
    if fmt == 0x0204:
        val = raw.rstrip(b"\x00").decode("utf-8", "ignore")
    else:
        val = struct.unpack_from("<I", raw, 0)[0] if len(raw) >= 4 else raw.hex()
    if key in ("DISC_ID", "TITLE", "DISC_VERSION", "PSP_SYSTEM_VER", "CATEGORY"):
        print(f"  {key:16s} = {val!r}")

# 2. Check clipped strings in ITEMNAME (reg[4]), MAGNAME (reg[5]), NORMHELP (reg[14]), TITLE_HELP (reg[30])
reg_raw = open(os.path.join(EXT, "regdata.bin"), "rb").read()
reg = bp.unpack_pack(reg_raw)

sat_tools = os.path.join(os.path.dirname(SAT), "tools")
sys.path.insert(0, sat_tools)
import tr_desc_rules

csv_db = os.path.join(os.path.dirname(SAT), "csv", "database.csv")
csv_rows = {}
with open(csv_db, encoding="utf-8") as cf:
    for r in csv.DictReader(cf):
        csv_rows.setdefault(r["file"], []).append(r)

def check_clips(reg_idx, csv_key, label):
    buf = reg[reg_idx]
    rows = csv_rows[csv_key]
    clips = []
    for i in range(len(buf) // 0x68):
        jp = bp.dec_sat(buf, sat_tbl, i * 0x68 + 20, 84).strip()
        en = None
        if jp:
            try:
                cand = tr_desc_rules.translate(jp)
                if cand and cand != jp and not any("\u3040" <= c <= "\u9fff" for c in cand):
                    en = cand
            except Exception:
                pass
        if not en and i * 2 + 1 < len(rows):
            en = rows[i * 2 + 1].get("english", "")
        if en and len(en.replace("[NL]", "X")) > 41:
            clips.append((i, len(en.replace("[NL]", "X")), en))
    print(f"\n=== {label} clipped (>41 chars): {len(clips)} ===")
    for i, ln, en in clips[:8]:
        print(f"  [{i:3d}] len={ln:2d} {en!r}")

check_clips(4, "ITEMNAME.DAT", "ITEMNAME desc")
check_clips(5, "MAGNAME.DAT", "MAGNAME desc")

# Check NORMHELP
nh = json.load(open(r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\translations\psp_normhelp.json", encoding="utf-8"))
nh_clips = [(k, len(v.replace("[NL]", "X")), v) for k, v in nh.items() if len(v.replace("[NL]", "X")) > 41]
print(f"\n=== NORMHELP clipped (>41 chars): {len(nh_clips)} ===")
for k, ln, v in nh_clips:
    print(f"  len={ln:2d} {v!r}")

# 3. Dump all 153 BIO_HELP (reg[28])
bio = {}
for i in range(len(reg[28]) // 84):
    s = bp.dec_sat(reg[28], sat_tbl, i * 84, 84).strip()
    if s:
        bio[s] = ""
out_bio = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\tpl_biohelp.json"
json.dump(bio, open(out_bio, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(f"\nSaved {len(bio)} unique BIO_HELP strings to {out_bio}")
