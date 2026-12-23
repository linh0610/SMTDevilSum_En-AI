"""Build a private English ISO on top of the released v0.2 English image."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys
import tempfile

import build_psp as bp
from city_map import city_labels, patch_map
from compact_labels import LabelFont, patch_fields
from status_panels import patch_status
from compact_battle import compact_table
from menu_layout import patch_dialogue_spacing, patch_fusion_labels

BASE_SHA1 = "1de5ae556f12f8c5bd2e893a6e2022117fd6f06b"
PARTIAL_SHA1 = "24d644024f998fd71793dc2c715c7a6f50399681"
JP_SHA1 = "f5f129abbe3a44aadd07ea548314e9d51fc25ab3"
REG = "/PSP_GAME/USRDIR/regdata.bin"
EVE = "/PSP_GAME/USRDIR/flwdat/eve_files.bin"
BANKS = (0, 1, 2, 3, 4, *range(7, 23))
FUSE_SLOT = (0, 272)
PARTIAL_CHARS = {
    **{0x30+i: chr(65+i) for i in range(26)},
    **{0x50+i: chr(97+i) for i in range(26)},
    **{0x1f+i: str(i) for i in range(10)},
    0x29: ":", 0x2d: ">", 0x2e: "?", 0x6e: "!", 0x74: "'",
    0x75: "(", 0x76: ")", 0x79: ",", 0x7a: "-", 0x7b: ".", 0x7d: " ",
}
CONTROL = {1: "[NL]", 2: "[CLR]", 3: "[WAIT]"}
CJK = re.compile(r"[ぁ-ヿ㐀-鿿]")


def verify(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha1").hexdigest() != digest:
            raise ValueError(f"Unexpected input version: {path.name}")


def pointers(bank):
    return struct.unpack_from(">1024H", bank, 0x4800)


def records(bank):
    offsets = sorted(set(pointers(bank)))
    bounds = [0x5000 + 2 * word for word in offsets] + [len(bank)]
    return {word: bank[start:end] for word, start, end in zip(offsets, bounds, bounds[1:])}


def partial_text(record):
    # Only accept positively identified compact English records, including
    # their framing and terminator. Japanese and mixed records use the fallback.
    if not record.startswith(b"\x01\x2c"):
        return None
    end = record.find(b"\x01\x2b\x80\x00", 2)
    if end < 0:
        return None
    out = []
    pos = 2
    while pos < end:
        c = record[pos]
        pos += 1
        if c == 0x80 and pos < end and 1 <= record[pos] <= 0x25:
            control = record[pos]
            pos += 1
            out.append(CONTROL.get(control, f"[80{control:02X}]"))
        elif c in PARTIAL_CHARS:
            out.append(PARTIAL_CHARS[c])
        else:
            return None
    text = "".join(out)
    return text if re.search("[A-Za-z]", bp.TAG_RE.sub("", text)) else None


def runtime_tags(text):
    return re.findall(r"\[80[0-9A-F]{2}\]", text)


def private_edits(path):
    edits = {}
    if path:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        for key, value in data.items():
            bank, slot = map(int, key.split("/"))
            if bank not in BANKS or not 0 <= slot < 1024 or not isinstance(value, str) or not value:
                raise ValueError(f"Invalid dialogue edit {key}")
            if any(tag not in ("[NL]", "[CLR]", "[WAIT]") and not re.fullmatch(r"\[80[0-9A-F]{2}\]", tag)
                   for tag in bp.TAG_RE.findall(value)):
                raise ValueError(f"Unknown control tag in {key}")
            if any(c not in bp.ASCII_TO_FW and c not in bp.CHAR_TO_JIS for c in bp.TAG_RE.sub("", value)):
                raise ValueError(f"Unsupported glyph in {key}")
            edits[bank, slot] = value
    return edits


def rebuild(bank_id, bank, donor, edits):
    old = records(bank)
    donated = records(donor) if donor else {}
    donor_ptrs = pointers(donor) if donor else ()
    output = bytearray(bank[:0x5000])
    locations = {}
    imported = set()
    japanese = set()
    for slot, old_ptr in enumerate(pointers(bank)):
        record = old[old_ptr]
        # The native format has aligned 16-bit terminators.
        end = next(i+2 for i in range(0, len(record)-1, 2) if record[i:i+2] == b"\x80\x00")
        native = bytes(record[:end])
        fallback = bp.decode_jis_linear(native, 0)
        text = edits.get((bank_id, slot))
        if text and runtime_tags(text) != runtime_tags(fallback):
            raise ValueError(f"Runtime placeholders changed at {bank_id}/{slot}")
        if not text and (bank_id, slot) == FUSE_SLOT:
            text = "Fuse"
        if not text and donor:
            candidate = partial_text(donated[donor_ptrs[slot]])
            if candidate and runtime_tags(candidate) == runtime_tags(fallback):
                imported.add(donor_ptrs[slot])
                text = candidate.replace("[NL]", " ")
        if text:
            native = bp.encode_message(bp.wrap_message(text, max_cols=20))
        if CJK.search(bp.decode_jis_linear(native, 0)):
            japanese.add(old_ptr)
        if native not in locations:
            locations[native] = (len(output)-0x5000)//2
            output.extend(native)
        struct.pack_into(">H", output, 0x4800 + 2*slot, locations[native])
    output.extend(bytes(-len(output) % 16))
    print(f"EVE {bank_id:2}: {len(imported)} private imports, {len(japanese)} records with Japanese glyphs")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--partial", type=Path, help="Local patch 615 English reference ISO")
    parser.add_argument("--edits", type=Path, help="Private bank/slot to dialogue JSON")
    parser.add_argument("--jp", type=Path, help="Clean Japanese source for battle record identities")
    parser.add_argument("--find", help="List matching v0.2 dialogue slots and exit")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    verify(args.base, BASE_SHA1)
    if args.find:
        import unicodedata
        sys.stdout.reconfigure(errors="backslashreplace")
        with args.base.open("rb") as stream:
            banks = bp.unpack_pack(bp.read_iso_file(stream, EVE))
        for bank_id in BANKS:
            for slot, word in enumerate(pointers(banks[bank_id])):
                text = bp.decode_jis_linear(banks[bank_id], 0x5000 + 2*word)
                text = unicodedata.normalize("NFKC", text)
                if args.find.casefold() in text.casefold():
                    print(f"{bank_id}/{slot} {text}")
        return
    if not args.jp or not args.out:
        parser.error("Building requires --jp and --out")
    if args.out.exists():
        parser.error("Choose a new output filename")
    verify(args.jp, JP_SHA1)
    edits = private_edits(args.edits)
    donor = None
    if args.partial:
        verify(args.partial, PARTIAL_SHA1)
        with args.partial.open("rb") as stream:
            donor = bp.unpack_pack(bp.read_iso_file(stream, EVE))
    with args.base.open("rb") as stream:
        original = bp.read_iso_file(stream, EVE)
        banks = bp.unpack_pack(original)
        if donor is None and not edits:
            # A public overlay needs just one changed dialogue record. Preserve
            # every other byte so the delta never has to carry relocated prose.
            bank_id, slot = FUSE_SLOT
            bank = banks[bank_id]
            start = 0x5000 + 2 * pointers(bank)[slot]
            old = bp.encode_message("Fuse demons")
            if bank[start:start + len(old)] != old:
                raise ValueError("Unexpected v0.2 fusion choice")
            new = bp.encode_message("Fuse")
            bank[start:start + len(new)] = new
        else:
            for bank_id in BANKS:
                banks[bank_id] = rebuild(bank_id, banks[bank_id], donor[bank_id] if donor else None, edits)
        # These commands share two columns in the detective agency.
        commands = {"Save progress": "Save", "NET access": "Network",
                    "Go outside": "Leave", "Change settings": "Settings"}
        lookup = {bp.encode_message(k.title()): v for k, v in commands.items()}
        lookup.update({bp.encode_message(k): v for k, v in commands.items()})
        for bank_id in BANKS:
            bank = banks[bank_id]
            for word in set(pointers(bank)):
                start = 0x5000 + 2*word
                for old, label in lookup.items():
                    if bank.startswith(old, start):
                        new = bp.encode_message(label)
                        bank[start:start+len(new)] = new
                        break
        map_names = city_labels(banks[5])
        archive = bp.repack_pack(banks)
        if len(archive) > len(original):
            raise ValueError("Dialogue exceeds the available in-place archive space. Shorten the private edits.")
        changes = {EVE: archive.ljust(len(original), b"\0")}
        with args.jp.open("rb") as jp_stream:
            source = bp.unpack_pack(bp.read_iso_file(jp_stream, REG))
        regdata = bp.read_iso_file(stream, REG)
        entries = bp.unpack_pack(regdata)
        entries[17] = compact_table(source[17], "gift_lines.txt", 20)
        entries[19] = compact_table(source[19], "battle_lines.txt", 16)
        status = "/PSP_GAME/USRDIR/statusw.bin"
        changes[status] = patch_status(bp.read_iso_file(stream, status))
        atlas_path = "/PSP_GAME/USRDIR/datapack.bin"
        atlas = bp.unpack_pack(bp.read_iso_file(stream, atlas_path))
        font = LabelFont(atlas[15])
        for name in ("BOOT", "EBOOT"):
            path = f"/PSP_GAME/SYSDIR/{name}.BIN"
            image = bytearray(bp.read_iso_file(stream, path))
            patch_dialogue_spacing(image)
            patch_fusion_labels(image)
            patch_map(image, map_names)
            patch_fields(image, entries, font)
            changes[path] = image
        changes[atlas_path] = bp.repack_pack(atlas)
        changes[REG] = bp.repack_pack(entries)
        if len(changes[REG]) != len(regdata):
            raise ValueError("Unexpected regdata archive size")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as scratch:
        temp = Path(scratch) / "output.iso"
        shutil.copyfile(args.base, temp)
        with temp.open("r+b") as stream:
            for path, content in changes.items():
                bp.patch_iso_file(stream, path, content)
                if bp.read_iso_file(stream, path) != content:
                    raise IOError(f"Read-back verification failed for {path}")
        temp.rename(args.out)


if __name__ == "__main__":
    main()
