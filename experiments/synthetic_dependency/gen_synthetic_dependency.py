
import sys
from pathlib import Path

name = sys.argv[1]
dep_ratio = int(sys.argv[2])

N = 4000
B = 800
T = 400

assert 0 <= dep_ratio <= 100
assert B * dep_ratio % 100 == 0

D = B * dep_ratio // 100

# Balance dependent branches between Taken and Not Taken
assert D % 2 == 0

pairs = B // 2
dep_pairs = D // 2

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

    "    addi x1, x0, 12",
    "    addi x2, x0, 7",
    "    addi x3, x0, 5",
    "    addi x6, x0, 0",
    "    addi x9, x0, 0",

    "    # START marker",
    "    sw x13, 20(x12)",

    "    # REGION OF INTEREST",
]

retired = 0
branches = 0
taken = 0
dependent = 0
dependent_taken = 0
dependent_not_taken = 0
fillers = 0

for i in range(B):

    pair = i // 2

    is_dependent = (
        (pair + 1) * dep_pairs // pairs
        > pair * dep_pairs // pairs
    )

    # Alternate Not Taken and Taken
    is_taken = (i % 2 == 1)

    rs1 = "x5" if is_dependent else "x1"
    label = f"target_{i}"

    lines.append(
        f"    # Block {i}: "
        f"{'DEP' if is_dependent else 'IND'} "
        f"{'T' if is_taken else 'NT'}"
    )

    # Same producer instruction in all workloads
    lines.append("    add x5, x2, x3")

    if is_taken:

        lines.append(
            f"    bne {rs1}, x0, {label}"
        )

        # Must not retire
        lines.append("    addi x9, x0, 1")

        lines.append(f"{label}:")

        for _ in range(3):
            lines.append("    addi x6, x6, 1")

        taken += 1

    else:

        lines.append(
            f"    beq {rs1}, x0, {label}"
        )

        lines.append("    addi x6, x6, 1")
        lines.append(f"{label}:")

        for _ in range(2):
            lines.append("    addi x6, x6, 1")

    if is_dependent:

        dependent += 1

        if is_taken:
            dependent_taken += 1
        else:
            dependent_not_taken += 1

    retired += 5
    branches += 1
    fillers += 3

assert retired == N
assert branches == B
assert taken == T
assert dependent == D
assert dependent_taken == D // 2
assert dependent_not_taken == D // 2
assert fillers == 2400

lines.extend([
    "    # STOP marker",
    "    sw x14, 20(x12)",

    "trace_end:",

    "    # Functional verification",
    f"    li x15, {fillers}",
    "    bne x6, x15, fail",
    "    bne x9, x0, fail",
    "    bne x5, x1, fail",

    "pass:",
    "    addi x16, x0, 0xA5",
    "    sw x16, 0(x12)",
    "    jal x0, halt",

    "fail:",
    "    addi x16, x0, 0xE1",
    "    sw x16, 0(x12)",

    "halt:",
    "    jal x0, halt",
])

Path(name + ".S").write_text(
    "\n".join(lines) + "\n"
)

print("=" * 50)
print("SYNTHETIC DEPENDENCY WORKLOAD")
print("=" * 50)

print("Program             :", name)
print("Retired             :", retired)
print("Branches            :", branches)
print("Taken               :", taken)
print("Not taken           :", branches - taken)

print("Dependent branches  :", dependent)
print("Independent branches:", branches - dependent)
print("Dependent taken     :", dependent_taken)
print("Dependent not taken :", dependent_not_taken)

print("Branch rate         :", B / N * 100, "%")
print("Taken ratio         :", T / B * 100, "%")
print("Taken density       :", T / N * 100, "%")
print("Dependency ratio    :", D / B * 100, "%")

print("ADD instructions    :", B)
print("ADDI fillers        :", fillers)
print("ROI static words    :", N + T)

print("GENERATION: PASS")
