import os
import sys
import csv
import json
import glob
import struct
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_psp as bp

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
SAT = bp.DEFAULT_SATURN_TR
SAT_ROOT = os.path.dirname(SAT)
sat_tbl = bp.load_sat_tbl(SAT)

def nl(s):
    return unicodedata.normalize("NFKC", s).replace("−", "-").replace("　", " ").replace(" ", "").replace("。", "").strip()

# Load ALL Saturn translation pairs (JSON + embedded.csv + database.csv)
pairs = {}
for p in sorted(glob.glob(os.path.join(SAT, "*.json"))):
    d = json.load(open(p, encoding="utf-8"))
    for k, v in d.items():
        if v and any("\u3040" <= c <= "\u9fff" for c in k):
            pairs.setdefault(k.strip(), v.strip())

emb_csv = os.path.join(SAT_ROOT, "csv", "embedded.csv")
if os.path.exists(emb_csv):
    with open(emb_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            jp = r.get("japanese", "").strip()
            en = r.get("english", "").strip()
            if jp and en and any("\u3040" <= c <= "\u9fff" for c in jp):
                pairs.setdefault(jp, en)

# Add core menu/race/resist/shop/item/magic short strings
core_extra = {
    "装備していません": "None",
    "装備しない": "Unequip",
    "おすすめ装備": "Auto",
    "オートマッピング": "Automap",
    "戦闘中メッセージ": "Battle msg",
    "画面サイズ": "Screen",
    "フレーム": "Frame",
    "北が上": "North",
    "正面が上": "Front",
    "速い": "Fast",
    "普通": "Mid",
    "遅い": "Slow",
    "セーブデータ削除": "Delete",
    "メニューへ": "Menu",
    "STARTボタン": "START",
    "Lボタン": "L btn",
    "Rボタン": "R btn",
    "オートリカバーON": "AutoHeal ON",
    "効果がなかった": "No effect",
    "アイテムがいっぱいだ": "Items full",
    "すでにしらべている": "Already checked",
    "めぼしい物は無かった": "Nothing useful",
    "何も見つからなかった": "Nothing found",
    "悪魔に不意をつかれた": "Ambushed!",
    "悪魔に後ろをとられた": "Back attack!",
    "先制攻撃のチャンス": "Preemptive!",
    "＞誰かいる。話しかけますか？": ">Talk to them?",
    "を手に入れた": "obtained",
    "がいっぱいだ": "is full",
    "を見つけた": "found",
    "もどる": "Back",
    "ステータス": "Status",
    "物理に強い": "Res Phys",
    "物理に弱い": "Wk Phys",
    "物理反射": "Rpl Phys",
    "物理無効": "Nul Phys",
    "物理吸収": "Drn Phys",
    "魔法に強い": "Res Mag",
    "魔法に弱い": "Wk Mag",
    "魔法反射": "Rpl Mag",
    "魔法無効": "Nul Mag",
    "魔法吸収": "Drn Mag",
    "全攻撃に強": "Res All",
    "火炎に強い": "Res Fire",
    "火炎に弱い": "Wk Fire",
    "火炎反射": "Rpl Fire",
    "火炎無効": "Nul Fire",
    "火炎吸収": "Drn Fire",
    "氷結に強い": "Res Ice",
    "氷結に弱い": "Wk Ice",
    "氷結反射": "Rpl Ice",
    "氷結無効": "Nul Ice",
    "氷結吸収": "Drn Ice",
    "電撃に強い": "Res Elec",
    "電撃に弱い": "Wk Elec",
    "電撃反射": "Rpl Elec",
    "電撃無効": "Nul Elec",
    "電撃吸収": "Drn Elec",
    "衝撃に強い": "Res Frc",
    "衝撃に弱い": "Wk Frc",
    "衝撃反射": "Rpl Frc",
    "衝撃無効": "Nul Frc",
    "衝撃吸収": "Drn Frc",
    "念動に強い": "Res Psy",
    "念動に弱い": "Wk Psy",
    "念動反射": "Rpl Psy",
    "念動無効": "Nul Psy",
    "念動吸収": "Drn Psy",
    "破魔に弱い": "Wk Exp",
    "破魔に強い": "Res Exp",
    "破魔反射": "Rpl Exp",
    "破魔無効": "Nul Exp",
    "呪殺に強い": "Res Dth",
    "呪殺に弱い": "Wk Dth",
    "呪殺反射": "Rpl Dth",
    "呪殺無効": "Nul Dth",
    "呪殺吸収": "Drn Dth",
    "破・呪無効": "Nul E/D",
    "特技反射": "Rpl Tec",
    "突撃に弱い": "Wk Chg",
    "技に弱い": "Wk Skl",
    "ガンに弱い": "Wk Gun",
    "剣技に弱い": "Wk Swd",
    "物理攻撃に弱": "Wk Phys",
    "魔法を反射": "Rpl Mag",
    "火炎を反射": "Rpl Fire",
    "火炎に弱": "Wk Fire",
    "物理に強": "Res Phys",
    "この合体で造れる悪魔はないぞ": "No fusion result",
    "何をするんだ？": "What now?",
    "これが造り方だ": "Fusion recipe",
    "アイテムがいっぱいだな": "Items are full",
    "ＭＡＧをもらい受けるが": "This costs MAG.",
    "よいか？": "OK?",
    "を召喚した。": "summoned.",
    "ＭＡＧ必要だが………": "MAG needed...",
    "持ち合わせが足りぬようだな。": "Not enough MAG.",
    "既に仲魔が一杯のようだな。": "Allies are full.",
    "既に同じ悪魔を連れているようだな……": "Already have one.",
}
for k, v in core_extra.items():
    pairs[k] = v

DATA_START = 0x0EC000

def patch_boot_bytes(boot_bytes, saturn_dir=None, verbose=False):
    """Patch embedded sat_LE and jis_LE Japanese strings in BOOT.BIN in-place.

    Never shifts pointers or changes executable length. Only patches matches
    strictly inside the existing slot (including trailing 0x0000 space padding).
    """
    if saturn_dir is None:
        saturn_dir = bp.DEFAULT_SATURN_TR
    sat_root = os.path.dirname(saturn_dir)
    sat_tbl_local = bp.load_sat_tbl(saturn_dir)

    p_map = {}
    for p in sorted(glob.glob(os.path.join(saturn_dir, "*.json"))):
        d = json.load(open(p, encoding="utf-8"))
        for k, v in d.items():
            if v and any("\u3040" <= c <= "\u9fff" for c in k):
                p_map.setdefault(k.strip(), v.strip())

    emb_csv_p = os.path.join(sat_root, "csv", "embedded.csv")
    if os.path.exists(emb_csv_p):
        with open(emb_csv_p, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                jp = r.get("japanese", "").strip()
                en = r.get("english", "").strip()
                if jp and en and any("\u3040" <= c <= "\u9fff" for c in jp):
                    p_map.setdefault(jp, en)

    for k, v in core_extra.items():
        p_map[k] = v

    out = bytearray(boot_bytes)
    s_inv = {}
    for k, v in sat_tbl_local.items():
        if len(v) == 1 and v not in s_inv:
            s_inv[v] = k

    def _enc_sat_le(s):
        return b"".join(struct.pack("<H", s_inv[c]) for c in s)

    def _enc_jis_le(s):
        return b"".join(struct.pack("<H", bp.CHAR_TO_JIS[c]) for c in s)

    def _enc_sat_en(en, n):
        ws = [bp.encode_sat_char(ch) for ch in en][:n]
        ws.extend([0x0000] * (n - len(ws)))
        return struct.pack(f"<{n}H", *ws)

    def _enc_jis_en(en, n):
        ws = [bp.encode_char(ch) for ch in en][:n]
        ws.extend([0x0000] * (n - len(ws)))
        return struct.pack(f"<{n}H", *ws)

    # Track occupied byte ranges so shorter substrings never overwrite patched slots
    used = bytearray(len(out))
    s_hits = j_hits = 0

    for jp in sorted(p_map.keys(), key=len, reverse=True):
        if len(jp) < 2 or not any("\u3040" <= c <= "\u9fff" for c in jp):
            continue
        en = p_map[jp]
        # Skip multi-line / tagged sentences inside raw BOOT.BIN tables
        if "[" in en or len(en) > 40:
            continue
        for mode, enc_fn, en_fn in [
            ("sat_LE", _enc_sat_le, _enc_sat_en),
            ("jis_LE", _enc_jis_le, _enc_jis_en),
        ]:
            try:
                pat = enc_fn(jp)
            except KeyError:
                continue
            if len(pat) < 4:
                continue
            pos = DATA_START
            while True:
                idx = out.find(pat, pos)
                if idx == -1:
                    break
                pos = idx + 2
                # Require 2-byte alignment
                if idx & 1:
                    continue
                end = idx + len(pat)
                if any(used[idx:end]):
                    continue
                pad_end = end
                while pad_end + 1 < len(out) and struct.unpack_from("<H", out, pad_end)[0] == 0x0000 and not used[pad_end]:
                    pad_end += 2
                avail_words = (pad_end - idx) // 2
                if len(en) <= avail_words:
                    out[idx : idx + avail_words * 2] = en_fn(en, avail_words)
                    for b_i in range(idx, idx + avail_words * 2):
                        used[b_i] = 1
                    if mode == "sat_LE":
                        s_hits += 1
                    else:
                        j_hits += 1
                    if verbose and (s_hits + j_hits) <= 25:
                        print(f"  [{mode} @0x{idx:06X}] {jp!r} -> {en!r} (slot={avail_words})")

    # Direct fixed-slot shop/MAG/clinic/bar button labels (0x20-byte slots, sat_LE with 0x8000 end)
    # Verified directly from BOOT.BIN 0x1C36FC..0x1C3D3C
    shop_button_patches = {
        0x1C36FC: "Buy",
        0x1C371C: "Sell",
        0x1C373C: "Equip",
        0x1C375C: "Exit",
        0x1C37FC: "Buy MAG",
        0x1C381C: "Sell MAG",
        0x1C383C: "Exit",
        0x1C391C: "Heal",
        0x1C393C: "Cure",
        0x1C395C: "Revive",
        0x1C397C: "Status",
        0x1C399C: "Exit",
        0x1C39BC: "Heal",
        0x1C39DC: "Cure",
        0x1C39FC: "Revive",
        0x1C3A1C: "Status",
        0x1C3C5C: "Cure",
        0x1C3C7C: "Uncurse",
        0x1C3C9C: "Rest",
        0x1C3CBC: "Drink",
        0x1C3CDC: "Talk",
        0x1C3CFC: "Status",
        0x1C3D1C: "Exit",
    }
    for off, label in shop_button_patches.items():
        if off + 0x20 <= len(out):
            ws = [bp.encode_sat_char(ch) for ch in label][:15]
            ws.append(0x8000)
            ws.extend([0x0000] * (16 - len(ws)))
            out[off : off + 0x20] = struct.pack("<16H", *ws)
            s_hits += 1

    # Direct fixed-slot shop/clinic/bar descriptions (0x20-byte slots, jis_LE with 0x8000 end)
    shop_desc_patches = {
        0x1C377C: "Buy items",
        0x1C379C: "Sell items",
        0x1C37BC: "Equip gear",
        0x1C37DC: "Leave shop",
        0x1C385C: "Buy MAG",
        0x1C387C: "Sell MAG",
        0x1C389C: "Leave shop",
        0x1C38BC: "Buy MAG",
        0x1C38EC: "Sell MAG",
        0x1C3A5C: "Heal all (no curse)",
        0x1C3A7C: "Restore HP & MP",
        0x1C3A9C: "Cure ailments",
        0x1C3ABC: "View status",
        0x1C3ADC: "Leave",
        0x1C3AFC: "Heal all (no curse)",
        0x1C3B1C: "Restore HP & MP",
        0x1C3B3C: "Cure ailments",
        0x1C3B5C: "View status",
        0x1C3B7C: "Leave",
        0x1C3B9C: "Cure ailments",
        0x1C3BDC: "Lift curse on gear",
        0x1C3C1C: "Revive ally",
        0x1C3D3C: "Order a drink",
        0x1C3D5C: "Talk to patrons",
        0x1C3D7C: "View status",
        0x1C3D9C: "Leave",
        0x1C3DBC: "View whose status?",
        0x1C3DD8: "Equip who?",
    }
    for off, label in shop_desc_patches.items():
        if off + 0x20 <= len(out):
            max_chars = 15
            # Check slot size (0x1C3BDC is 0x40 bytes, 0x1C3DBC is 0x1C bytes)
            if off == 0x1C3BDC:
                max_chars = 31
            elif off == 0x1C3DBC:
                max_chars = 13
            ws = [bp.encode_char(ch) for ch in label][:max_chars]
            ws.append(0x8000)
            slot_w = max_chars + 1
            ws.extend([0x0000] * (slot_w - len(ws)))
            out[off : off + slot_w * 2] = struct.pack(f"<{slot_w}H", *ws)
            j_hits += 1

    # Gouma-Den / Fusion / Compendium button labels (sat_LE with 0x8000 end)
    goumaden_button_patches = {
        0x1C1D04: ("Default", 16),
        0x1C1D24: ("By LAW", 16),
        0x1C1D44: ("By CHAOS", 16),
        0x1C1D64: ("Lv High", 16),
        0x1C1D84: ("Lv Low", 16),
        0x1C1DA4: ("By Race", 16),
        0x1C1DC4: ("Reg.", 6),
        0x1C1EF0: ("Saved Data", 16),
        0x1C1F10: ("Current Stats", 16),
        0x1C1F30: ("Register", 16),
    }
    for off, (label, slot_w) in goumaden_button_patches.items():
        if off + slot_w * 2 <= len(out):
            ws = [bp.encode_sat_char(ch) for ch in label][: slot_w - 1]
            ws.append(0x8000)
            ws.extend([0x0000] * (slot_w - len(ws)))
            out[off : off + slot_w * 2] = struct.pack(f"<{slot_w}H", *ws)
            s_hits += 1

    # Gouma-Den / Fusion / Compendium / Equip stat labels (jis_LE with exact slot lengths)
    goumaden_jis_patches = {
        0x1C13D8: ("1st demon?", 11),
        0x1C13F0: ("2nd demon?", 10),
        0x1C1404: ("3rd demon?", 9),
        0x1C1418: ("1st sword?", 11),
        0x1C1430: ("2nd sword?", 6),
        0x1C143C: ("Sword?", 7),
        0x1C144C: ("Demon?", 9),
        0x1C1460: ("1st demon?", 12),
        0x1C1478: ("2nd demon?", 13),
        0x1C1494: ("Offer Dolly Kadmon", 14),
        0x1C14B0: ("Fuse them?", 11),
        0x1C14C8: ("Not enough demons", 15),
        0x1C14E8: ("Not enough swords", 14),
        0x1C1504: ("Which demon?", 14),
        0x1C1520: ("Start change?", 11),
        0x1C1538: ("Which recipe?", 15),
        0x1C1558: ("No fusion result", 15),
        0x1C1578: ("What now?", 8),
        0x1C1588: ("Recipe:", 8),
        0x1C1598: ("Items full", 12),
        0x1C15B2: ("Costs MAG.", 12),
        0x1C15CA: ("OK?", 5),
        0x1C15D6: ("summoned.", 7),
        0x1C15E6: ("MAG needed", 11),
        0x1C15FC: ("Not enough MAG", 15),
        0x1C161C: ("Allies full.", 14),
        0x1C1638: ("Already have one.", 19),
        0x1C1660: ("Level too low.", 16),
        0x1C1978: ("Type:", 4),
        0x1C1980: ("Sex:", 4),
        0x1C1988: ("Elem:", 4),
        0x1C1990: ("Atk", 4),
        0x1C199C: ("Hit", 3),
        0x1C19A8: ("Def", 4),
        0x1C19B4: ("Evd", 3),
        0x1C19C0: ("Eff.", 5),
        0x1C19CC: ("Wpn", 3),
        0x1C19D4: ("Arm", 3),
        0x1C19DC: ("Both", 5),
        0x1C19E8: ("M", 4),
        0x1C19F0: ("F", 4),
        0x1C1A04: ("Norm", 5),
        0x1C1A10: ("Fire", 4),
        0x1C1A1C: ("Ice", 4),
        0x1C1A28: ("Elec", 4),
        0x1C1A34: ("Frc", 4),
        0x1C1A40: ("Psy", 4),
        0x1C1A4C: ("Mind", 4),
        0x1C1A58: ("Phys", 4),
        0x1C1A64: ("E/Fr", 6),
        0x1C1A70: ("F/Ic", 6),
        0x1C1A7C: ("Swd", 4),
        0x1C1A88: ("Gun", 4),
        0x1C1A94: ("RpM", 4),
        0x1C1AA0: ("RpP", 4),
        0x1C1AAC: ("RpMag", 6),
        0x1C1AB8: ("DrF", 3),
        0x1C1AC4: ("DrI", 3),
        0x1C1AD0: ("DrE", 3),
        0x1C1ADC: ("Lgt", 4),
        0x1C1AE8: ("Drk", 4),
        0x1C1AF4: ("All", 4),
        0x1C1C00: ("View whose status?", 14),
        0x1C1C1C: ("Normal 2-Fusion", 16),
        0x1C1C3C: ("Normal 3-Fusion", 16),
        0x1C1C5C: ("Dark 2-Fusion", 16),
        0x1C1C7C: ("Dark 3-Fusion", 16),
        0x1C1DDC: ("None to register.", 17),
        0x1C1E00: ("Differs from log:", 13),
        0x1C1E1A: ("These demons.", 9),
        0x1C1E2C: ("Register?", 10),
        0x1C1E40: ("All", 5),
        0x1C1E4C: ("Register all?", 13),
        0x1C1E68: ("All saved.", 10),
        0x1C1E7C: ("Entry exists;", 18),
        0x1C1EA0: ("Overwrite?", 11),
        0x1C1EB8: ("Data saved.", 13),
        0x1C1ED4: ("Gray", 3),
        0x1C1EDC: ("...Stat drop", 9),
        0x1C3DF4: ("Who orders?", 10),
        0x1C3E08: ("Talk to who?", 9),
        0x1C3E1C: ("No items", 11),
        0x1C3E34: ("Select target", 12),
        0x1C3E4C: ("All members", 7),
    }
    for off, (label, slot_w) in goumaden_jis_patches.items():
        if off + slot_w * 2 <= len(out):
            ws = [bp.encode_char(ch) for ch in label][: slot_w - 1]
            ws.append(0x8000)
            ws.extend([0x0000] * (slot_w - len(ws)))
            out[off : off + slot_w * 2] = struct.pack(f"<{slot_w}H", *ws)
            j_hits += 1

    # Short race table in BOOT.BIN (0x1C11D8..0x1C13A0, 4-word jis_LE slots)
    short_races_jp = {
        "造魔": "Gol",
        "魔人": "Fnd",
        "令嬢": "Ldy",
        "物質": "Mat",
        "幽鬼": "Ght",
        "外道": "Fol",
        "悪霊": "Wrt",
        "鬼女": "Fem",
        "邪鬼": "Jak",
        "怨霊": "Spc",
        "堕天使": "Fln",
        "英雄": "Hro",
        "魔王": "Tyr",
        "破壊神": "Fry",
        "魔神": "Dty",
        "勇者": "Chm",
    }
    for off in range(0x1C11D8, 0x1C13A0, 8):
        ws = struct.unpack_from("<4H", out, off)
        jp = "".join(bp.JIS_TO_CHAR.get(w, "") for w in ws if w not in (0, 0x8000))
        if jp in short_races_jp:
            en = short_races_jp[jp]
            ews = [bp.encode_char(ch) for ch in en][:3] + [0x8000]
            ews.extend([0x0000] * (4 - len(ews)))
            out[off : off + 8] = struct.pack("<4H", *ews)
            j_hits += 1

    # Patch all 27 verified X-cursor advance instructions (addiu rX, rX, 16 -> 10)
    # right after jal draw_glyph_2 (0x0C003266) so Latin letters sit cleanly together.
    x_adv_addrs = [
        0x02DB5C, 0x030644, 0x03078C, 0x030C74, 0x030DCC, 0x032B48,
        0x03969C, 0x039B1C, 0x03A0A8, 0x03A574, 0x03D770, 0x03D7F0,
        0x03D878, 0x03E4D8, 0x03E5DC, 0x03EC30, 0x03ED50, 0x03EE38,
        0x03EF14, 0x040B2C, 0x043CD0, 0x043DE0, 0x048D4C, 0x048DE8,
        0x08621C, 0x096A74, 0x096B6C,
    ]
    x_adv_patched = 0
    for addr in x_adv_addrs:
        if addr + 4 <= len(out):
            w = struct.unpack_from("<I", out, addr)[0]
            op = w >> 26
            rs = (w >> 21) & 31
            rt = (w >> 16) & 31
            imm = w & 0xFFFF
            if op == 9 and rs == rt and rs not in (0, 29) and imm == 16:
                struct.pack_into("<I", out, addr, (w & 0xFFFF0000) | 10)
                x_adv_patched += 1
    if verbose:
        print(f"  [MIPS] patched {x_adv_patched}/{len(x_adv_addrs)} X-advance (16px -> 10px)")

    from menu_layout import patch_dialogue_spacing, patch_fusion_labels
    from city_map import patch_map
    patch_dialogue_spacing(out)
    patch_map(out)
    s_hits += patch_fusion_labels(out)
    return bytes(out), s_hits, j_hits


if __name__ == "__main__":
    raw = open(os.path.join(EXT, "BOOT.BIN"), "rb").read()
    _, sh, jh = patch_boot_bytes(raw, verbose=True)
    print(f"BOOT.BIN in-place patch: sat_LE={sh}  jis_LE={jh}  total={sh+jh}")
