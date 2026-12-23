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
