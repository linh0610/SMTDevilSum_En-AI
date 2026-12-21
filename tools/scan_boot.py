import os
import re
import struct

EXT = r"C:\Users\linh0\.gemini\antigravity\scratch\smt_devil_sum_en\work\extracted"
boot = open(os.path.join(EXT, "BOOT.BIN"), "rb").read()

# Find ALL null-terminated UTF-8 strings containing Japanese characters inside BOOT.BIN
jp_re = re.compile(rb"(?:[\xe3-\xe9][\x80-\xbf]{2}|[\x20-\x7e]){2,}")
hits = []
for m in jp_re.finditer(boot):
    raw = m.group(0)
    try:
        s = raw.decode("utf-8")
    except UnicodeDecodeError:
        continue
    if any("\u3040" <= c <= "\u9fff" for c in s):
        hits.append((m.start(), s))

print(f"Total UTF-8 Japanese strings in BOOT.BIN: {len(hits)}")
for off, s in hits[:45]:
    print(f"  0x{off:06X}: {s!r}")

# Check for 0x12000 constants near eve_files / file loading code (MIPS lui/ori or addiu)
print("\n=== Searching BOOT.BIN for 0x00012000 (73728) references ===")
# In MIPS, lui $reg, 0x1 (0x3Cxx0001) followed by addiu/ori 0x2000 (0x24xx2000 or 0x34xx2000)
for i in range(0, len(boot) - 16, 4):
    w = struct.unpack_from("<I", boot, i)[0]
    if (w & 0xFFE0FFFF) == 0x3C000001:  # lui $rt, 1
        rt = (w >> 16) & 0x1F
        for j in range(1, 5):
            w2 = struct.unpack_from("<I", boot, i + j * 4)[0]
            if (w2 & 0xFFFF) == 0x2000 and ((w2 >> 26) in (9, 13)):  # addiu/ori with 0x2000
                print(f"  0x{i:06X}: lui r{rt},1 + @+{j*4}: 0x{w2:08X}")
