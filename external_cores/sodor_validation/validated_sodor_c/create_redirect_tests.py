from pathlib import Path

out = Path("redirect_tests")
out.mkdir(exist_ok=True)

prefix = [
    0x000110b7,  # lui x1,0x11
    0x00700113,  # addi x2,x0,7
    0x00700193,  # addi x3,x0,7
    0x01000313,  # addi x6,x0,16
]

BEQ8  = 0x00310463
BEQ12 = 0x00310663

JAL8  = 0x0080006f
JAL12 = 0x00c0006f

WRONG = 0x06300313
GOOD  = 0x02a00313
STORE = 0x0060a223
END   = 0x0000006f

# Program, correct-path instruction indices,
# branches, taken branches, jumps.

cases = {

    "RP01": (
        prefix + [JAL8, BEQ12, GOOD, STORE, END],
        [0, 1, 2, 3, 4, 6, 7],
        0, 0, 1
    ),

    "RP02": (
        prefix + [
            0x000103b7,  # lui x7,0x10
            0x02038393,  # addi x7,x7,32
            0x00038067,  # jalr x0,0(x7)
            BEQ12,
            GOOD, STORE, END
        ],
        [0, 1, 2, 3, 4, 5, 6, 8, 9],
        0, 0, 1
    ),

    "RP03": (
        prefix + [BEQ8, JAL12, GOOD, STORE, END],
        [0, 1, 2, 3, 4, 6, 7],
        1, 1, 0
    ),

    "RP04": (
        prefix + [BEQ8, BEQ12, GOOD, STORE, END],
        [0, 1, 2, 3, 4, 6, 7],
        1, 1, 0
    ),

    "RP05": (
        prefix + [
            BEQ8, WRONG,
            BEQ8, WRONG,
            GOOD, STORE, END
        ],
        [0, 1, 2, 3, 4, 6, 8, 9],
        2, 2, 0
    ),
}

manifest = []

for name, (words, indices, b, t, j) in cases.items():

    n = len(indices)
    stalls = 0
    signature = 42
    cycles = n + 4 + t + 2*j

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
        f"{name} {len(words)} {n} {b} {t} "
        f"{stalls} {signature} {cycles}"
    )

(out / "manifest.txt").write_text(
    "\n".join(manifest) + "\n"
)

# Reuse existing SODOR_C dependency testbench.

src = Path("tb_sodor_c_dep.sv").read_text()

src = src.replace(
    "tb_sodor_c_dep", "tb_sodor_c_redirect"
)

src = src.replace(
    "SODOR_C_DEP", "SODOR_C_REDIRECT"
)

changes = {

    "integer expected_n;":
        """integer expected_n;
    integer expected_branches;
    integer expected_words;""",

    "$readmemh(":
        """if (!$value$plusargs("B=%d", expected_branches))
            $fatal(1, "Missing B");

        if (!$value$plusargs("WORDS=%d", expected_words))
            $fatal(1, "Missing WORDS");

        $readmemh(""",

    "expected_n + expected_taken":
        "expected_words - 1",

    "(branches == 1)":
        "(branches == expected_branches)",
}

for old, new in changes.items():

    assert src.count(old) == 1, old
    src = src.replace(old, new, 1)

# Observe actual EX-jump / ID-branch overlap.

anchor = "    integer cycles       = 0;"

monitor = """
    always @(posedge clock) begin

        if (!reset &&
            dut.d.exe_reg_valid &&
            (dut.d.exe_reg_inst[6:0] == 7'h6f ||
             dut.d.exe_reg_inst[6:0] == 7'h67) &&
            dut.d.dec_reg_valid &&
            dut._d_io_dat_dec_inst[6:0] == 7'h63) begin

            $display("EX_JUMP_ID_BRANCH");

            if (dut._c_io_ctl_dec_br_redirect)
                $fatal(1, "Wrong redirect priority");

        end

    end

"""

assert src.count(anchor) == 1

src = src.replace(
    anchor, monitor + anchor, 1
)

Path("tb_sodor_c_redirect.sv").write_text(src)

print("Created 5 redirect tests")
print("Created tb_sodor_c_redirect.sv")
