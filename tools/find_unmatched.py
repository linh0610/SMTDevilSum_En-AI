import os
import re
import struct
import json
import glob
import unicodedata

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
TR_DIR = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\devil-summoner-en\translations"
OUT_DIR = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\translations"
os.makedirs(OUT_DIR, exist_ok=True)

def unpack_pack(name):
    data = open(os.path.join(EXT, name), "rb").read()
    count = struct.unpack_from("<I", data, 0)[0]
    sizes = struct.unpack_from(f"<{count}I", data, 4)
    off = (4 + count * 4 + 0xF) & ~0xF
    entries = []
    for s in sizes:
        entries.append(data[off:off+s])
        off = (off + s + 0xF) & ~0xF
    return entries

jis_chars = {}
for ku in range(1, 95):
    for ten in range(1, 95):
        try:
            jis_chars[(ku, ten)] = bytes([0xA0 + ku, 0xA0 + ten]).decode("euc_jp")
        except UnicodeDecodeError:
            pass

def dec_jis_linear(blob, start):
    out = []
    i = start
    while i + 1 < len(blob):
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
            out.append(jis_chars.get((w // 94 + 1, w % 94 + 1), f"<{w:04X}>"))
    return "".join(out)

def norm(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("−", "-").replace("　", " ").replace("[8023]", "[NAME]")
    s = s.replace("[NL]", "").replace(" ", "").replace("。", "")
    return s.strip()

def norm_strict(s):
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("−", "-").replace("　", " ").replace("[8023]", "[NAME]")
    return s.strip()

sat_exact = {}
sat_nonl = {}
for p in sorted(glob.glob(os.path.join(TR_DIR, "*.json"))):
    d = json.load(open(p, encoding="utf-8"))
    for k, v in d.items():
        if v:
            sat_exact[norm_strict(k)] = v
            sat_nonl[norm(k)] = v

eve = unpack_pack("eve_files.bin")
eve_names = {0: "SHOPSMP", 1: "EVFILE_0", 2: "MESFILE", 3: "EVFILE_1", 4: "EVFILE_2"}
unmatched = {}
total = 0
matched = 0
for idx, blob in enumerate(eve):
    if len(blob) != 0x12000:
        continue
    ptrs = []
    for p in range(0x4800, 0x5000, 2):
        val = struct.unpack_from(">H", blob, p)[0]
        if val == 0xFFFF:
            break
        ptrs.append(val)
    for p in sorted(set(ptrs)):
        m = dec_jis_linear(blob, 0x5000 + p * 2)
        total += 1
        if norm_strict(m) in sat_exact or norm(m) in sat_nonl:
            matched += 1
        else:
            # Skip obvious garbled/unused control strings or ruler
            unmatched[m] = ""

print(f"EVE total uniq: {total}, matched: {matched} ({100.0*matched/total:.2f}%), TRUE unmatched: {len(unmatched)}")
for i, k in enumerate(unmatched.keys()):
    print(f"  [{i+1:2d}] {k[:110]}")

# Also check DVLNAME (reg[6]) vs names_demons.json
reg = unpack_pack("regdata.bin")
font_chars = reg[29].decode("utf-8")
dem_tr = json.load(open(os.path.join(TR_DIR, "names_demons.json"), encoding="utf-8"))
dem_norm = {norm(k): v for k, v in dem_tr.items()}
dvl_total = len(reg[6]) // 8
dvl_hit = 0
for i in range(0, len(reg[6]), 8):
    s = "".join(font_chars[b] for b in reg[6][i:i+8]).strip("　")
    if norm(s) in dem_norm:
        dvl_hit += 1
print(f"\nDVLNAME (reg[6]): {dvl_hit}/{dvl_total} matched names_demons.json")

# Save template for PSP-exclusive lines
tpl_path = os.path.join(OUT_DIR, "psp_extra_eve.json")
with open(tpl_path, "w", encoding="utf-8") as f:
    json.dump(unmatched, f, ensure_ascii=False, indent=2)
print(f"Wrote {tpl_path}")
