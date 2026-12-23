"""Architecture parameters for the bounded five-stage RV32I prediction model.

No measured stall counts, target cycle counts, or clock frequencies are used.
FPGA redirect penalties are working parameters, subject to directed validation.
Age is measured from the producer's EX entry, at the consumer's current ID cycle.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Tuple


PRODUCER_TYPES = ("ALU", "LOAD", "LINK")
STAGES = ("EX", "MEM", "WB")


# Value on the actual selected forwarding bus,
# not just result production.
VALUE_TYPES = MappingProxyType({
    ("EX", "ID"): frozenset(("ALU",)),
    ("MEM", "ID"): frozenset(PRODUCER_TYPES),
    ("WB", "ID"): frozenset(PRODUCER_TYPES),
    ("MEM", "EX"): frozenset(("ALU",)),
    ("WB", "EX"): frozenset(PRODUCER_TYPES),
})


@dataclass(frozen=True)
class ArchitectureConfig:

    name: str
    branch_stage: str
    id_forwarding: Tuple[str, ...]
    branch_penalty: int

    jump_penalty: int = 3

    ex_forwarding: Tuple[str, ...] = ("MEM", "WB")

    rf_wb_bypass: bool = True

    common_load_use_guard: bool = True

    startup_overhead: int = None

    # ========================================================
    # Configuration validation
    # ========================================================

    def __post_init__(self):

        if self.branch_stage not in ("ID", "EX"):
            raise ValueError(
                "branch_stage must be ID or EX"
            )

        if any(s not in STAGES for s in self.id_forwarding):
            raise ValueError(
                "Invalid ID forwarding stage"
            )

        if any(
            s not in ("MEM", "WB")
            for s in self.ex_forwarding
        ):
            raise ValueError(
                "Invalid EX forwarding stage"
            )

        if self.branch_stage == "EX" and self.id_forwarding:
            raise ValueError(
                "EX-branch baseline has no branch forwarding to ID"
            )

        for n in (
            self.branch_penalty,
            self.jump_penalty
        ):
            if type(n) is not int or n < 0:
                raise ValueError(
                    "Penalties must be nonnegative integers"
                )

        if self.startup_overhead is not None and (
            type(self.startup_overhead) is not int
            or self.startup_overhead < 0
        ):
            raise ValueError(
                "Startup overhead must be nonnegative or None"
            )

    # ========================================================
    # Operand consumption stage
    # ========================================================

    def operand_use_stage(self, instruction):

        """For semantic source operands
        (store data is captured in EX).
        """

        return (
            self.branch_stage
            if instruction.is_branch
            else "EX"
        )

    # ========================================================
    # Forwarding configuration
    # ========================================================

    def forwarding_enabled(self, source, destination):

        if destination == "ID":
            return source in self.id_forwarding

        if destination == "EX":
            return source in self.ex_forwarding

        raise ValueError(
            "Unsupported destination stage"
        )

    def forwarding_ready(
        self,
        producer_type,
        source,
        destination
    ):

        if producer_type not in PRODUCER_TYPES:
            raise ValueError(
                "Invalid register-producing instruction type"
            )

        return (
            self.forwarding_enabled(
                source,
                destination
            )
            and producer_type in VALUE_TYPES.get(
                (source, destination),
                ()
            )
        )

    # ========================================================
    # Operand readiness
    # ========================================================

    def operand_ready(
        self,
        producer_type,
        age,
        use_stage
    ):

        """Readiness if consumer leaves ID now;
        producer is newest writer.

        ID use: current cycle.
        EX use: next cycle, with RF captured now.

        No per-operand latch while ID is held.

        RF writeback bypass is independent of
        dedicated branch forwarding.
        """

        if producer_type not in PRODUCER_TYPES:
            raise ValueError(
                "Invalid producer type"
            )

        if type(age) is not int or age < 0:
            raise ValueError(
                "Producer age must be a nonnegative integer"
            )

        if use_stage not in ("ID", "EX"):
            raise ValueError(
                "Unsupported operand use stage"
            )

        # Producer has completed WB
        if age >= 3:
            return True

        # Producer is currently in WB and
        # its value is available through RF bypass
        if age == 2 and self.rf_wb_bypass:
            return True

        # Operand consumed in ID
        if use_stage == "ID":
            return self.forwarding_ready(
                producer_type,
                STAGES[age],
                "ID"
            )

        # Operand consumed in EX.
        # Without RF bypass, a producer currently
        # in WB cannot supply the next EX cycle.
        if age == 2:
            return False

        return self.forwarding_ready(
            producer_type,
            STAGES[age + 1],
            "EX"
        )

    # ========================================================
    # Common load-use interlock
    # ========================================================

    def load_use_guard(
        self,
        producer_type,
        age
    ):

        return (
            self.common_load_use_guard
            and producer_type == "LOAD"
            and age == 0
        )

    # ========================================================
    # Control-hazard penalty
    # ========================================================

    def control_gap(
        self,
        instruction,
        taken=None
    ):

        if instruction.requires_special_timing:
            raise ValueError(
                "Special timing instruction outside model scope"
            )

        if instruction.is_branch:

            if type(taken) is not bool:
                raise ValueError(
                    "Conditional branch requires explicit bool outcome"
                )

            return (
                self.branch_penalty
                if taken
                else 0
            )

        if taken is not None:
            raise ValueError(
                "taken must be None for non-conditional branches"
            )

        return (
            self.jump_penalty
            if instruction.is_jump
            else 0
        )


# ============================================================
# Architecture configurations
# ============================================================

ARCHITECTURES = MappingProxyType({

    # Original configurations
    "A": ArchitectureConfig(
        "A", "EX", (), 3
    ),

    "C": ArchitectureConfig(
        "C", "ID", ("EX", "MEM", "WB"), 2
    ),

    "C1": ArchitectureConfig(
        "C1", "ID", ("MEM", "WB"), 2
    ),

    "C2": ArchitectureConfig(
        "C2", "ID", ("EX", "WB"), 2
    ),

    "C3": ArchitectureConfig(
        "C3", "ID", ("WB",), 2
    ),

    # NEW: Posedge RF without internal WB bypass
    "A_RF4": ArchitectureConfig(
        "A_RF4",
        "EX",
        (),
        3,
        rf_wb_bypass=False
    ),

    "C_RF4": ArchitectureConfig(
        "C_RF4", "ID", ("EX", "MEM", "WB"), 2,
        rf_wb_bypass=False
    ),

    "C3_RF4": ArchitectureConfig(
        "C3_RF4", "ID", ("WB",), 2,
        rf_wb_bypass=False
    ),
         "C1_RF4": ArchitectureConfig(
        "C1_RF4", "ID", ("MEM", "WB"), 2,
        rf_wb_bypass=False
    ),

    "C2_RF4": ArchitectureConfig(
        "C2_RF4", "ID", ("EX", "WB"), 2,
        rf_wb_bypass=False
    ),
})


# ============================================================
# Architecture lookup
# ============================================================

def get_architecture(name):

    try:
        return ARCHITECTURES[name.upper()]

    except KeyError:
        raise ValueError(
            f"Unknown CPU configuration: {name}"
        ) from None


# ============================================================
# Configuration inspection
# ============================================================

if __name__ == "__main__":

    print(
        "CPU     Branch  EX->ID MEM->ID WB->ID  "
        "BranchP JumpP"
    )

    for a in ARCHITECTURES.values():

        bits = [
            int(a.forwarding_enabled(s, "ID"))
            for s in STAGES
        ]

        print(
            f"{a.name:7} "
            f"{a.branch_stage:7} "
            f"{bits[0]:6} "
            f"{bits[1]:7} "
            f"{bits[2]:6} "
            f"{a.branch_penalty:8} "
            f"{a.jump_penalty:5}"
        )

    print(
        "\nBranch readiness at producer ages "
        "0,1,2,3 (EX,MEM,WB,RF):"
    )

    for a in ARCHITECTURES.values():

        values = [
            "".join(
                str(
                    int(
                        a.operand_ready(
                            q,
                            age,
                            a.branch_stage
                        )
                    )
                )
                for age in range(4)
            )
            for q in PRODUCER_TYPES
        ]

        print(
            f"{a.name:7} "
            f"ALU={values[0]} "
            f"LOAD={values[1]} "
            f"LINK={values[2]}"
        )

    print(
        "\nStartup overhead: not set; "
        "measure/derive separately for absolute prediction."
    )
