"""Read a correct-path RV32I instruction trace without timing data."""

import csv
import gzip
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

from rv32i_decoder import decode, DecodedInstruction


@dataclass(frozen=True)
class TraceEntry:

    index: int
    pc: int
    instruction: DecodedInstruction
    taken: Optional[bool] = None
    marker: str = "NONE"


def read_trace(path):

    entries = []

    opener = gzip.open if Path(path).suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as f:

        reader = csv.DictReader(f)

        if reader.fieldnames != [
            "index", "pc", "instr", "taken", "marker"
        ]:
            raise ValueError("Invalid trace header")

        for row in reader:

            try:

                index = int(row["index"])
                pc = int(row["pc"], 16)
                word = int(row["instr"], 16)

                d = decode(word)

                outcome = row["taken"].strip()
                marker = row["marker"].strip()

                # Instruction sequence validation
                if index != len(entries) + 1:
                    raise ValueError(
                        "Indices must start at 1 and be consecutive"
                    )

                # RV32I instruction alignment
                if not 0 <= pc <= 0xFFFFFFFF or pc % 4:
                    raise ValueError("Invalid RV32I PC")

                # Conditional branch outcome
                if d.is_branch:

                    if outcome not in ("0", "1"):
                        raise ValueError(
                            "Missing or invalid branch outcome"
                        )

                    taken = outcome == "1"

                else:

                    if outcome != "":
                        raise ValueError(
                            "Non-branch outcome must be empty"
                        )

                    taken = None

                # ROI marker validation
                if marker not in ("NONE", "START", "STOP"):
                    raise ValueError("Invalid ROI marker")

                if marker != "NONE" and d.mnemonic != "SW":
                    raise ValueError("ROI marker must be SW")

                # Reject unsupported timing instructions
                if d.requires_special_timing:
                    raise ValueError(
                        "Special timing instruction outside current scope"
                    )

                entries.append(
                    TraceEntry(
                        index, pc, d, taken, marker
                    )
                )

            except (ValueError, TypeError, AttributeError) as exc:

                raise ValueError(
                    f"CSV line {reader.line_num}: {exc}"
                ) from exc

    if not entries:
        raise ValueError("Empty instruction trace")

    # Expect either no markers or one START/STOP pair
    markers = [
        e.marker for e in entries
        if e.marker != "NONE"
    ]

    if markers not in ([], ["START", "STOP"]):
        raise ValueError(
            "Expected no markers or one START/STOP pair"
        )

    # Validate correct-path PC sequence
    for a, b in zip(entries, entries[1:]):

        d = a.instruction

        # JALR target requires register values
        if d.mnemonic == "JALR":
            continue

        if d.mnemonic == "JAL" or (d.is_branch and a.taken):

            expected = (a.pc + d.immediate) & 0xFFFFFFFF

        else:

            expected = (a.pc + 4) & 0xFFFFFFFF

        if b.pc != expected:

            raise ValueError(
                f"PC mismatch after instruction {a.index}"
            )

    return entries


if __name__ == "__main__":

    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    args = parser.parse_args()

    trace = read_trace(args.csv_file)

    for e in trace:

        d = e.instruction

        print(
            f"{e.index:4} "
            f"PC=0x{e.pc:08X} "
            f"{d.mnemonic:6} "
            f"RS={d.dependency_registers} "
            f"RD={d.rd} "
            f"TAKEN={e.taken} "
            f"MARKER={e.marker}"
        )

    print(f"Instructions: {len(trace)}")

    print(
        f"Branches: "
        f"{sum(e.instruction.is_branch for e in trace)}"
    )

    print(
        f"Taken: "
        f"{sum(e.taken is True for e in trace)}"
    )

