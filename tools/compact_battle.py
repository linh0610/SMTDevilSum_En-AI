"""Pack the AI-authored gift replies and battle quips into the native MDTs."""
from pathlib import Path
import struct

from build_psp import encode_sat_words, wrap_message

TEXT = Path(__file__).resolve().parents[1] / "translations"


def compact_table(source, filename, width):
    lines = (TEXT / filename).read_text(encoding="utf-8-sig").splitlines()
    output = bytearray(source[:0x400])
    pointers = struct.unpack_from(">512H", source)
    distinct = {}
    pool = {}
    for slot, ptr in enumerate(pointers):
        if ptr == 0xffff:
            break
        start = 0x400 + 2 * ptr
        end = next(i for i in range(start, len(source)-1, 2) if source[i:i+2] == b"\x80\x00")
        record = bytes(source[start:end])
        if record not in distinct:
            distinct[record] = len(distinct)
        text = lines[distinct[record]]
        words = [word for (word,) in struct.iter_unpack(">H", record)]
        pauses = words.count(0x8010)
        if pauses == 3:
            text += ".[8010].[8010].[8010]"
        elif "|" in text:
            text = text.replace("|", "[8010]")
        elif pauses == 1:
            text += "[8010]"
        if text.count("[8010]") != pauses:
            raise ValueError(f"Timing mismatch at {filename} slot {slot}")
        pages = [wrap_message(page, max_cols=width, max_lines=2) for page in text.split("[8010]")]
        encoded = encode_sat_words("[8010]".join(pages))
        if encoded not in pool:
            pool[encoded] = (len(output)-0x400)//2
            output.extend(encoded)
        struct.pack_into(">H", output, 2*slot, pool[encoded])
    if len(distinct) != len(lines) or len(output) > len(source):
        raise ValueError(f"{filename}: {len(distinct)}/{len(lines)} texts, {len(output)}/{len(source)} bytes")
    return output.ljust(len(source), b"\0")
