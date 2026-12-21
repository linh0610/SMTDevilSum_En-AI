import os
import struct
import json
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

def dec_sat(blob, start=0, limit=100):
    out = []
    i = start
    n = 0
    while i + 1 < len(blob) and n < limit:
        w = struct.unpack_from(">H", blob, i)[0]
        i += 2
        n += 1
        if w == 0x8000:
            out.append("[END]")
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
fc = reg[29].decode("utf-8")

# Check reg[13], reg[14], reg[17], reg[18], reg[19], reg[27], reg[28], reg[30]
print("=== regdata.bin text-like entries ===")
for idx in [13, 14, 17, 18, 19, 27, 28, 30]:
    b = reg[idx]
    print(f"\n--- reg[{idx}] len={len(b)} (0x{len(b):X}) ---")
    print("  as sat_tbl:", dec_sat(b, 0, 60))
    # Try as u16 offset table -> sat_tbl
    if len(b) > 0x400:
        p0 = struct.unpack_from(">H", b, 0)[0]
        p1 = struct.unpack_from(">H", b, 2)[0]
        if p0 < 0x100 and p1 > p0 and p1 < 0x200:
            print(f"  ptrs[0..5]={[struct.unpack_from('>H', b, k*2)[0] for k in range(6)]}")
            print("  @0x400 sat:", dec_sat(b, 0x400, 60))
    # Try as JIS linear
    jis = {}
    for ku in range(1, 95):
        for ten in range(1, 95):
            try:
                jis[(ku-1)*94+(ten-1)] = bytes([0xA0+ku, 0xA0+ten]).decode("euc_jp")
            except UnicodeDecodeError:
                pass
    jis_s = []
    for k in range(0, min(len(b), 80), 2):
        w = struct.unpack_from(">H", b, k)[0]
        if w == 0x8000:
            jis_s.append("[END]"); break
        elif w >= 0x8000:
            jis_s.append(f"[{w:04X}]")
        else:
            jis_s.append(jis.get(w, f"<{w:X}>"))
    print("  as jis_lin:", "".join(jis_s))

# Check ITEMNAME[0..2] desc and MAGNAME[0..2] desc with sat_tbl!
print("\n=== ITEMNAME[0..2] desc with sat_tbl ===")
for i in range(3):
    rec = reg[4][i*0x68:(i+1)*0x68]
    print(f"  [{i}] name={dec_sat(rec, 4, 8)!r} desc={dec_sat(rec, 20, 42)!r}")

print("\n=== MAGNAME[0..2] desc with sat_tbl ===")
for i in range(3):
    rec = reg[5][i*0x68:(i+1)*0x68]
    print(f"  [{i}] name={dec_sat(rec, 4, 8)!r} desc={dec_sat(rec, 20, 42)!r}")

# Check BOOT.BIN for UTF-8 Japanese strings (e.g. demon races, locations, menu labels)
boot = open(os.path.join(EXT, "BOOT.BIN"), "rb").read()
print("\n=== BOOT.BIN Japanese UTF-8 check ===")
for word in ["魔神", "女神", "雲雀ヶ丘", "矢来区", "セーブ", "ロード", "アイテム", "魔法", "仲魔", "装備", "攻撃", "防御", "弱点", "無効", "反射", "吸収", "ステータス"]:
    b = word.encode("utf-8")
    cnt = boot.count(b)
    if cnt:
        print(f"  {word:12s} UTF-8 hits={cnt:2d} first=0x{boot.index(b):06X}")
