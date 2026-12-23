"""Build an English-patched Shin Megami Tensei: Devil Summoner (PSP) ISO.

Uses:
  - Clean Japanese PSP ISO (Japan Asia, SHA-1 f5f129abbe3a44aadd07ea548314e9d51fc25ab3)
  - Saturn English translations from devil-summoner-en/translations/*.json
  - PSP-exclusive additions from translations/psp_extra_eve.json

Encodes English text using standard JIS X 0208 linear indices (w = (ku-1)*94 + (ten-1))
so no BOOT.BIN executable patching is required for the initial playable build.
"""
import argparse
import csv
import glob
import json
import os
import re
import struct
import shutil
import sys
import unicodedata

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
DEFAULT_SATURN_TR = os.path.join(REPO_ROOT, "devil-summoner-en", "translations")
DEFAULT_PSP_TR = os.path.join(REPO_ROOT, "translations", "psp_extra_eve.json")

# Build JIS X 0208 <-> Unicode tables
JIS_TO_CHAR = {}
CHAR_TO_JIS = {}
for ku in range(1, 95):
    for ten in range(1, 95):
        w = (ku - 1) * 94 + (ten - 1)
        try:
            ch = bytes([0xA0 + ku, 0xA0 + ten]).decode("euc_jp")
            JIS_TO_CHAR[w] = ch
            if ch not in CHAR_TO_JIS:
                CHAR_TO_JIS[ch] = w
        except UnicodeDecodeError:
            pass

# Map ASCII 0x20..0x7E -> JIS X 0208 fullwidth equivalents
ASCII_TO_FW = {" ": "\u3000"}
for c in range(0x21, 0x7F):
    ch = chr(c)
    fw = chr(c + 0xFEE0)
    if fw in CHAR_TO_JIS:
        ASCII_TO_FW[ch] = fw
# Special punctuation fallbacks
ASCII_TO_FW.update({
    "-": "−" if "−" in CHAR_TO_JIS else "ー",
    "'": "’" if "’" in CHAR_TO_JIS else "′",
    '"': "”" if "”" in CHAR_TO_JIS else "″",
    "~": "〜" if "〜" in CHAR_TO_JIS else "～",
    "`": "‘" if "‘" in CHAR_TO_JIS else "′",
})

TAG_RE = re.compile(r"(\[[^\]]+\])")
TAG_TO_WORD = {
    "[END]": 0x8000,
    "[NL]": 0x8001,
    "[CLR]": 0x8002,
    "[WAIT]": 0x8003,
}


def decode_jis_linear(blob, start):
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
            out.append(JIS_TO_CHAR.get(w, f"<{w:04X}>"))
    return "".join(out)


def encode_char(ch):
    if ch in ASCII_TO_FW:
        return CHAR_TO_JIS[ASCII_TO_FW[ch]]
    if ch in CHAR_TO_JIS:
        return CHAR_TO_JIS[ch]
    # Fallback ASCII fullwidth or space
    return CHAR_TO_JIS["\u3000"]


PLACEHOLDER_WIDTH = {
    "[8006]": 6, "[8007]": 6, "[8010]": 6, "[8012]": 6, "[8014]": 6,
    "[8016]": 6, "[8017]": 6, "[8018]": 6, "[8019]": 6, "[801B]": 5,
    "[801C]": 5, "[801F]": 5, "[8022]": 4, "[NAME]": 6, "[8023]": 0,
}


def wrap_page(text, max_cols=20):
    """Wrap a single dialogue page into lines strictly <= max_cols wide.

    Returns a list of line strings (no [NL]).
    """
    tokens = TAG_RE.split(text)
    lines = []
    cur = ""
    cur_len = 0

    def push_line():
        nonlocal cur, cur_len
        lines.append(cur.rstrip(" "))
        cur = ""
        cur_len = 0

    for tok in tokens:
        if not tok:
            continue
        if tok == "[NL]":
            push_line()
            continue
        if tok.startswith("[") and tok.endswith("]"):
            vis = PLACEHOLDER_WIDTH.get(tok, 0)
            if vis and cur_len + vis > max_cols and cur:
                push_line()
            cur += tok
            cur_len += vis
            continue
        parts = re.split(r"( +)", tok)
        for p in parts:
            if not p:
                continue
            if p.startswith(" "):
                if cur_len > 0 and cur_len + len(p) <= max_cols:
                    cur += p
                    cur_len += len(p)
                continue
            # Hard-split any word longer than max_cols so it can never overflow
            rem = p
            while len(rem) > max_cols:
                if cur_len > 0:
                    push_line()
                chunk = rem[:max_cols]
                rem = rem[max_cols:]
                cur = chunk
                cur_len = len(chunk)
                push_line()
            if not rem:
                continue
            plen = len(rem)
            if cur_len == 0:
                cur += rem
                cur_len += plen
            elif cur_len + plen <= max_cols:
                cur += rem
                cur_len += plen
            else:
                push_line()
                cur += rem
                cur_len += plen
    if cur or not lines:
        lines.append(cur.rstrip(" "))
    return lines


