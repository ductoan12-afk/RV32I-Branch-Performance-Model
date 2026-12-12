import struct
import sys
from pathlib import Path

BASE = 0x80000000
SIZE = 65536

elf = Path(sys.argv[1])
output = Path(sys.argv[2])

raw = elf.read_bytes()

assert raw[:6] == b"\x7fELF\x01\x01", \
    "Expected ELF32 little-endian"

header = struct.unpack_from(
    "<16sHHIIIIIHHHHHH", raw
)

entry = header[4]
phoff = header[5]
phentsize = header[9]
phnum = header[10]

assert entry == BASE, hex(entry)

memory = bytearray(SIZE)

for i in range(phnum):

    ph = struct.unpack_from(
        "<8I", raw, phoff + i * phentsize
    )

    ptype, offset, vaddr, paddr, filesz, memsz, flags, align = ph

    if ptype != 1:
        continue

    assert BASE <= vaddr
    assert vaddr + memsz <= BASE + SIZE

    print(
        f"LOAD VMA=0x{vaddr:08x} "
        f"LMA=0x{paddr:08x} "
        f"FILESZ={filesz} MEMSZ={memsz}"
    )

    if filesz == 0:
        continue

    start = paddr - BASE
    end = start + filesz

    assert 0 <= start <= end <= SIZE
    assert offset + filesz <= len(raw)

    memory[start:end] = raw[offset:offset + filesz]

with output.open("w") as f:
    for i in range(0, SIZE, 4):
        word = int.from_bytes(
            memory[i:i+4], "little"
        )
        f.write(f"{word:08x}\n")

print(f"Entry: 0x{entry:08x}")
print(f"Created: {output}")
print(f"Memory size: {SIZE} bytes")
