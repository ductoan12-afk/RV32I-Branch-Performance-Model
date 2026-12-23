"""RV32I dependency decoder for the branch-performance prediction framework.

This module decodes instruction words, not register values, branch outcomes,
retirement timestamps or stalls.  FENCE/FENCE.I are recognized but require
separate timing rules before a model may accept them.  SYSTEM and extensions
outside the supported instruction set fail explicitly.
"""
from dataclasses import dataclass
from typing import Optional, Tuple


class DecodeError(ValueError):
    """Unsupported or invalid instruction encoding for this decoder."""


def sign_extend(value: int, bits: int) -> int:
    return (value ^ (1 << (bits - 1))) - (1 << (bits - 1))


@dataclass(frozen=True)
class DecodedInstruction:
    word: int
    mnemonic: str
    rs1: Optional[int] = None
    rs2: Optional[int] = None
    rd: Optional[int] = None
    producer_type: str = "NONE"
    immediate: Optional[int] = None
    is_branch: bool = False
    is_jump: bool = False
    requires_special_timing: bool = False

    @property
    def uses_rs1(self) -> bool:
        return self.rs1 is not None

    @property
    def uses_rs2(self) -> bool:
        return self.rs2 is not None

    @property
    def writes_register(self) -> bool:
        return self.rd is not None and self.rd != 0 and self.producer_type != "NONE"

    @property
    def source_registers(self) -> Tuple[int, ...]:
        """Semantic source operands, in RS1/RS2 order, including x0."""
        return tuple(r for r in (self.rs1, self.rs2) if r is not None)

    @property
    def dependency_registers(self) -> Tuple[int, ...]:
        """Nonzero semantic sources; duplicates retain operand identity."""
        return tuple(r for r in self.source_registers if r != 0)


def decode(word: int) -> DecodedInstruction:
    """Decode a 32-bit integer instruction, rejecting unsupported encodings."""
    if type(word) is not int or not 0 <= word <= 0xFFFFFFFF:
        raise DecodeError("Expected an unsigned 32-bit integer instruction")
    opcode = word & 0x7F
    rd = (word >> 7) & 31
    funct3 = (word >> 12) & 7
    rs1 = (word >> 15) & 31
    rs2 = (word >> 20) & 31
    funct7 = (word >> 25) & 127
    imm_i = sign_extend(word >> 20, 12)

    def fail(reason: str):
        raise DecodeError(f"0x{word:08X}: {reason}")

    if opcode == 0x33:  # OP
        names = {0: "ADD", 1: "SLL", 2: "SLT", 3: "SLTU", 4: "XOR",
                 5: "SRL", 6: "OR", 7: "AND"}
        if funct7 == 0:
            name = names[funct3]
        elif funct7 == 0x20 and funct3 in (0, 5):
            name = "SUB" if funct3 == 0 else "SRA"
        else:
            fail("unsupported OP funct7/funct3 (e.g. M extension)")
        return DecodedInstruction(word, name, rs1, rs2, rd, "ALU")

    if opcode == 0x13:  # OP-IMM
        names = {0: "ADDI", 2: "SLTI", 3: "SLTIU", 4: "XORI", 6: "ORI", 7: "ANDI"}
        if funct3 == 1 and funct7 == 0:
            name, imm = "SLLI", rs2
        elif funct3 == 5 and funct7 in (0, 0x20):
            name, imm = ("SRLI" if funct7 == 0 else "SRAI"), rs2
        elif funct3 in names:
            name, imm = names[funct3], imm_i
        else:
            fail("unsupported OP-IMM encoding")
        return DecodedInstruction(word, name, rs1=rs1, rd=rd,
                                  producer_type="ALU", immediate=imm)

    if opcode == 0x03:  # LOAD
        names = {0: "LB", 1: "LH", 2: "LW", 4: "LBU", 5: "LHU"}
        if funct3 not in names:
            fail("unsupported LOAD funct3")
        return DecodedInstruction(word, names[funct3], rs1=rs1, rd=rd,
                                  producer_type="LOAD", immediate=imm_i)

    if opcode == 0x23:  # STORE
        names = {0: "SB", 1: "SH", 2: "SW"}
        if funct3 not in names:
            fail("unsupported STORE funct3")
        imm = sign_extend(((word >> 25) << 5) | rd, 12)
        return DecodedInstruction(word, names[funct3], rs1=rs1, rs2=rs2,
                                  immediate=imm)

    if opcode == 0x63:  # BRANCH
        names = {0: "BEQ", 1: "BNE", 4: "BLT", 5: "BGE", 6: "BLTU", 7: "BGEU"}
        if funct3 not in names:
            fail("unsupported BRANCH funct3")
        imm = (((word >> 31) & 1) << 12) | (((word >> 7) & 1) << 11) | \
              (((word >> 25) & 0x3F) << 5) | (((word >> 8) & 0xF) << 1)
        return DecodedInstruction(word, names[funct3], rs1=rs1, rs2=rs2,
                                  immediate=sign_extend(imm, 13), is_branch=True)

    if opcode in (0x37, 0x17):  # LUI / AUIPC
        return DecodedInstruction(word, "LUI" if opcode == 0x37 else "AUIPC",
                                  rd=rd, producer_type="ALU",
                                  immediate=sign_extend(word & 0xFFFFF000, 32))

    if opcode == 0x6F:  # JAL
        imm = (((word >> 31) & 1) << 20) | (((word >> 12) & 0xFF) << 12) | \
              (((word >> 20) & 1) << 11) | (((word >> 21) & 0x3FF) << 1)
        return DecodedInstruction(word, "JAL", rd=rd, producer_type="LINK",
                                  immediate=sign_extend(imm, 21), is_jump=True)

    if opcode == 0x67:  # JALR
        if funct3 != 0:
            fail("unsupported JALR funct3")
        return DecodedInstruction(word, "JALR", rs1=rs1, rd=rd,
                                  producer_type="LINK", immediate=imm_i, is_jump=True)

    if opcode == 0x0F:  # MISC-MEM
        if funct3 == 0:
            # Dependency classification only; not a full fence semantics validator.
            return DecodedInstruction(word, "FENCE", requires_special_timing=True)
        if funct3 == 1:
            # Matches the RTL's FENCE.I opcode/funct3 detector (Zifencei).
            return DecodedInstruction(word, "FENCE.I", requires_special_timing=True)
        fail("unsupported MISC-MEM funct3")

    if opcode == 0x73:
        fail("SYSTEM/CSR/trap instructions outside current timing-model scope")
    fail("unsupported opcode (including non-RV32I extensions)")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("words", nargs="+", help="32-bit instruction words in hexadecimal")
    args = parser.parse_args()
    for value in args.words:
        try:
            d = decode(int(value, 16))
        except ValueError as exc:
            parser.error(str(exc))
        print(f"0x{d.word:08X} {d.mnemonic:8s} RS1={d.rs1!s:4s} RS2={d.rs2!s:4s} "
              f"RD={d.rd!s:4s} WRITE={int(d.writes_register)} TYPE={d.producer_type:4s} "
              f"BRANCH={int(d.is_branch)} JUMP={int(d.is_jump)} IMM={d.immediate} "
              f"SPECIAL_TIMING={int(d.requires_special_timing)}")