def wrap_message(text, max_cols=20, max_lines=3, page_break="[WAIT][CLR]"):
    """Wrap each page to max_cols and auto-split pages exceeding max_lines."""
    parts = re.split(r"(\[CLR\]|\[WAIT\])", text)
    out = []
    for p in parts:
        if p in ("[CLR]", "[WAIT]", ""):
            out.append(p)
            continue
        lines = wrap_page(p, max_cols=max_cols)
        if len(lines) <= max_lines:
            out.append("[NL]".join(lines))
        else:
            chunks = [
                "[NL]".join(lines[i : i + max_lines])
                for i in range(0, len(lines), max_lines)
            ]
            out.append(page_break.join(chunks))
    # Avoid duplicated [WAIT][CLR][WAIT][CLR] or [WAIT][WAIT]
    joined = "".join(out)
    joined = joined.replace("[WAIT][CLR][WAIT]", "[WAIT][CLR]")
    joined = joined.replace("[WAIT][WAIT]", "[WAIT]")
    joined = joined.replace("[CLR][CLR]", "[CLR]")
    return joined


def encode_message(text):
    """Encode a tagged string into big-endian u16 JIS linear words ending with 0x8000."""
    words = []
    for tok in TAG_RE.split(text):
        if not tok:
            continue
        if tok in TAG_TO_WORD:
            words.append(TAG_TO_WORD[tok])
        elif tok == "[NAME]":
            words.append(0x8023)
        elif re.fullmatch(r"\[[0-9A-Fa-f]{4}\]", tok):
            words.append(int(tok[1:-1], 16))
        elif re.fullmatch(r"<[0-9A-Fa-f]{4}>", tok):
            words.append(int(tok[1:-1], 16))
        else:
            for ch in tok:
                words.append(encode_char(ch))
    words.append(0x8000)
    return struct.pack(f">{len(words)}H", *words)


def norm_strict(s):
    return unicodedata.normalize("NFKC", s).replace("−", "-").replace("　", " ").replace("[8023]", "[NAME]").strip()


def norm_loose(s):
    return norm_strict(s).replace("[NL]", "").replace(" ", "").replace("。", "")


def load_translations(saturn_dir, psp_extra_path):
    exact = {}
    loose = {}
    for p in sorted(glob.glob(os.path.join(saturn_dir, "*.json"))):
        # Skip name/race/resist-only files when matching EVE sentences? No, keep all non-empty
        data = json.load(open(p, encoding="utf-8"))
        for k, v in data.items():
            if not v:
                continue
            exact.setdefault(norm_strict(k), v)
            loose.setdefault(norm_loose(k), v)
    if os.path.exists(psp_extra_path):
        extra = json.load(open(psp_extra_path, encoding="utf-8"))
        for k, v in extra.items():
            if not v:
                continue
            exact[norm_strict(k)] = v
            loose[norm_loose(k)] = v
    return exact, loose


def unpack_pack(data):
    count = struct.unpack_from("<I", data, 0)[0]
    sizes = struct.unpack_from(f"<{count}I", data, 4)
    off = (4 + count * 4 + 0xF) & ~0xF
    entries = []
    for s in sizes:
        entries.append(bytearray(data[off : off + s]))
        off = (off + s + 0xF) & ~0xF
    return entries


def repack_pack(entries):
    count = len(entries)
    hdr = bytearray(struct.pack("<I", count))
    for e in entries:
        hdr.extend(struct.pack("<I", len(e)))
    while len(hdr) & 0xF:
        hdr.append(0)
    out = bytearray(hdr)
    for e in entries:
        out.extend(e)
        while len(out) & 0xF:
            out.append(0)
    return bytes(out)


