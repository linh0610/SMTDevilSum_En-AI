"""English text layout for the city overview in the v0.2 executable."""
import struct

from build_psp import encode_char


def _literal(text):
    words = [encode_char(ch) for ch in text] if isinstance(text, str) else list(text)
    words.append(0xFFF2)
    if len(words) % 2:
        words.append(0)
    return ".byte " + ",".join(map(str, struct.pack(f"<{len(words)}H", *words)))


def _assemble(image, start, end, source):
    from keystone import Ks, KS_ARCH_MIPS, KS_MODE_MIPS32, KS_MODE_LITTLE_ENDIAN
    assembler = Ks(KS_ARCH_MIPS, KS_MODE_MIPS32 | KS_MODE_LITTLE_ENDIAN)
    data, _ = assembler.asm(".set noreorder\n" + source, addr=start)
    if len(data) > end - start:
        raise ValueError(f"Map text routine exceeds its space at {start:#x} ({len(data)} vs {end-start})")
    image[start:end] = bytes(data).ljust(end - start, b"\0")


def city_labels(font):
    from PIL import Image, ImageDraw, ImageFont
    labels = []
    for i, name in enumerate(("Asahi Park", "Rinkai Park", "Mt. Kasagi", "Yarai", "Chuo", "Hibarigaoka", "Hirasaki", "City Map")):
        ink = Image.new("L", (140, 16))
        ImageDraw.Draw(ink).text((0, -1), name, font=ImageFont.load_default(size=14), fill=255)
        width = ink.getbbox()[2]
        ink = ink.crop((0, 0, width, 16))
        ink.thumbnail((59, 16))
        line = Image.new("L", (60, 16))
        line.paste(ink, ((60-ink.width)//2, (16-ink.height)//2))
        words = []
        for cell in range(4):
            index = 7500 + i*4 + cell
            start = index * 128
            if any(font[start:start+128]):
                raise ValueError("City map glyph already used")
            for y in range(16):
                for x in range(15):
                    if line.getpixel((15*cell+x, y)) >= 94:
                        font[start+y*8+x//2] |= 9 << (4 if x%2 == 0 else 0)
            words.append(index)
        labels.append(words)
    return labels


def patch_map(image, labels=None):
    if labels is None:
        labels = [[encode_char(c) for c in name] for name in ("Asahi", "Park", "Peak", "Yrai", "Chuo", "Hill")]
    for i, label in enumerate(labels[1:6]):
        words = label + [0x8000]
        struct.pack_into("<5H", image, 0x1786C4 + i * 10, *words, *([0] * (5 - len(words))))

    if len(labels) == 8:
        # City and ward captions on the street view share a scratch buffer.
        for start, end, default, tiles in (
            (0xA379C, 0xA37EC, "平崎", labels[6]),
            (0xA3828, 0xA3874, "朝日", labels[0]),
        ):
            _assemble(image, start, end, f"""
                {"lw $v0,0($s0)" if start == 0xA379C else "lwl $v0,3($s0); lwr $v0,0($s0)"}
                lui $v1,{encode_char(default[1])}
                ori $v1,$v1,{encode_char(default[0])}
                lhu $t1,4($s0)
                xor $t2,$v0,$v1
                or $t2,$t2,$t1
                bal caption
                addiu $a0,$sp,0x30
                {_literal(tiles)}
            caption:
                move $s1,$a0
                sw $v0,0($a0)
                sh $t1,4($a0)
                addiu $v0,$zero,-14
                sh $v0,6($a0)
                movz $a0,$ra,$t2
            """)
        _assemble(image, 0xA3874, 0xA3884, """
            ori $a1,$zero,0x90
            ori $a2,$zero,0xe2
            ori $a3,$zero,9
            addiu $t0,$zero,-1
        """)

    # The first district is player-named. Translate the default on display so
    # Japanese saves work too. Preserve the loader's relocated pair at 4308/C.
    _assemble(image, 0xA42E4, 0xA4308, """
        add.s $f0,$f20,$f23
        trunc.w.s $f1,$f0
        mfc1 $a2,$f1
        ori $a3,$zero,9
        lw $v1,0x4a8($s2)
        bne $s3,$v1,done
        addiu $t0,$zero,-1
        lui $t0,0xff01
        ori $t0,$t0,0xefe3
    done:
    """)
    _assemble(image, 0xA4310, 0xA4380, f"""
        addiu $a0,$v0,0x22
        lhu $t3,0($a0)
        ori $v0,$zero,{encode_char('朝')}
        bne $t3,$v0,custom
        lhu $t2,2($a0)
        ori $v0,$zero,{encode_char('日')}
        bne $t2,$v0,custom
        lhu $t1,4($a0)
        bnez $t1,custom
        nop
        bal use_default
        ori $a1,$zero,{len(labels[0])}
        {_literal(labels[0])}
    use_default:
        b draw
        move $a0,$ra
    custom:
        lhu $v0,4($a0)
        addiu $a0,$sp,0x20
        sh $t3,0($a0)
        sh $t2,2($a0)
        sh $v0,4($a0)
        addiu $v0,$zero,-14
        sh $v0,6($a0)
        ori $a1,$zero,3
    draw:
        sll $a1,$a1,3
        subu $a1,$s6,$a1
    """)

    # Inline the default caption. Both calls below return into a function
    # which already saves/restores ra. Custom city names retain their glyphs.
    _assemble(image, 0xA44C4, 0xA4538, f"""
        lw $v0,0($s0)
        lui $v1,{encode_char('崎')}
        ori $v1,$v1,{encode_char('平')}
        bne $v0,$v1,custom
        lhu $v1,4($s0)
        bnez $v1,custom
        nop
        bal use_default
        nop
        {_literal(labels[7] if len(labels) == 8 else "City Map")}
    use_default:
        b draw
        move $a0,$ra
    custom:
        addiu $a0,$sp,0x90
        sw $v0,0($a0)
        lhu $v1,4($s0)
        sh $v1,4($a0)
        addiu $v0,$zero,-14
        sh $v0,6($a0)
    draw:
        ori $a1,$zero,0x54
        ori $a2,$zero,0xe2
        ori $a3,$zero,9
        addiu $t0,$zero,-1
    """)
    # The old delay slot stored a terminator in the custom-caption buffer.
    struct.pack_into("<I", image, 0xA453C, 0)
