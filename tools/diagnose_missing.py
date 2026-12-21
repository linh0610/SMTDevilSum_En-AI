import os
import sys
import struct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

ISO_EN = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\build\devil_summoner_en.iso"
ISO_JP = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\devil_summoner_jp.iso"
SAT = bp.DEFAULT_SATURN_TR
sat_tbl = bp.load_sat_tbl(SAT)

# 1. Read patched reg[4], reg[5], reg[6] from ISO_EN
with open(ISO_EN, "rb") as f:
    reg_raw = bp.read_iso_file(f, "/PSP_GAME/USRDIR/regdata.bin")
    reg_lba_info = bp.find_iso_file(f, "/PSP_GAME/USRDIR/regdata.bin")
    f.seek(16 * 2048 + 80)
    pvd_l = struct.unpack("<I", f.read(4))[0]
    f.seek(0, 2)
    iso_sectors = f.tell() // 2048

reg = bp.unpack_pack(reg_raw)
fc = reg[29].decode("utf-8")
print(f"regdata.bin in ISO_EN: rec_off={reg_lba_info[0]} lba={reg_lba_info[1]} size={reg_lba_info[2]} pvd_sectors={pvd_l} actual_sectors={iso_sectors}")

# Print sample raw bytes of ITEMNAME[0..3], MAGNAME[0..3], DVLNAME[0..3]
print("\n=== Patched ITEMNAME[0..3] ===")
for i in range(4):
    ws = struct.unpack_from(">8H", reg[4], i * 0x68 + 4)
    print(f"  [{i}] hex={[hex(w) for w in ws]}  as_reg29={''.join(fc[w] for w in ws if w < len(fc))!r}  as_sat={''.join(sat_tbl.get(w,'?') for w in ws)!r}")

print("\n=== Patched MAGNAME[0..3] ===")
for i in range(4):
    ws = struct.unpack_from(">8H", reg[5], i * 0x68 + 4)
    print(f"  [{i}] hex={[hex(w) for w in ws]}  as_reg29={''.join(fc[w] for w in ws if w < len(fc))!r}  as_sat={''.join(sat_tbl.get(w,'?') for w in ws)!r}")

print("\n=== Patched DVLNAME[0..3] ===")
for i in range(4):
    bs = reg[6][i * 8 : (i + 1) * 8]
    print(f"  [{i}] hex={[hex(b) for b in bs]}  as_reg29={''.join(fc[b] for b in bs if b < len(fc))!r}  as_sat={''.join(sat_tbl.get(b,'?') for b in bs)!r}")

# 2. Check if BOOT.BIN or ANY OTHER file inside ISO_EN still contains unpatched item/spell/demon names!
sat_inv = {}
for k, v in sat_tbl.items():
    if len(v) == 1 and v not in sat_inv:
        sat_inv[v] = k

def pat_sat_be(s): return b"".join(struct.pack(">H", sat_inv[c]) for c in s)
def pat_sat_le(s): return b"".join(struct.pack("<H", sat_inv[c]) for c in s)
def pat_reg29_8(s): return bytes(fc.index(c) for c in s)
def pat_jis_le(s): return b"".join(struct.pack("<H", bp.CHAR_TO_JIS[c]) for c in s)
def pat_jis_be(s): return b"".join(struct.pack(">H", bp.CHAR_TO_JIS[c]) for c in s)

check_words = [
    ("アセイミー", [pat_sat_be, pat_sat_le, pat_jis_le, pat_jis_be, pat_reg29_8]),
    ("ランドール", [pat_sat_be, pat_sat_le, pat_jis_le, pat_jis_be, pat_reg29_8]),
    ("ヴィシュヌ", [pat_sat_be, pat_sat_le, pat_jis_le, pat_jis_be, pat_reg29_8]),
    ("アギラオ", [pat_sat_be, pat_sat_le, pat_jis_le, pat_jis_be, pat_reg29_8]),
    ("ピクシー", [pat_sat_be, pat_sat_le, pat_jis_le, pat_jis_be, pat_reg29_8]),
    ("ディア", [pat_sat_be, pat_sat_le, pat_jis_le, pat_jis_be, pat_reg29_8]),
]

print("\n=== Scanning patched ISO_EN BOOT.BIN for leftover JP item/spell/demon names ===")
with open(ISO_EN, "rb") as f:
    boot = bp.read_iso_file(f, "/PSP_GAME/SYSDIR/BOOT.BIN")
for word, fns in check_words:
    found = []
    for fn in fns:
        try:
            p = fn(word)
        except Exception:
            continue
        pos = boot.find(p)
        if pos != -1:
            found.append(f"{fn.__name__}@0x{pos:06X}")
    if found:
        print(f"  {word:8s}: {', '.join(found)}")

# 3. Also check patched eve[0] (SHOPSMP) for shop menu / item / section strings!
with open(ISO_EN, "rb") as f:
    eve = bp.unpack_pack(bp.read_iso_file(f, "/PSP_GAME/USRDIR/flwdat/eve_files.bin"))
print("\n=== Patched eve[0] (SHOPSMP) sample ===")
for p_i in range(0, 12):
    p = struct.unpack_from(">H", eve[0], 0x4800 + p_i * 2)[0]
    s = bp.decode_jis_linear(eve[0], 0x5000 + p * 2)
    print(f"  [{p_i:2d}] {s[:80]!r}")

# 4. Check what shop option words ('買う', '売る', 'ウエポン', 'アーム', 'グッズ', 'ドラッグ') exist in BOOT.BIN!
print("\n=== Shop section/option scan in BOOT.BIN ===")
for w in ["ウエポン", "アーム", "グッズ", "ドラッグ", "購入", "売却", "やめる", "鑑定", "回復", "ショップ"]:
    hits = []
    for fn in [pat_sat_be, pat_sat_le, pat_jis_le, pat_jis_be, pat_reg29_8]:
        try:
            p = fn(w)
        except Exception:
            continue
        pos = boot.find(p)
        if pos != -1:
            hits.append(f"{fn.__name__}@0x{pos:06X}")
    if hits:
        print(f"  {w:8s}: {', '.join(hits)}")
