import os
import sys
import struct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
sat_tbl = bp.load_sat_tbl(bp.DEFAULT_SATURN_TR)
sat_inv = {}
for k, v in sat_tbl.items():
    if v not in sat_inv and len(v) == 1:
        sat_inv[v] = k

def enc_sat_be(s):
    return b"".join(struct.pack(">H", sat_inv[c]) for c in s)

def enc_sat_le(s):
    return b"".join(struct.pack("<H", sat_inv[c]) for c in s)

def enc_jis_be(s):
    return b"".join(struct.pack(">H", bp.CHAR_TO_JIS[c]) for c in s)

def enc_jis_le(s):
    return b"".join(struct.pack("<H", bp.CHAR_TO_JIS[c]) for c in s)

boot = open(os.path.join(EXT, "BOOT.BIN"), "rb").read()
reg_raw = open(os.path.join(EXT, "regdata.bin"), "rb").read()
reg = bp.unpack_pack(reg_raw)

# Search terms: shop options, item options, magic options, races, battle commands
terms = [
    "買う", "売る", "やめる", "話す", "聞く", "相談",
    "使う", "捨てる", "贈る", "装備", "魔法", "仲魔", "魔神", "女神",
    "セーブ", "ロード", "ステータス", "アイテム", "召喚", "帰還",
    "弱点", "無効", "反射", "吸収", "攻撃", "防御", "会話", "逃げる",
    "オート", "合体", "全書", "登録", "閲覧", "分析", "回復",
]

print("=== Scanning BOOT.BIN (sat BE/LE, JIS BE/LE, UTF-8, SJIS, EUC-JP) ===")
for term in terms:
    hits = []
    for enc_name, fn in [
        ("sat_BE", enc_sat_be),
        ("sat_LE", enc_sat_le),
        ("jis_BE", enc_jis_be),
        ("jis_LE", enc_jis_le),
        ("utf8", lambda s: s.encode("utf-8")),
        ("sjis", lambda s: s.encode("shift_jis")),
        ("euc", lambda s: s.encode("euc_jp")),
    ]:
        try:
            pat = fn(term)
        except Exception:
            continue
        pos = boot.find(pat)
        if pos != -1:
            hits.append(f"{enc_name}@0x{pos:06X}")
    if hits:
        print(f"  {term:8s}: {', '.join(hits)}")

# Also check regdata.bin raw (all entries) for any of those terms!
print("\n=== Scanning regdata.bin entries for shop/item/magic options ===")
for ridx, blob in enumerate(reg):
    if ridx in (0, 1, 2, 3, 29):
        continue
    found = []
    for term in terms[:18]:
        for enc_name, fn in [("sat_BE", enc_sat_be), ("sat_LE", enc_sat_le)]:
            try:
                pat = fn(term)
            except Exception:
                continue
            if pat in blob:
                found.append(f"{term}({enc_name})")
                break
    if found:
        print(f"  reg[{ridx:2d}] len={len(blob):6d}: {', '.join(found)}")

# Also inspect reg[18] in detail!
print("\n=== reg[18] sample (5082B) ===")
b18 = reg[18]
p0 = struct.unpack_from(">H", b18, 0)[0]
p1 = struct.unpack_from(">H", b18, 2)[0]
print(f"  ptrs[0..6]={[struct.unpack_from('>H', b18, k*2)[0] for k in range(7)]}")
print(f"  @0x400 raw={b18[0x400:0x440].hex()}")
print(f"  @0x400 ascii={b18[0x400:0x460]!r}")