def rebuild_eve(blob, exact, loose, max_cols=20):
    """Rebuild a single .EVE file, keeping its 0x0000..0x47FF script bytecode untouched."""
    ptrs = []
    for p in range(0x4800, 0x5000, 2):
        val = struct.unpack_from(">H", blob, p)[0]
        if val == 0xFFFF:
            break
        ptrs.append(val)

    # Map original word offset -> new word offset (preserving shared pointers)
    orig_to_new = {}
    msg_buf = bytearray()
    n_tr = 0
    n_orig = 0

    for p in ptrs:
        if p in orig_to_new:
            continue
        orig_to_new[p] = len(msg_buf) // 2
        jp = decode_jis_linear(blob, 0x5000 + p * 2)
        ns = norm_strict(jp)
        nl = norm_loose(jp)
        en = exact.get(ns) or loose.get(nl)
        if en:
            wrapped = wrap_message(en, max_cols=max_cols)
            encoded = encode_message(wrapped)
            n_tr += 1
        else:
            # Copy original bytes through 0x8000 verbatim
            i = 0x5000 + p * 2
            end = i
            while end + 1 < len(blob):
                w = struct.unpack_from(">H", blob, end)[0]
                end += 2
                if w == 0x8000:
                    break
            encoded = bytes(blob[i:end])
            n_orig += 1
        msg_buf.extend(encoded)

    # Check word-offset limit (u16 max 0xFFFF words = 131,070 bytes)
    new_size = 0x5000 + len(msg_buf)
    # Pad to 0x10 boundary
    padded_len = (new_size + 0xF) & ~0xF
    out = bytearray(blob[:0x5000])
    for idx, p in enumerate(ptrs):
        struct.pack_into(">H", out, 0x4800 + idx * 2, orig_to_new[p])
    out.extend(msg_buf)
    out.extend(b"\x00" * (padded_len - len(out)))
    return out, n_tr, n_orig, new_size


def load_sat_tbl(saturn_dir):
    sat_tbl_path = os.path.join(os.path.dirname(saturn_dir), "table", "font16.tbl")
    sat_tbl = {}
    if os.path.exists(sat_tbl_path):
        for line in open(sat_tbl_path, encoding="utf-8"):
            if "=" in line:
                k, v = line.rstrip("\r\n").split("=", 1)
                sat_tbl[int(k, 16)] = v
    return sat_tbl


def dec_sat(blob, sat_tbl, start=0, max_bytes=None):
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


def encode_sat_char(ch):
    if ch == " " or ch == "\u3000":
        return 0x0000
    if "0" <= ch <= "9":
        return 0x0001 + (ord(ch) - ord("0"))
    if "A" <= ch <= "Z":
        return 0x000B + (ord(ch) - ord("A"))
    if "a" <= ch <= "z":
        return 0x0025 + (ord(ch) - ord("a"))
    punct = {
        "-": 0x010D, "−": 0x010D, "–": 0x010D, "—": 0x010D,
        "+": 0x010C, "＋": 0x010C, "=": 0x0107, "＝": 0x0107,
        "%": 0x0108, "％": 0x0108, "|": 0x0109, "｜": 0x0109,
        "×": 0x010E, "÷": 0x010F, "…": 0x0100,
        "・": 0x00AE, ":": 0x00AF, ";": 0x00AF, ".": 0x00B0, "‘": 0x00B1,
        "'": 0x00B2, "’": 0x00B2, '"': 0x00B2, "!": 0x00B3,
        "?": 0x00B4, "$": 0x00B6, "&": 0x00B7, "♂": 0x00B8,
        "♀": 0x00B9, "#": 0x00BA, "↑": 0x00BC, "→": 0x00BD,
        "↓": 0x00BE, "←": 0x00BF, "￥": 0x00C0, ">": 0x00C5,
        "/": 0x00C6, ",": 0x00C7, "~": 0x00C8, "〜": 0x00C8,
        "<": 0x00C9, "(": 0x00CA, ")": 0x00CB,
    }
    return punct.get(ch, 0x0000)


def encode_sat_words(text, max_words=None):
    words = []
    for tok in TAG_RE.split(text):
        if not tok:
            continue
        if tok in TAG_TO_WORD:
            words.append(TAG_TO_WORD[tok])
        elif tok == "[NAME]":
            words.append(0x8023)
        elif re.fullmatch(r"\[[0-9A-Fa-f]{4}\]", tok):
            words.append(int(tok[1:-1], 16))
        else:
            for ch in tok:
                words.append(encode_sat_char(ch))
    if max_words is not None and len(words) > max_words - 1:
        words = words[: max_words - 1]
    words.append(0x8000)
    return struct.pack(f">{len(words)}H", *words)


