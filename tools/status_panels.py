"""Replace fixed lettering in the indexed PSP status textures."""
import struct

from PIL import Image, ImageDraw, ImageFont

from build_psp import unpack_pack, repack_pack


def label(texture, x, y, width, height, text, ink, erase):
    fmt, order, w, h = struct.unpack_from("<4H", texture, 68)
    if (fmt, order) != (5, 1) or x + width > w or y + height > h:
        raise ValueError(f"Unexpected texture for {text}")
    stride = (w + 15) & ~15
    font = ImageFont.load_default(size=14)
    mask = Image.new("L", (160, 24))
    ImageDraw.Draw(mask).text((1, 0), text, font=font, fill=255)
    mask = mask.crop(mask.getbbox())
    mask.thumbnail((width, height), Image.Resampling.LANCZOS)
    left, top = (width-mask.width)//2, (height-mask.height)//2
    for dy in range(height):
        py = y + dy
        for dx in range(width):
            px = x + dx
            addr = 128 + (py//8)*stride*8 + (px//16)*128 + (py%8)*16 + px%16
            old = texture[addr]
            if old in erase:
                texture[addr] = erase[old] if isinstance(erase, dict) else 0
            if left <= dx < left+mask.width and top <= dy < top+mask.height:
                if mask.getpixel((dx-left, dy-top)) >= 96:
                    texture[addr] = ink


def graph_icons(texture):
    # Six 16x16 RGBA sprites, swizzled in 16-byte by eight-row blocks.
    if struct.unpack_from("<4H", texture, 68) != (3, 1, 96, 16):
        raise ValueError("Unknown status graph")
    for i, name in enumerate(("Str", "Int", "Mag", "Vit", "Agi", "Luk")):
        mask = Image.new("L", (40, 20))
        ImageDraw.Draw(mask).text((0, 0), name, font=ImageFont.load_default(size=15), fill=255)
        mask = mask.crop(mask.getbbox()).resize((14, 10), Image.Resampling.LANCZOS)
        for y in range(16):
            for x in range(16):
                offset = 128 + (y//8)*3072 + (i*4+x//4)*128 + (y%8)*16 + (x%4)*4
                shade = (8, 76-y*4, 160-y*7, 255)
                if 1 <= x <= 14 and 3 <= y <= 12 and mask.getpixel((x-1, y-3)) >= 88:
                    shade = (210, 255, 255, 255)
                texture[offset:offset+4] = bytes(shade)


def patch_status(data):
    panels = unpack_pack(data)
    graph_icons(panels[2])
    label(panels[19], 5, 77, 30, 16, "Trait", 27, {27: 18, 50: 18})
    label(panels[4], 3, 7, 45, 16, "Loyalty", 9, {9: 11})
    for i, color in enumerate((7, 8, 9, 1)):
        label(panels[6], i*32, 56, 32, 16, "Trait", color, {color: 0, 3: 0})
    for index, lines in (
        (7, ["Phys ATK", "Hit", "Magic", "M.Def", "Defense", "Evade"]),
        (14, ["Sword ATK", "Hit", "Gun ATK", "Hit", "Magic", "M.Def", "Defense", "Evade"]),
    ):
        for row, text in enumerate(lines):
            background = (8, 7)[row%2] if index == 7 else (5, 4)[row%2]
            label(panels[index], 3, 1+row*18, 62, 17, text, 1, {1: background, 2: background})
    for row, text in enumerate(("Str", "Int", "Mag", "Vit", "Agi", "Luk")):
        label(panels[8], 3, 1+row*18, 20, 17, text, 3, {3: (6, 5)[row%2]})
    for row, text in enumerate(("Bold", "Wild", "Hot", "Sly", "Proud", "Mild", "Shy", "Cold", "Wary", "Meek")):
        label(panels[9], 224, row*16, 32, 16, text, 1, {1: 0, 8: 0, 9: 0})
    result = repack_pack(panels)
    if len(result) != len(data):
        raise ValueError("Unexpected status archive size")
    return result
