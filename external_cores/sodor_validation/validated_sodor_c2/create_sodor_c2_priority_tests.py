from pathlib import Path

out = Path("c2_priority_tests")
out.mkdir(exist_ok=True)

def addi(rd, rs1, imm):
    return (
        ((imm & 0xfff) << 20)
        | (rs1 << 15)
        | (rd << 7)
        | 0x13
    )

def beq(rs1, rs2):
    return (rs2 << 20) | (rs1 << 15) | 0x463

NOP   = 0x00000013
STORE = 0x0060a223
END   = 0x0000006f
WRONG = addi(6, 0, 99)

prefix = [
    0x000110b7,    # lui x1,0x11
    addi(6, 0, 42)
]

# Setup instructions, RS1, RS2, taken, stalls.

cases = {

    "NP01": (
        [addi(2,0,7), addi(2,0,0)],
        2, 0, 1, 0
    ),

    "NP02": (
        [addi(2,0,0), addi(2,0,7)],
        0, 2, 0, 0
    ),

    "NP03": (
        [addi(2,0,0), addi(2,0,7), NOP],
        2, 0, 0, 1
    ),

    "NP04": (
        [addi(2,0,7), addi(2,0,0), NOP],
        0, 2, 1, 1
    ),

    "MD01": (
        [addi(2,0,7), addi(3,0,7)],
        2, 3, 1, 2
    ),

    "MD02": (
        [addi(3,0,7), addi(2,0,7)],
        2, 3, 1, 2
    ),

    "NP05": (
        [
            0x0000a423,  # sw x0,8(x1)
            addi(2,0,7),
            0x0080a103   # lw x2,8(x1)
        ],
        2, 0, 1, 2
    ),

}

manifest = []

def save_test(name, words, indices, b, t, s, sig):

    n = len(indices)
    c = n + 4 + t + s

    (out / f"{name}.hex").write_text(
        "".join(f"{w:08x}\n" for w in words)
    )

    (out / f"{name}_expected_pc.txt").write_text(
        "".join(
            f"{0x10000 + 4*i:08x}\n"
            for i in indices
        )
    )

    manifest.append(
        f"{name} {len(words)} {n} "
        f"{b} {t} {s} {sig} {c}"
    )


for name, (setup, rs1, rs2, t, s) in cases.items():

    words = prefix + setup + [
        beq(rs1, rs2),
        WRONG,
        STORE,
        END
    ]

    indices = list(range(len(words)-1))

    if t:
        indices.remove(len(words)-3)

    sig = 42 if t else 99

    save_test(
        name, words, indices, 1, t, s, sig
    )


# Ordinary ALU instruction with MEM dependency.
# Must not inherit the branch-only interlock.

words = prefix + [
    addi(2,0,41),
    NOP,
    addi(6,2,1),
    STORE,
    END
]

save_test(
    "NB01",
    words,
    list(range(len(words)-1)),
    0, 0, 0, 42
)

assert len(manifest) == 8

(out / "manifest.txt").write_text(
    "\n".join(manifest) + "\n"
)

# Reuse the validated redirect testbench.

src = Path("tb_sodor_c_redirect.sv").read_text()

src = src.replace(
    "tb_sodor_c_redirect",
    "tb_sodor_c2_redirect"
)

src = src.replace(
    "SODOR_C_REDIRECT",
    "SODOR_C2_REDIRECT"
)

Path("tb_sodor_c2_redirect.sv").write_text(src)

print("Created 8 priority/dependency tests")
print("Created tb_sodor_c2_redirect.sv")