def compact_desc(text, max_len=41):
    """Compact item/spell descriptions so they fit cleanly in fixed 84-byte (41-word) records."""
    s = text.replace("1 hits", "1 hit")
    if len(s.replace("[NL]", "X")) <= max_len:
        return s
    repls = [
        ("Attack spell ", "Atk "),
        ("Healing spell ", "Heal "),
        ("Support spell ", "Supp "),
        ("Curse spell ", "Curse "),
        ("Ailment spell ", "Ailm "),
        ("Recovery spell ", "Heal "),
        ("Special spell ", "Spec "),
        (" damage to ", " dmg: "),
        ("one foe, multiple hits", "1 foe, multi"),
        ("one foe", "1 foe"),
        ("several foes", "multi foes"),
        ("one row", "1 row"),
        ("all foes", "all"),
        ("all allies", "party"),
        ("one ally", "1 ally"),
        ("Usable from back row", "Back row OK"),
        ("front/back ", "F/B "),
        ("front ", "F "),
        ("back ", "B "),
        ("Inflicts ", "+"),
        (" / ", "/"),
        (" hits", "x"),
        (" hit", "x"),
        ("Pow ", "Pw "),
        ("Atk ", "At "),
        ("Hit ", "Ht "),
        ("Def ", "Df "),
        ("Evd ", "Ev "),
        ("Mag ", "Mg "),
        (" with ", " w/"),
        (" and ", " & "),
        ("chance of ", ""),
        ("Restores ", "Heal "),
        ("Cures ", "Cure "),
        ("Revives ", "Rev "),
    ]
    for old, new in repls:
        if len(s.replace("[NL]", "X")) <= max_len:
            break
        s = s.replace(old, new)
    if len(s.replace("[NL]", "X")) > max_len:
        # Collapse spaces around slashes / colons
        s = s.replace(": ", ":").replace("  ", " ")
    return s


def encode_sat_fixed(text, rec_size):
    max_words = rec_size // 2
    enc = encode_sat_words(text, max_words=max_words)
    if len(enc) < rec_size:
        enc += b"\x00" * (rec_size - len(enc))
    return enc[:rec_size]


def rebuild_mdt(blob, exact, loose, sat_tbl, max_cols=20, max_lines=2, max_bytes=None):
    """Rebuild a u16-pointer MDT table (0x400 header + sat_tbl strings) with strict wrapping.

    If max_bytes is given, trims any overflowed trailing entries' text only as a
    last resort so the parent pack (regdata.bin) fits 100% in-place at its original LBA.
    """
    ptrs = []
    for p in range(0, 0x400, 2):
        v = struct.unpack_from(">H", blob, p)[0]
        if v == 0xFFFF:
            break
        ptrs.append(v)
    orig_to_new = {}
    msg_buf = bytearray()
    hits = 0
    capped = 0
    for p in ptrs:
        if p in orig_to_new:
            continue
        orig_to_new[p] = len(msg_buf) // 2
        jp = dec_sat(blob, sat_tbl, 0x400 + p * 2)
        en = exact.get(norm_strict(jp)) or loose.get(norm_loose(jp))
        if en:
            has_8010 = en.endswith("[8010]")
            body = en[:-6] if has_8010 else en
            wrapped = wrap_message(
                body.strip(),
                max_cols=max_cols,
                max_lines=max_lines,
                page_break="[8010]" if has_8010 else "[CLR]",
            )
            if has_8010:
                wrapped += "[8010]"
            enc = encode_sat_words(wrapped)
            # If enforcing an in-place byte budget, keep only the first page/line
            if max_bytes is not None and 0x400 + len(msg_buf) + len(enc) > max_bytes:
                first_pg = re.split(r"\[CLR\]|\[WAIT\]|\[8010\]", wrapped)[0]
                if has_8010:
                    first_pg += "[8010]"
                enc = encode_sat_words(first_pg)
                capped += 1
            if max_bytes is not None and 0x400 + len(msg_buf) + len(enc) > max_bytes:
                # Minimal fallback: keep terminator only so pointer remains valid
                orig_to_new[p] = orig_to_new.get(ptrs[0], 0)
                capped += 1
                continue
            msg_buf.extend(enc)
            hits += 1
        else:
            start = 0x400 + p * 2
            end = start
            while end + 1 < len(blob):
                w = struct.unpack_from(">H", blob, end)[0]
                end += 2
                if w == 0x8000:
                    break
            msg_buf.extend(blob[start:end])
    out = bytearray(blob[:0x400])
    for i, p in enumerate(ptrs):
        struct.pack_into(">H", out, i * 2, orig_to_new[p])
    out.extend(msg_buf)
    if max_bytes is not None and len(out) < max_bytes:
        out.extend(b"\x00" * (max_bytes - len(out)))
    if len(out) & 1:
        out.append(0)
    return out, hits, len(set(ptrs))


