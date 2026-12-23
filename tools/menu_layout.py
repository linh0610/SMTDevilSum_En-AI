"""Text fields shared by the source builder and the v0.2 overlay."""
import struct

from build_psp import encode_char, encode_sat_char


def patch_fusion_labels(image):
    # The selector and its help screen use separate 16-word records.
    labels = {
        0x1C04B8: "2-Way", 0x1C04D8: "3-Way", 0x1C04F8: "Sword",
        0x1C0518: "Zoma", 0x1C0538: "Mystic", 0x1C0558: "Legend",
        0x1C0578: "Search", 0x1C0598: "Status", 0x1C05B8: "Back",
        0x1C0798: "Catalog", 0x1C07B8: "Record", 0x1C07D8: "Browse",
        0x1C07F8: "Back", 0x1C0838: "2-Way", 0x1C0858: "3-Way",
        0x1C0918: "Legend", 0x1C0938: "Search", 0x1C0958: "Status",
        0x1C0978: "Back",
    }
    for offset, text in labels.items():
        words = [encode_sat_char(c) for c in text] + [0x8000]
        struct.pack_into("<16H", image, offset, *words, *([0] * (16 - len(words))))
    prompt = [encode_char(c) for c in "Choose:"] + [0xFFF2]
    struct.pack_into("<8H", image, 0x1C1578, *prompt)
    return len(labels)

def patch_dialogue_spacing(image):
    # These calls initialize EVE windows. t0 controls horizontal glyph advance,
    # t1 controls line height. Choice rows advance three parallel X cursors.
    call = struct.pack("<I", 0x0C01CE2A)
    callers = []
    for offset in range(8, 0xEC000, 4):
        if image[offset:offset + 4] == call and struct.unpack_from("<I", image, offset-8)[0] == 0x2408000F:
            callers.append(offset-8)
    if not callers:
        raise ValueError("Could not identify the EVE dialogue layout")
    for offset in callers:
        struct.pack_into("<I", image, offset, 0x2408000C)
    for offset, original in ((0x762DC, 0x2442000F), (0x762E0, 0x2463000F), (0x762EC, 0x2631000F)):
        if struct.unpack_from("<I", image, offset)[0] != original:
            raise ValueError("Unexpected EVE choice layout")
        struct.pack_into("<I", image, offset, (original & 0xffff0000) | 12)
    return len(callers)
