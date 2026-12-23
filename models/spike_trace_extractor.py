
"""
Spike commit log -> RV32I instruction trace.

Supported modes:
    1. PC-bounded trace without markers.
    2. PC-bounded trace with MMIO START/STOP markers.

CSV format:
    index,pc,instr,taken,marker
"""

import argparse
import csv
import re
from pathlib import Path


MASK32 = 0xFFFFFFFF

PERF_CTRL_ADDR = 0x10000014
PERF_START_VALUE = 1
PERF_STOP_VALUE = 2


COMMIT_RE = re.compile(
    r"^\s*core\s+(\d+):\s+([0-3])\s+"
    r"(0x[0-9a-fA-F]+)\s+"
    r"\((0x[0-9a-fA-F]+)\)(.*)$"
)

REG_WRITE_RE = re.compile(
    r"\bx(\d+)\s+(0x[0-9a-fA-F]+)\b"
)

MEM_WRITE_RE = re.compile(
    r"\bmem\s+(0x[0-9a-fA-F]+)"
    r"\s+(0x[0-9a-fA-F]+)\b"
)


# ============================================================
# 1. RV32I BRANCH DECODING
# ============================================================

def is_branch(instr):

    return (instr & 0x7F) == 0x63


def is_sw(instr):

    opcode = instr & 0x7F
    funct3 = (instr >> 12) & 0x7

    return opcode == 0x23 and funct3 == 0x2


def signed32(value):

    value &= MASK32

    if value & 0x80000000:
        return value - 0x100000000

    return value