def rebuild_regdata(data, saturn_dir, exact=None, loose=None):
    entries = unpack_pack(data)
    font_chars = entries[29].decode("utf-8")
    char_to_tile = {c: i for i, c in enumerate(font_chars)}
    sat_tbl = load_sat_tbl(saturn_dir)

    # Import Saturn's rule-based item/spell description translator
    sat_tools = os.path.join(os.path.dirname(saturn_dir), "tools")
    tr_desc_fn = None
    if os.path.isdir(sat_tools):
        if sat_tools not in sys.path:
            sys.path.insert(0, sat_tools)
        try:
            import tr_desc_rules
            tr_desc_fn = tr_desc_rules.translate
        except Exception:
            tr_desc_fn = None

    # Load Saturn database.csv for 1-to-1 index-matched ITEMNAME / MAGNAME names
    csv_db = os.path.join(os.path.dirname(saturn_dir), "csv", "database.csv")
    csv_rows = {}
    if os.path.exists(csv_db):
        with open(csv_db, encoding="utf-8") as cf:
            for r in csv.DictReader(cf):
                csv_rows.setdefault(r["file"], []).append(r)

    def encode_name_8bit(text):
        tiles = []
        for ch in text[:8]:
            fw = ASCII_TO_FW.get(ch, ch)
            t = char_to_tile.get(fw)
            if t is None or t > 255:
                t = 174 if ch in ("-", ".") else (178 if ch == "'" else 0)
            tiles.append(t)
        while len(tiles) < 8:
            tiles.append(0)
        return bytes(tiles)

    def encode_name_16bit(text):
        words = []
        for ch in text[:8]:
            fw = ASCII_TO_FW.get(ch, ch)
            words.append(char_to_tile.get(fw, 0))
        while len(words) < 8:
            words.append(0)
        return struct.pack(">8H", *words)

    # DVLNAME (reg[6]): 319 x 8 bytes
    dem_tr = json.load(open(os.path.join(saturn_dir, "names_demons.json"), encoding="utf-8"))
    dem_norm = {norm_loose(k): v for k, v in dem_tr.items()}
    dem_norm.update({
        norm_loose("ヘイムダル"): "Heimdall",
        norm_loose("カンセイテイクン"): "Guan Yu",
        norm_loose("ゴグマゴグ"): "Gogmagog",
        norm_loose("あかマント"): "AkaManto",
        norm_loose("ヨミクグツ"): "YomiKugt",
        norm_loose("ダビデ"): "David",
        norm_loose("エノク"): "Enoch",
        norm_loose("レヴィアサン"): "Leviathn",
        norm_loose("スコール"): "Squall",
    })
    dvl_hits = 0
    reg6 = bytearray(entries[6])
    for i in range(0, len(reg6), 8):
        jp = "".join(font_chars[b] for b in reg6[i : i + 8]).strip("　")
        en = dem_norm.get(norm_loose(jp))
        if en:
            reg6[i : i + 8] = encode_name_8bit(en)
            dvl_hits += 1
    entries[6] = reg6

    # CHARNAME (reg[7]): 6 x 8 bytes
    char_map = {
        "アトラス２００５": "ATLUS 05",
        "レイ・レイホゥ": "Rei",
        "キョウジ": "Kyoji",
        "たにがわたろう": "Taro",
        "たにがわじろう": "Jiro",
        "たにがわさぶろう": "Saburo",
    }
    reg7 = bytearray(entries[7])
    for i in range(0, len(reg7), 8):
        jp = "".join(font_chars[b] for b in reg7[i : i + 8]).strip("　")
        if jp in char_map:
            reg7[i : i + 8] = encode_name_8bit(char_map[jp])
    entries[7] = reg7

    # ITEMNAME (reg[4]): 287 x 0x68 bytes (names by CSV index/text + rule-translated descs preserving PSP stats!)
    item_tr = json.load(open(os.path.join(saturn_dir, "names_items.json"), encoding="utf-8"))
    item_norm = {norm_loose(k): v for k, v in item_tr.items()}
    it_csv = csv_rows.get("ITEMNAME.DAT", [])
    item_n_hits = 0
    item_d_hits = 0
    reg4 = bytearray(entries[4])
    for rec_idx in range(len(reg4) // 0x68):
        off = rec_idx * 0x68
        words = struct.unpack_from(">8H", reg4, off + 4)
        jp_name = "".join(sat_tbl.get(w, "") for w in words).strip(" 　")
        en_name = item_norm.get(norm_loose(jp_name))
        if not en_name and rec_idx * 2 < len(it_csv):
            en_name = it_csv[rec_idx * 2].get("english", "")
        if en_name:
            reg4[off + 4 : off + 20] = encode_name_16bit(en_name)
            item_n_hits += 1
        jp_desc = dec_sat(reg4, sat_tbl, off + 20, 84).strip()
        en_desc = None
        if jp_desc and tr_desc_fn:
            try:
                cand = tr_desc_fn(jp_desc)
                if cand and cand != jp_desc and not any("\u3040" <= c <= "\u9fff" for c in cand):
                    en_desc = cand
            except Exception:
                pass
        if not en_desc and rec_idx * 2 + 1 < len(it_csv):
            en_desc = it_csv[rec_idx * 2 + 1].get("english", "")
        if en_desc:
            en_desc = compact_desc(en_desc, max_len=(84 // 2) - 1)
            reg4[off + 20 : off + 0x68] = encode_sat_fixed(en_desc, 84)
            item_d_hits += 1
    entries[4] = reg4

    # MAGNAME (reg[5]): 255 x 0x68 bytes
    mag_tr = json.load(open(os.path.join(saturn_dir, "names_spells.json"), encoding="utf-8"))
    mag_norm = {norm_loose(k): v for k, v in mag_tr.items()}
    mg_csv = csv_rows.get("MAGNAME.DAT", [])
    mag_n_hits = 0
    mag_d_hits = 0
    reg5 = bytearray(entries[5])
    for rec_idx in range(len(reg5) // 0x68):
        off = rec_idx * 0x68
        words = struct.unpack_from(">8H", reg5, off + 4)
        jp_name = "".join(sat_tbl.get(w, "") for w in words).strip(" 　")
        en_name = mag_norm.get(norm_loose(jp_name))
        if not en_name and rec_idx * 2 < len(mg_csv):
            en_name = mg_csv[rec_idx * 2].get("english", "")
        if en_name:
            reg5[off + 4 : off + 20] = encode_name_16bit(en_name)
            mag_n_hits += 1
        jp_desc = dec_sat(reg5, sat_tbl, off + 20, 84).strip()
        en_desc = None
        if jp_desc and tr_desc_fn:
            try:
                cand = tr_desc_fn(jp_desc)
                if cand and cand != jp_desc and not any("\u3040" <= c <= "\u9fff" for c in cand):
                    en_desc = cand
            except Exception:
                pass
        if not en_desc and rec_idx * 2 + 1 < len(mg_csv):
            en_desc = mg_csv[rec_idx * 2 + 1].get("english", "")
        if en_desc:
            en_desc = compact_desc(en_desc, max_len=(84 // 2) - 1)
            reg5[off + 20 : off + 0x68] = encode_sat_fixed(en_desc, 84)
            mag_d_hits += 1
    entries[5] = reg5

    def apply_fixed_table(idx, rec_size, tr_map, label):
        buf = bytearray(entries[idx])
        n = len(buf) // rec_size
        hits = 0
        for i in range(n):
            jp = dec_sat(buf, sat_tbl, i * rec_size, rec_size).strip()
            en = tr_map.get(jp) or tr_map.get(norm_strict(jp)) or tr_map.get(norm_loose(jp))
            if en:
                buf[i * rec_size : (i + 1) * rec_size] = encode_sat_fixed(en, rec_size)
                hits += 1
        entries[idx] = buf
        return f"{label}={hits}/{n}"

    # Help & spell-cast tables
    tr_dir_psp = os.path.join(REPO_ROOT, "translations")
    def load_local_map(fn):
        p = os.path.join(tr_dir_psp, fn)
        if not os.path.exists(p):
            return {}
        d = json.load(open(p, encoding="utf-8"))
        out = {}
        for k, v in d.items():
            if v:
                out[k] = v
                out[norm_strict(k)] = v
                out[norm_loose(k)] = v
        return out

    s_btl_help = apply_fixed_table(13, 44, {**(exact or {}), **(loose or {})}, "BTL_HELP")
    s_normhelp = apply_fixed_table(14, 84, load_local_map("psp_normhelp.json"), "NORMHELP")
    s_spellmsg = apply_fixed_table(27, 84, load_local_map("psp_spellmsg.json"), "SPELL_MSG")
    s_biohelp = apply_fixed_table(28, 84, load_local_map("psp_biohelp.json"), "BIO_HELP")
    s_titlehelp = apply_fixed_table(30, 84, load_local_map("psp_titlehelp.json"), "TITLE_HELP")

    # Tighten FONT16 (reg[0]) Latin glyphs using PixelOperator centered in 10px cell
    try:
        import tighten_font
        entries[0], n_glyphs = tighten_font.tighten_font_bytes(entries[0], cell_w=10)
        if n_glyphs:
            print(f"FONT16 (reg[0]): rendered {n_glyphs} PixelOperator glyphs (cell_w=10px)")
    except Exception as e:
        print(f"FONT16 tightener skipped: {e}")

    # MDT tables: keep original byte sizes so regdata.bin stays 100% IN-PLACE at LBA 51456
    from compact_battle import compact_table
    entries[17] = compact_table(entries[17], "gift_lines.txt", 20)
    entries[19] = compact_table(entries[19], "battle_lines.txt", 16)

    print(
        f"regdata.bin: DVLNAME={dvl_hits}/319  ITEMNAME={item_n_hits}/287(desc:{item_d_hits})  "
        f"MAGNAME={mag_n_hits}/255(desc:{mag_d_hits})"
    )
    print(
        f"             {s_btl_help}  {s_normhelp}  {s_spellmsg}  {s_biohelp}  {s_titlehelp}  "
        f"BUTU_SRF and BTL_SRF packed in place"
    )
    return repack_pack(entries)


def find_iso_file(f, target_path):
    """Return (dir_rec_file_offset, lba, size) for target_path inside an open ISO."""
    f.seek(16 * 2048)
    pvd = f.read(2048)
    root = pvd[156 : 156 + 34]
    found = {}

    def scan(lba, size, prefix=""):
        f.seek(lba * 2048)
        data = f.read(size)
        pos = 0
        while pos < len(data):
            rlen = data[pos]
            if rlen == 0:
                pos = ((pos // 2048) + 1) * 2048
                continue
            ent = data[pos : pos + rlen]
            elba = struct.unpack_from("<I", ent, 2)[0]
            esize = struct.unpack_from("<I", ent, 10)[0]
            flags = ent[25]
            nlen = ent[32]
            name = ent[33 : 33 + nlen].decode("ascii", "ignore")
            rec_off = lba * 2048 + pos
            pos += rlen
            if name in ("\x00", "\x01"):
                continue
            full = f"{prefix}/{name}"
            if flags & 2:
                scan(elba, esize, full)
            else:
                found[full] = (rec_off, elba, esize)

    scan(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0])
    return found[target_path]


def read_iso_file(f, path):
    _, lba, size = find_iso_file(f, path)
    f.seek(lba * 2048)
    return f.read(size)


def patch_iso_file(f, path, new_blob):
    rec_off, orig_lba, orig_size = find_iso_file(f, path)
    new_size = len(new_blob)
    if new_size <= ((orig_size + 2047) & ~2047):
        f.seek(orig_lba * 2048)
        f.write(new_blob)
        pad = ((new_size + 2047) & ~2047) - new_size
        if pad:
            f.write(b"\x00" * pad)
        new_lba = orig_lba
        mode = "in-place"
    else:
        f.seek(0, os.SEEK_END)
        end_pos = f.tell()
        aligned = (end_pos + 2047) & ~2047
        if aligned > end_pos:
            f.write(b"\x00" * (aligned - end_pos))
        new_lba = aligned // 2048
        f.write(new_blob)
        pad = ((new_size + 2047) & ~2047) - new_size
        if pad:
            f.write(b"\x00" * pad)
        # Update PVD Volume Space Size
        f.seek(0, os.SEEK_END)
        total_sectors = f.tell() // 2048
        f.seek(16 * 2048 + 80)
        f.write(struct.pack("<I", total_sectors))
        f.write(struct.pack(">I", total_sectors))
        mode = "appended"

    # Update ISO9660 directory record LBA and size (both-endian)
    f.seek(rec_off + 2)
    f.write(struct.pack("<I", new_lba))
    f.write(struct.pack(">I", new_lba))
    f.seek(rec_off + 10)
    f.write(struct.pack("<I", new_size))
    f.write(struct.pack(">I", new_size))
    print(f"Patched {path}: {orig_size} -> {new_size} bytes ({mode}, LBA {orig_lba} -> {new_lba})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", required=True, help="Clean JP PSP ISO path")
    ap.add_argument("--out", default=None, help="Output patched ISO path")
    ap.add_argument("--saturn-tr", default=DEFAULT_SATURN_TR)
    ap.add_argument("--psp-extra", default=DEFAULT_PSP_TR)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    exact, loose = load_translations(args.saturn_tr, args.psp_extra)
    print(f"Loaded {len(exact)} exact / {len(loose)} loose translation entries")

    with open(args.iso, "rb") as f:
        eve_raw = read_iso_file(f, "/PSP_GAME/USRDIR/flwdat/eve_files.bin")
        reg_raw = read_iso_file(f, "/PSP_GAME/USRDIR/regdata.bin")
        boot_raw = read_iso_file(f, "/PSP_GAME/SYSDIR/BOOT.BIN")

    eve_entries = unpack_pack(eve_raw)
    eve_names = {0: "SHOPSMP", 1: "EVFILE_0", 2: "MESFILE", 3: "EVFILE_1", 4: "EVFILE_2"}
    total_tr = 0
    total_orig = 0
    overflow = 0
    for idx, blob in enumerate(eve_entries):
        if len(blob) != 0x12000:
            continue
        new_blob, n_tr, n_orig, new_size = rebuild_eve(blob, exact, loose, max_cols=28)
        total_tr += n_tr
        total_orig += n_orig
        flag = ""
        if new_size > 0x24FFE:
            flag = " [EXCEEDS U16 PTR!]"
            overflow += 1
        elif new_size > 0x12000:
            flag = f" (+{new_size - 0x12000}B > 0x12000)"
        lbl = eve_names.get(idx, f"eve_{idx:02d}")
        print(f"  eve[{idx:2d}] {lbl:8s}: tr={n_tr:4d} orig={n_orig:2d} size=0x{new_size:05X}{flag}")
        eve_entries[idx] = new_blob

    print(f"EVE total: translated={total_tr}, untouched={total_orig}, u16_overflow={overflow}")
    from city_map import city_labels, patch_map
    from compact_labels import LabelFont, patch_fields
    from status_panels import patch_status
    map_names = city_labels(eve_entries[5])
    new_eve = repack_pack(eve_entries)
    new_reg = rebuild_regdata(reg_raw, args.saturn_tr, exact=exact, loose=loose)

    # Patch embedded menu/race/resist/shop/Gouma-Den strings in BOOT.BIN (and write to EBOOT.BIN)
    import patch_boot
    new_boot, b_sat, b_jis = patch_boot.patch_boot_bytes(boot_raw, args.saturn_tr)
    with open(args.iso, "rb") as stream:
        atlas = unpack_pack(read_iso_file(stream, "/PSP_GAME/USRDIR/datapack.bin"))
        panels = patch_status(read_iso_file(stream, "/PSP_GAME/USRDIR/statusw.bin"))
    entries = unpack_pack(new_reg)
    new_boot = bytearray(new_boot)
    patch_map(new_boot, map_names)
    patch_fields(new_boot, entries, LabelFont(atlas[15]))
    new_reg = repack_pack(entries)
    print(f"BOOT.BIN: patched {b_sat} sat_LE + {b_jis} jis_LE = {b_sat + b_jis} embedded strings (in-place)")
    print(f"eve_files.bin: {len(eve_raw)} -> {len(new_eve)} bytes")
    print(f"regdata.bin:   {len(reg_raw)} -> {len(new_reg)} bytes")

    if args.dry_run:
        return

    if not args.out:
        raise SystemExit("--out is required unless --dry-run is set")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    shutil.copy2(args.iso, args.out)
    with open(args.out, "r+b") as f:
        patch_iso_file(f, "/PSP_GAME/USRDIR/flwdat/eve_files.bin", new_eve)
        patch_iso_file(f, "/PSP_GAME/USRDIR/regdata.bin", new_reg)
        patch_iso_file(f, "/PSP_GAME/USRDIR/datapack.bin", repack_pack(atlas))
        patch_iso_file(f, "/PSP_GAME/USRDIR/statusw.bin", panels)
        patch_iso_file(f, "/PSP_GAME/SYSDIR/BOOT.BIN", new_boot)
        patch_iso_file(f, "/PSP_GAME/SYSDIR/EBOOT.BIN", new_boot)
    print(f"\nDone! Output written to: {args.out}")


if __name__ == "__main__":
    main()
