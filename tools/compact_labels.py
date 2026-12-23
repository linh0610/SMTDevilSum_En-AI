"""Fit English labels into the PSP's fixed-width FONT16 fields."""
import struct

from build_psp import encode_sat_char


class LabelFont:
    def __init__(self, atlas):
        self.atlas = atlas
        self.tiles = {}
        self.gouma = False

    def glyph(self, text):
        if len(text) == 1:
            return encode_sat_char(text)
        if text in self.tiles:
            return self.tiles[text]
        index = 0x672 + len(self.tiles)
        if index >= 0x700:
            raise ValueError("Out of spare label glyphs")
        from PIL import Image, ImageDraw, ImageFont
        bitmap = Image.new("L", (40, 16))
        ImageDraw.Draw(bitmap).text((0, -1), text, font=ImageFont.load_default(size=14), fill=255)
        width = bitmap.getbbox()[2]
        bitmap = bitmap.crop((0, 0, width, 16)).resize((min(width, 11 if self.gouma else 15), 16), Image.Resampling.LANCZOS)
        for y in range(16):
            for x in range(bitmap.width):
                px = x + (16-bitmap.width)//2
                offset = 128 + (index%256//16)*4096 + index%16*128 + (y//8)*2048 + (y%8)*16 + px
                if self.atlas[offset] != 1:
                    raise ValueError("Occupied FONT16 glyph")
                intensity = bitmap.getpixel((x,y))
                self.atlas[offset] = 10 if intensity >= 160 else 3 if intensity >= 64 else 1
        self.tiles[text] = index
        return index

    def words(self, text, capacity):
        if len(text) > capacity * 2:
            raise ValueError(f"{text} exceeds {capacity} cells")
        if len(text) <= capacity:
            ids = [encode_sat_char(c) for c in text]
        else:
            pairs = len(text)-capacity
            ids = [self.glyph(text[i:i+2]) for i in range(0, pairs*2, 2)]
            ids.extend(encode_sat_char(c) for c in text[pairs*2:])
        return ids + [0] * (capacity - len(ids))


RACES = ("Deity Megami Herald Avian Tree Enigma Genma Avatar Holy Spirit Mitama Hero "
         "Fury Lady Kishin Dragon Divine Flight Yoma Fairy Snake Beast Oddity Jirae "
         "Night Fallen Brute Femme Vile Raptor Wood Reaper Wilder Jaki Haunt Vermin "
         "Tyrant Drake Ghost Wraith Foul Zoma Human").split()

LOCATIONS = {
    0x17D902: "Library", 0x17D922: "Yato", 0x17D9A2: "Worksite",
    0x17D9C2: "Hospital", 0x17DA02: "Ginza", 0x17DAE2: "Other",
    0x17DB22: "Police", 0x17DB42: "Inui", 0x17DC02: "Kitayama",
    0x17DC82: "MainHall", 0x17DD62: "Sewers", 0x17DE02: "MtKasagi",
    0x17DE82: "Kasagi", 0x17DF22: "Hikawa", 0x17E002: "Museum",
    0x17E0C2: "Toa TV", 0x17E1E2: "TV Tower", 0x17E482: "Chinatown",
    0x17E582: "Mansion", 0x17E762: "Mirage", 0x17E782: "Avici",
    0x17E7A2: "CityHall", 0x17E942: "Woods", 0x17E962: "Tomb",
}


def patch_fields(image, entries, font):
    # Expand draw_glyph_2's limit to include the spare cells of page 15.
    if struct.unpack_from("<I", image, 0xCA1C)[0] != 0x28E20672:
        raise ValueError("Unknown FONT16 renderer")
    struct.pack_into("<I", image, 0xCA1C, 0x28E20700)
    # Gouma-Den draws from a single vertical texture. Select a 256x256
    # FONT16 page per glyph instead, keeping the existing 12px advance.
    from city_map import _assemble
    if struct.unpack_from("<I", image, 0x79B18)[0] != 0x24150059:
        raise ValueError("Unknown Gouma-Den renderer")
    _assemble(image, 0x79B18, 0x79B20, """
        addiu $s3,$zero,6
        sw $s3,0x44($sp)
    """)
    _assemble(image, 0x79B30, 0x79B34, "srl $s5,$v1,8")
    _assemble(image, 0x79B40, 0x79B44, "andi $a2,$v1,0xf0")
    _assemble(image, 0x79B64, 0x79B68, "addiu $s5,$s5,9")
    _assemble(image, 0x79B70, 0x79B74, "sw $s5,0x40($sp)")
    # Keep the relocated jump in place. Advance the pointer in its delay slot.
    _assemble(image, 0x79B94, 0x79B9C, """
        j 0x79aa8
        addiu $s0,$s0,2
    """)
    _patch_gouma(image, font)
    names = {bytes(image[pos:pos+8]): name for pos, name in LOCATIONS.items()}
    for pos in range(0x17D902, 0x17EB02, 32):
        text = names[bytes(image[pos:pos+8])]
        if text == "Ginza":
            words = [font.glyph(chunk) for chunk in ("Gi", "nz", "a ")] + [0]
        elif text == "Chinatown":
            words = [font.glyph(chunk) for chunk in ("Chi","na","to","wn")]
        else:
            words = font.words(text, 4)
        struct.pack_into("<5H", image, pos, *words, 0)
    spells = {24: "Mudola", 28: "Megidolaon", 30: "Marin Karin", 32: "Shuff",
              49: "Mediarama", 50: "Mediarahan", 61: "Samarecarm",
              62: "Recarmdra", 64: "Tetrakarn", 65: "Makarakarn"}
    for index, text in spells.items():
        struct.pack_into(">8H", entries[5], 104*index+4, *font.words(text, 8))


def _patch_gouma(image, font):
    font.gouma = True
    for index, race in enumerate(RACES):
        for start, capacity in ((0x1C0CB8, 3), (0x1C0E48, 2)):
            label = race if capacity == 3 else race[:4]
            struct.pack_into(f"<{capacity}H", image, start + 8*index, *font.words(label, capacity))
    for offset, label in ((0x1C0798, "Compendium"), (0x1C07B8, "Register"), (0x1C07D8, "Summon")):
        words = font.words(label, (len(label)+1)//2) + [0x8000]
        struct.pack_into("<16H", image, offset, *words, *([0]*(16-len(words))))
    font.gouma = False