def branch_immediate(instr):

    imm = (
        (((instr >> 31) & 0x1) << 12)
        | (((instr >> 7) & 0x1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1)
    )

    if imm & 0x1000:
        imm -= 0x2000

    return imm


# ============================================================
# 2. EVALUATE BRANCH FROM REGISTER VALUES
# ============================================================

def evaluate_branch(instr, registers):

    rs1 = (instr >> 15) & 0x1F
    rs2 = (instr >> 20) & 0x1F
    funct3 = (instr >> 12) & 0x7

    if funct3 not in (0, 1, 4, 5, 6, 7):

        raise ValueError(
            f"Unsupported branch funct3: {funct3}"
        )

    a = registers[rs1]
    b = registers[rs2]

    if a is None or b is None:
        return None

    # BEQ
    if funct3 == 0:
        return int(a == b)

    # BNE
    if funct3 == 1:
        return int(a != b)

    # BLT
    if funct3 == 4:
        return int(signed32(a) < signed32(b))

    # BGE
    if funct3 == 5:
        return int(signed32(a) >= signed32(b))

    # BLTU
    if funct3 == 6:
        return int(a < b)

    # BGEU
    if funct3 == 7:
        return int(a >= b)


# ============================================================
# 3. RESOLVE BRANCH FROM NEXT EXECUTED PC
# ============================================================

def resolve_branch(pc, instr, next_pc, evaluated):

    target = (
        pc + branch_immediate(instr)
    ) & MASK32

    fallthrough = (pc + 4) & MASK32

    # Ambiguous branch: target == PC + 4.
    if target == fallthrough:

        if next_pc != target:

            raise ValueError(
                f"Invalid next PC after branch at "
                f"0x{pc:08X}"
            )

        if evaluated is None:

            raise ValueError(
                f"Ambiguous branch outcome at "
                f"0x{pc:08X}: register values unavailable"
            )

        return evaluated

    if next_pc == target:

        taken = 1

    elif next_pc == fallthrough:

        taken = 0

    else:

        raise ValueError(
            f"Invalid branch transition:\n"
            f"  PC          = 0x{pc:08X}\n"
            f"  Target      = 0x{target:08X}\n"
            f"  Fallthrough = 0x{fallthrough:08X}\n"
            f"  Actual next = 0x{next_pc:08X}"
        )

    # Check consistency with architectural register state.
    if evaluated is not None and taken != evaluated:

        raise ValueError(
            f"Branch outcome mismatch at "
            f"0x{pc:08X}: "
            f"PC-based={taken}, "
            f"register-based={evaluated}"
        )

    return taken


# ============================================================
# 4. REGISTER STATE TRACKING
# ============================================================

def update_registers(registers, tail):

    for match in REG_WRITE_RE.finditer(tail):

        rd = int(match.group(1))
        value = int(match.group(2), 16) & MASK32

        if not 0 <= rd < 32:

            raise ValueError(
                f"Invalid register index: {rd}"
            )

        if rd != 0:

            registers[rd] = value

    registers[0] = 0


# ============================================================
# 5. MMIO MARKER DETECTION
# ============================================================

def detect_marker(instr, tail):

    # FPGA markers require a full-word SW.
    if not is_sw(instr):
        return "NONE"

    # Spike store commit format:
    # mem <address> <value>

    for match in MEM_WRITE_RE.finditer(tail):

        address = int(match.group(1), 16)
        value = int(match.group(2), 16)

        if address != PERF_CTRL_ADDR:
            continue

        if value == PERF_START_VALUE:
            return "START"

        if value == PERF_STOP_VALUE:
            return "STOP"

    return "NONE"


# ============================================================
# 6. TRACE EXTRACTION
# ============================================================

def extract_trace(
    input_path,
    output_path,
    start_pc,
    stop_pc,
    hart=0,
    markers=False,
):

    input_path = Path(input_path)
    output_path = Path(output_path)

    if input_path.resolve() == output_path.resolve():

        raise ValueError(
            "Input and output files must differ"
        )

    if start_pc == stop_pc:

        raise ValueError(
            "START and STOP addresses must differ"
        )

    for pc in (start_pc, stop_pc):

        if not 0 <= pc <= MASK32 or pc % 4:

            raise ValueError(
                f"Invalid RV32I PC: 0x{pc:X}"
            )

    registers = [None] * 32
    registers[0] = 0

    started = False
    stopped = False
    pending = None

    # Entire CSV trace.
    trace_count = 0

    # Measurement region.
    retired = 0
    branches = 0
    taken_count = 0

    prefix_count = 0
    suffix_count = 0

    marker_start_count = 0
    marker_stop_count = 0

    roi_active = False

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temp_path = output_path.with_name(
        output_path.name + ".tmp"
    )

    try:

        with input_path.open(
            "r",
            encoding="utf-8",
        ) as fin, temp_path.open(
            "w",
            newline="",
            encoding="utf-8",
        ) as fout:

            writer = csv.writer(fout)

            writer.writerow([
                "index",
                "pc",
                "instr",
                "taken",
                "marker",
            ])

            for line_number, line in enumerate(fin, 1):

                match = COMMIT_RE.match(line)

                if match is None:

                    if started and line.strip():

                        raise ValueError(
                            f"Unexpected log line "
                            f"{line_number}: "
                            f"{line.strip()}"
                        )

                    continue

                core = int(match.group(1))

                if core != hart:
                    continue

                pc = int(match.group(3), 16)
                instr = int(match.group(4), 16)
                tail = match.group(5)

                # Exclude Spike boot ROM but retain its
                # architectural register writes.
                if not started:

                    if pc != start_pc:

                        update_registers(
                            registers,
                            tail,
                        )

                        continue

                    started = True

                # ============================================
                # Finalize previous committed instruction.
                # ============================================

                if pending is not None:

                    (
                        prev_pc,
                        prev_instr,
                        evaluated,
                        prev_marker,
                    ) = pending

                    branch_taken = ""

                    if is_branch(prev_instr):

                        branch_taken = resolve_branch(
                            prev_pc,
                            prev_instr,
                            pc,
                            evaluated,
                        )

                    trace_count += 1

                    writer.writerow([
                        trace_count,
                        f"0x{prev_pc:08X}",
                        f"0x{prev_instr:08X}",
                        branch_taken,
                        prev_marker,
                    ])

                    # ========================================
                    # Marker-aware ROI accounting.
                    # START and STOP are excluded from ROI.
                    # ========================================

                    if not markers:

                        count_in_roi = True

                    elif prev_marker == "START":

                        if marker_start_count != 0:

                            raise ValueError(
                                "Duplicate START marker"
                            )

                        marker_start_count += 1
                        roi_active = True

                        count_in_roi = False

                    elif prev_marker == "STOP":

                        if not roi_active:

                            raise ValueError(
                                "STOP marker without "
                                "active START"
                            )

                        marker_stop_count += 1
                        roi_active = False

                        count_in_roi = False

                    elif roi_active:

                        count_in_roi = True

                    else:

                        count_in_roi = False

                        if marker_start_count == 0:

                            prefix_count += 1

                        else:

                            suffix_count += 1

                    if count_in_roi:

                        retired += 1

                        if is_branch(prev_instr):

                            branches += 1
                            taken_count += branch_taken

                    pending = None

                # End of captured program.
                # The stop_pc instruction itself is excluded.
                if pc == stop_pc:

                    stopped = True
                    break

                # Validate RV32I instruction format.
                if (
                    not 0 <= pc <= MASK32
                    or pc % 4
                    or not 0 <= instr <= MASK32
                    or (instr & 0x3) != 0x3
                    or (instr & 0x1F) == 0x1F
                ):

                    raise ValueError(
                        f"Invalid instruction at line "
                        f"{line_number}: "
                        f"PC=0x{pc:08X}, "
                        f"instr=0x{instr:08X}"
                    )

                evaluated = None

                if is_branch(instr):

                    evaluated = evaluate_branch(
                        instr,
                        registers,
                    )

                marker = "NONE"

                if markers:

                    marker = detect_marker(
                        instr,
                        tail,
                    )

                pending = (
                    pc,
                    instr,
                    evaluated,
                    marker,
                )

                # Apply committed register writes.
                update_registers(
                    registers,
                    tail,
                )

            # ================================================
            # End-of-trace validation.
            # ================================================

            if not started:

                raise ValueError(
                    f"START PC 0x{start_pc:08X} "
                    f"not found"
                )

            if not stopped:

                raise ValueError(
                    f"STOP PC 0x{stop_pc:08X} "
                    f"not found; trace incomplete"
                )

            if markers:

                if marker_start_count != 1:

                    raise ValueError(
                        "Expected exactly one START marker"
                    )

                if marker_stop_count != 1:

                    raise ValueError(
                        "Expected exactly one STOP marker"
                    )

                if roi_active:

                    raise ValueError(
                        "Measurement region not closed"
                    )

            if retired == 0:

                raise ValueError("Empty trace")

        temp_path.replace(output_path)

    except Exception:

        temp_path.unlink(missing_ok=True)
        raise

    # ========================================================
    # Extraction summary.
    # ========================================================

    not_taken = branches - taken_count

    print("=" * 56)
    print("SPIKE TRACE EXTRACTION")
    print("=" * 56)

    print(f"Input         : {input_path}")
    print(f"Output        : {output_path}")
    print(f"Hart          : {hart}")

    print(
        f"Mode          : "
        f"{'MMIO MARKERS' if markers else 'PC BOUNDED'}"
    )

    print(f"Start PC      : 0x{start_pc:08X}")
    print(f"Stop PC       : 0x{stop_pc:08X}")

    print("-" * 56)

    print(f"Trace entries : {trace_count}")

    if markers:

        print(f"Prefix        : {prefix_count}")
        print(f"START markers : {marker_start_count}")
        print(f"STOP markers  : {marker_stop_count}")
        print(f"Suffix        : {suffix_count}")

    print(f"Retired       : {retired}")
    print(f"Branches      : {branches}")
    print(f"Taken         : {taken_count}")
    print(f"Not taken     : {not_taken}")

    print(
        f"Branch rate   : "
        f"{100 * branches / retired:.6f}%"
    )

    if branches:

        print(
            f"Taken ratio   : "
            f"{100 * taken_count / branches:.6f}%"
        )

    print(
        f"Taken density : "
        f"{100 * taken_count / retired:.6f}%"
    )

    print("-" * 56)
    print("TRACE EXTRACTION: PASS")
    print("=" * 56)


# ============================================================
# 7. COMMAND-LINE INTERFACE
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Extract RV32I trace from Spike logs"
    )

    parser.add_argument("input")
    parser.add_argument("output")

    parser.add_argument(
        "--start-pc",
        required=True,
        type=lambda x: int(x, 0),
    )

    parser.add_argument(
        "--stop-pc",
        required=True,
        type=lambda x: int(x, 0),
    )

    parser.add_argument(
        "--hart",
        type=int,
        default=0,
    )

    parser.add_argument(
        "--markers",
        action="store_true",
        help="Enable MMIO START/STOP marker detection",
    )

    args = parser.parse_args()

    try:

        extract_trace(
            args.input,
            args.output,
            args.start_pc,
            args.stop_pc,
            args.hart,
            args.markers,
        )

    except (OSError, ValueError) as exc:

        parser.exit(
            1,
            f"TRACE EXTRACTION FAILED: {exc}\n"
        )


if __name__ == "__main__":

    main()
