import sys
import random
from pathlib import Path

name = sys.argv[1]
J = int(sys.argv[2])
D = int(sys.argv[3])
H = int(sys.argv[4])

assert min(J, D, H) >= 0
assert J + D + H == 400

blocks = ["J"] * J + ["D"] * D + ["H"] * H

SEED = 0
random.Random(SEED).shuffle(blocks)

lines = [
    ".option norvc",
    ".option norelax",
    ".section .text",
    ".global _start",
    ".global trace_end",

    "_start:",
    "    lui  x12, 0x10000",
    "    addi x13, x0, 1",
    "    addi x14, x0, 2",
    "    sw   x0, 0(x12)",

    "    addi x2, x0, 7",
    "    addi x3, x0, 5",
    "    addi x4, x0, 20",
    "    addi x7, x0, 9",

    "    addi x20, x0, 0",
    "    addi x9, x0, 0",

    ".Ldata_addr:",
    "    auipc x10, %pcrel_hi(data_word)",
    "    addi x10, x10, %pcrel_lo(.Ldata_addr)",

    "    # START marker",
    "    sw x13, 20(x12)",

    "    # REGION OF INTEREST",
]


def filler(n):
    for _ in range(n):
        lines.append("    addi x20, x20, 1")


def branch_nt(rs1, rs2, label):
    lines.append(
        f"    beq {rs1}, {rs2}, {label}"
    )

    filler(1)

    lines.append(f"{label}:")


def branch_t(label):
    lines.append(
        f"    beq x0, x0, {label}"
    )

    # Wrong-path instruction
    lines.append("    addi x9, x9, 1")

    lines.append(f"{label}:")


retired = 0
branches = 0
taken = 0
fillers = 0

manifest = ["block,type"]

for i, kind in enumerate(blocks):

    nt = f"target_nt_{i}"
    t = f"target_t_{i}"

    manifest.append(f"{i},{kind}")

    lines.append(
        f"    # Block {i}: Type {kind}"
    )

    if kind == "J":

        # Joint operand availability
        lines.append("    add x5, x2, x3")
        lines.append("    sub x6, x4, x7")

        branch_nt("x5", "x6", nt)
        filler(1)

        branch_t(t)
        filler(4)

        fillers += 6

    elif kind == "D":

        # Data-hazard masking
        lines.append("    lw x5, 0(x10)")
        lines.append("    addi x6, x5, 1")

        branch_nt("x5", "x0", nt)
        filler(1)

        branch_t(t)
        filler(4)

        fillers += 6

    elif kind == "H":

        # Control-hazard masking
        lines.append("    add x5, x2, x3")

        branch_t(t)

        branch_nt("x5", "x0", nt)
        filler(6)

        fillers += 7

    retired += 10
    branches += 2
    taken += 1

assert retired == 4000
assert branches == 800
assert taken == 400
assert fillers == 6 * J + 6 * D + 7 * H

lines.extend([
    "    # STOP marker",
    "    sw x14, 20(x12)",

    "trace_end:",

    "    # Functional verification",
    f"    li x15, {fillers}",
    "    bne x20, x15, fail",
    "    bne x9, x0, fail",

    "pass:",
    "    addi x16, x0, 0xA5",
    "    sw   x16, 0(x12)",
    "    jal  x0, halt",

    "fail:",
    "    addi x16, x0, 0xE1",
    "    sw   x16, 0(x12)",

    "halt:",
    "    jal x0, halt",

    "    .balign 4",
    "data_word:",
    "    .word 9",
])

Path(name + ".S").write_text(
    "\n".join(lines) + "\n"
)

Path(name + "_blocks.csv").write_text(
    "\n".join(manifest) + "\n"
)

print("=" * 50)
print("MIXED HAZARD WORKLOAD")
print("=" * 50)

print("Program          :", name)
print("Seed             :", SEED)

print("Joint blocks     :", J)
print("Data blocks      :", D)
print("Control blocks   :", H)
print("Total blocks     :", len(blocks))

print("Retired          :", retired)
print("Branches         :", branches)
print("Taken            :", taken)
print("Not taken        :", branches - taken)

print("Branch rate      :", branches / retired * 100, "%")
print("Taken ratio      :", taken / branches * 100, "%")
print("Taken density    :", taken / retired * 100, "%")

print("Load instructions:", D)
print("ADDI fillers     :", fillers)
print("ROI static words :", retired + taken)

print("GENERATION: PASS")
