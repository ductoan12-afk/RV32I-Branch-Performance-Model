
import sys
from pathlib import Path

name = sys.argv[1]
branch_rate = int(sys.argv[2])
taken_ratio = int(sys.argv[3])

N = 4000

assert N * branch_rate % 100 == 0
B = N * branch_rate // 100

assert 0 < B <= N // 2
assert 0 <= taken_ratio <= 100
assert B * taken_ratio % 100 == 0

T = B * taken_ratio // 100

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
    "    addi x1, x0, 1",
    "    addi x5, x0, 0",
    "    addi x9, x0, 0",

    "    # START marker",
    "    sw x13, 20(x12)",

    "    # REGION OF INTEREST",
]

retired = 0
branches = 0
taken = 0
fillers = 0

for i in range(B):

    block_size = (
        (i + 1) * N // B
        - i * N // B
    )

    is_taken = (
        (i + 1) * T // B
        > i * T // B
    )

    label = f"target_{i}"

    lines.append(f"    # Block {i}")

    if is_taken:

        lines.append(
            f"    beq x0, x0, {label}"
        )

        # Wrong-path instruction
        lines.append("    addi x9, x0, 1")
        lines.append(f"{label}:")

        for _ in range(block_size - 1):
            lines.append("    addi x5, x5, 1")

        taken += 1

    else:

        lines.append(
            f"    beq x1, x0, {label}"
        )

        lines.append("    addi x5, x5, 1")
        lines.append(f"{label}:")

        for _ in range(block_size - 2):
            lines.append("    addi x5, x5, 1")

    retired += block_size
    branches += 1
    fillers += block_size - 1

assert retired == N
assert branches == B
assert taken == T
assert fillers == N - B

lines.extend([
    "    # STOP marker",
    "    sw x14, 20(x12)",

    "trace_end:",

    "    # Functional verification",
    f"    li x15, {N - B}",
    "    bne x5, x15, fail",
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
])

Path(name + ".S").write_text(
    "\n".join(lines) + "\n"
)

print("=" * 48)
print("SYNTHETIC BRANCH WORKLOAD")
print("=" * 48)
print("Program       :", name)
print("Retired       :", retired)
print("Branches      :", branches)
print("Taken         :", taken)
print("Not taken     :", branches - taken)
print("Fillers       :", fillers)
print("Branch rate   :", branches / N * 100, "%")
print("Taken ratio   :", taken / B * 100, "%")
print("Taken density :", taken / N * 100, "%")
print("ROI static words:", N + T)
print("GENERATION: PASS")
