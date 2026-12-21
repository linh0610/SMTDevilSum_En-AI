"""Build an English-patched Shin Megami Tensei: Devil Summoner (PSP) ISO.

Uses:
  - Clean Japanese PSP ISO (Japan Asia, SHA-1 f5f129abbe3a44aadd07ea548314e9d51fc25ab3)
  - Saturn English translations from devil-summoner-en/translations/*.json
  - PSP-exclusive additions from translations/psp_extra_eve.json

Encodes English text using standard JIS X 0208 linear indices (w = (ku-1)*94 + (ten-1))
so no BOOT.BIN executable patching is required for the initial playable build.
"""
import argparse
import glob
import json
import os
import re
import struct
import shutil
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


def wrap_page(text, max_cols=20):
    """Wrap a single dialogue page (between [CLR]/[WAIT]) into lines <= max_cols chars."""
    tokens = TAG_RE.split(text)
    # Check if explicit [NL] is already used in short menus
    if text.startswith(">") and "[NL]" in text:
        return text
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
            # Control code tag: placeholders take roughly 4-6 chars visually
            vis = 4 if tok in ("[8006]", "[8007]", "[8010]", "[8012]", "[8014]", "[8016]", "[8017]", "[8018]", "[8019]", "[801B]", "[801C]", "[801F]", "[8022]", "[NAME]", "[8023]") else 0
            if vis and cur_len + vis > max_cols and cur:
                push_line()
            cur += tok
            cur_len += vis
            continue
        # Word-wrap plain text
        parts = re.split(r"( +)", tok)
        for p in parts:
            if not p:
                continue
            if p.startswith(" "):
                if cur_len > 0 and cur_len + len(p) <= max_cols:
                    cur += p
                    cur_len += len(p)
                continue
            plen = len(p)
            if cur_len == 0:
                cur += p
                cur_len += plen
            elif cur_len + plen <= max_cols:
                cur += p
                cur_len += plen
            else:
                push_line()
                cur += p
                cur_len += plen
    if cur or not lines:
        lines.append(cur.rstrip(" "))
    return "[NL]".join(lines)


def wrap_message(text, max_cols=20):
    """Wrap each page of a message separated by [CLR] / [WAIT]."""
    # Keep [WAIT][CLR] and [CLR] boundaries intact
    parts = re.split(r"(\[CLR\]|\[WAIT\])", text)
    out = []
    for p in parts:
        if p in ("[CLR]", "[WAIT]", ""):
            out.append(p)
        else:
            out.append(wrap_page(p, max_cols=max_cols))
    return "".join(out)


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


def rebuild_regdata(data, saturn_dir):
    entries = unpack_pack(data)
    font_chars = entries[29].decode("utf-8")
    char_to_tile = {c: i for i, c in enumerate(font_chars)}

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

    # Load Saturn font16.tbl for decoding ITEMNAME/MAGNAME kanji
    sat_tbl_path = os.path.join(os.path.dirname(saturn_dir), "table", "font16.tbl")
    sat_tbl = {}
    if os.path.exists(sat_tbl_path):
        for line in open(sat_tbl_path, encoding="utf-8"):
            if "=" in line:
                k, v = line.rstrip("\r\n").split("=", 1)
                sat_tbl[int(k, 16)] = v

    # ITEMNAME (reg[4]): 287 x 0x68 bytes
    item_tr = json.load(open(os.path.join(saturn_dir, "names_items.json"), encoding="utf-8"))
    item_norm = {norm_loose(k): v for k, v in item_tr.items()}
    item_hits = 0
    reg4 = bytearray(entries[4])
    for i in range(0, len(reg4), 0x68):
        words = struct.unpack_from(">8H", reg4, i + 4)
        jp = "".join(sat_tbl.get(w, font_chars[w] if w < len(font_chars) else "") for w in words).strip(" 　")
        en = item_norm.get(norm_loose(jp))
        if en:
            reg4[i + 4 : i + 20] = encode_name_16bit(en)
            item_hits += 1
    entries[4] = reg4

    # MAGNAME (reg[5]): 255 x 0x68 bytes
    mag_tr = json.load(open(os.path.join(saturn_dir, "names_spells.json"), encoding="utf-8"))
    mag_norm = {norm_loose(k): v for k, v in mag_tr.items()}
    mag_hits = 0
    reg5 = bytearray(entries[5])
    for i in range(0, len(reg5), 0x68):
        words = struct.unpack_from(">8H", reg5, i + 4)
        jp = "".join(sat_tbl.get(w, font_chars[w] if w < len(font_chars) else "") for w in words).strip(" 　")
        en = mag_norm.get(norm_loose(jp))
        if en:
            reg5[i + 4 : i + 20] = encode_name_16bit(en)
            mag_hits += 1
    entries[5] = reg5

    print(f"regdata.bin: DVLNAME={dvl_hits}/319  ITEMNAME={item_hits}/287  MAGNAME={mag_hits}/255")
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

    eve_entries = unpack_pack(eve_raw)
    eve_names = {0: "SHOPSMP", 1: "EVFILE_0", 2: "MESFILE", 3: "EVFILE_1", 4: "EVFILE_2"}
    total_tr = 0
    total_orig = 0
    overflow = 0
    for idx, blob in enumerate(eve_entries):
        if len(blob) != 0x12000:
            continue
        new_blob, n_tr, n_orig, new_size = rebuild_eve(blob, exact, loose, max_cols=20)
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
    new_eve = repack_pack(eve_entries)
    new_reg = rebuild_regdata(reg_raw, args.saturn_tr)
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
    print(f"\nDone! Output written to: {args.out}")


if __name__ == "__main__":
    main()
