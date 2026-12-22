"""Tighten FONT16 (regdata.bin[0]) Latin glyphs for readable 11px horizontal spacing.

Renders crisp 1-bit 16x16 glyphs for 0-9, A-Z, a-z using PixelOperator (CC0, from
devil-summoner-en/table/fonts/PixelOperator.ttf) aligned inside an 11px cell so
letters sit naturally close together with zero overlap.
"""
import os
import struct
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(SCRIPT_DIR)
DEFAULT_TTF = os.path.join(
    REPO_ROOT, "devil-summoner-en", "table", "fonts", "PixelOperator.ttf"
)

# FONT16 tile order: 0x01..0x0A = 0-9, 0x0B..0x24 = A-Z, 0x25..0x3E = a-z
CHARS = (
    [(0x01 + i, chr(ord("0") + i)) for i in range(10)]
    + [(0x0B + i, chr(ord("A") + i)) for i in range(26)]
    + [(0x25 + i, chr(ord("a") + i)) for i in range(26)]
)


def render_glyph_1bpp(font, ch, cell_w=11):
    img = Image.new("L", (16, 16), 0)
    draw = ImageDraw.Draw(img)
    # Draw slightly offset so baseline aligns with original FONT16 (caps ~row 4..12)
    draw.text((0, -1), ch, font=font, fill=255)
    bbox = img.getbbox()
    if bbox:
        gw = bbox[2] - bbox[0]
        # Shift horizontally to center cleanly inside the 11px advance slot (cols 0..10)
        shift_x = max(0, (cell_w - gw) // 2) - bbox[0]
        if shift_x != 0:
            shifted = Image.new("L", (16, 16), 0)
            shifted.paste(img, (shift_x, 0))
            img = shifted
    out = bytearray(32)
    for y in range(16):
        row_bits = 0
        for x in range(16):
            if img.getpixel((x, y)) >= 128:
                row_bits |= 0x8000 >> x
        struct.pack_into(">H", out, y * 2, row_bits)
    return bytes(out)


def tighten_font_bytes(reg0_bytes, ttf_path=DEFAULT_TTF, cell_w=11):
    if not os.path.exists(ttf_path):
        return reg0_bytes, 0
    font = ImageFont.truetype(ttf_path, 16)
    buf = bytearray(reg0_bytes)
    for tile_idx, ch in CHARS:
        buf[tile_idx * 32 : (tile_idx + 1) * 32] = render_glyph_1bpp(font, ch, cell_w=cell_w)
    return bytes(buf), len(CHARS)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, SCRIPT_DIR)
    import build_psp as bp
    reg = bp.unpack_pack(open(os.path.join(REPO_ROOT, "work", "extracted", "regdata.bin"), "rb").read())
    new_f, n = tighten_font_bytes(reg[0])
    print(f"Rendered {n} crisp PixelOperator glyphs into FONT16")
    for idx, ch in [(0x0B, "A"), (0x25, "a"), (0x2D, "i"), (0x17, "M")]:
        print(f"  0x{idx:02X} ({ch}):")
        g = new_f[idx * 32 : (idx + 1) * 32]
        for r in range(16):
            v = struct.unpack_from(">H", g, r * 2)[0]
            bits = "".join("#" if (v & (0x8000 >> c)) else "." for c in range(12))
            if "#" in bits:
                print(f"    {r:2d}: {bits}")
