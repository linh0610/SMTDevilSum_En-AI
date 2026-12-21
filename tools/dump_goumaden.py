import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

sat_tbl = bp.load_sat_tbl(bp.DEFAULT_SATURN_TR)
boot = open(r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted\BOOT.BIN", "rb").read()

# 1. Search key Gouma-Den / fusion terms in BOOT.BIN
def enc_jis_le(s): return b"".join(struct.pack("<H", bp.CHAR_TO_JIS[c]) for c in s)
sat_inv = {v: k for k, v in sat_tbl.items() if len(v) == 1}
def enc_sat_le(s): return b"".join(struct.pack("<H", sat_inv[c]) for c in s)

print("=== Gouma-Den / Fusion search in BOOT.BIN ===")
for term in ["業魔殿", "二身合体", "三身合体", "通常合体", "悪魔全書", "全書", "登録", "閲覧", "魔晶変化", "造魔", "合体", "召喚", "呼び出", "仲魔に", "やめる"]:
    hits = []
    for lbl, fn in [("jis_LE", enc_jis_le), ("sat_LE", enc_sat_le)]:
        try:
            pat = fn(term)
        except KeyError:
            continue
        pos = 0x0EC000
        while len(hits) < 6:
            idx = boot.find(pat, pos)
            if idx == -1:
                break
            hits.append(f"{lbl}@0x{idx:06X}")
            pos = idx + 2
    if hits:
        print(f"  {term:8s}: {', '.join(hits)}")

# 2. Dump jis_LE strings in 0x1C1500..0x1C2200
print("\n=== BOOT.BIN Gouma-Den/Fusion jis_LE (0x1C1500..0x1C2200) ===")
cur = []
cs = 0x1C1500
for i in range(0x1C1500, 0x1C2200, 2):
    w = struct.unpack_from("<H", boot, i)[0]
    if w in (0x0000, 0x8000):
        if cur:
            s = "".join(cur).strip()
            if len(s) >= 2:
                print(f"  0x{cs:06X}: {s!r} (w={len(cur)})")
            cur = []
        cs = i + 2
    elif w in bp.JIS_TO_CHAR:
        if not cur: cs = i
        cur.append(bp.JIS_TO_CHAR[w])
    else:
        if cur:
            s = "".join(cur).strip()
            if len(s) >= 2:
                print(f"  0x{cs:06X}: {s!r} (w={len(cur)})")
            cur = []
        cs = i + 2
