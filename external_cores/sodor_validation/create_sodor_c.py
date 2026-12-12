from pathlib import Path

root = Path(
    "../chipyard/generators/riscv-sodor/"
    "src/main/scala/sodor/rv32_5stage"
)

baseline = Path(
    "baseline_sodor_a/source/rv32_5stage"
)

c = (baseline / "cpath.scala").read_text()
d = (baseline / "dpath.scala").read_text()


def replace_once(src, old, new):

    count = src.count(old)

    if count != 1:
        raise RuntimeError(
            f"Expected exactly one match, found {count}:\n{old}"
        )

    return src.replace(old, new, 1)


# =========================================================
# 1. CTLPATH - NEW ID REDIRECT OUTPUT
# =========================================================

c = replace_once(
    c,
    "   val exe_pc_sel = Output(UInt(2.W))",
    """   val exe_pc_sel = Output(UInt(2.W))
   val dec_br_redirect = Output(Bool())"""
)


# =========================================================
# 2. CTLPATH - ID BRANCH DECISION
# =========================================================

anchor = "   io.ctl.dec_stall  := stall"

new_logic = """
   // SODOR_C: early conditional branch resolution.

   val dec_cond_branch =
      (cs_br_type === BR_EQ)  ||
      (cs_br_type === BR_NE)  ||
      (cs_br_type === BR_LT)  ||
      (cs_br_type === BR_GE)  ||
      (cs_br_type === BR_LTU) ||
      (cs_br_type === BR_GEU)

   val dec_br_taken = MuxLookup(
      cs_br_type, false.B
   )(Seq(
      BR_EQ  -> io.dat.dec_br_eq,
      BR_NE  -> !io.dat.dec_br_eq,
      BR_LT  -> io.dat.dec_br_lt,
      BR_GE  -> !io.dat.dec_br_lt,
      BR_LTU -> io.dat.dec_br_ltu,
      BR_GEU -> !io.dat.dec_br_ltu
   ))

   // Preserve the original EX exception path for
   // misaligned branch targets.

   val dec_br_early =
      dec_cond_branch && io.dat.dec_br_aligned

   val dec_br_redirect =
      io.dat.dec_valid &&
      cs_val_inst &&
      dec_br_early &&
      dec_br_taken &&
      !stall &&
      !full_stall &&
      (ctrl_exe_pc_sel === PC_4) &&
      !io.ctl.pipeline_kill

   io.ctl.dec_br_redirect := dec_br_redirect

"""

c = replace_once(
    c,
    anchor,
    new_logic + anchor
)


# =========================================================
# 3. CTLPATH - PREVENT DUPLICATE EX REDIRECT
# =========================================================

c = replace_once(
    c,
    "   io.ctl.br_type    := cs_br_type",
    """   io.ctl.br_type    :=
      Mux(dec_br_early, BR_N, cs_br_type)"""
)


# =========================================================
# 4. CTLPATH - FLUSH IF, NOT CURRENT ID BRANCH
# =========================================================

c = replace_once(
    c,
    "   io.ctl.if_kill    := ifkill",
    """   io.ctl.if_kill    :=
      ifkill || dec_br_redirect"""
)


# =========================================================
# 5. DATPATH - ID COMPARISON OUTPUTS
# =========================================================

d = replace_once(
    d,
    "   val dec_valid   = Output(Bool())",
    """   val dec_valid   = Output(Bool())

   // SODOR_C: ID-stage branch comparison.
   val dec_br_eq      = Output(Bool())
   val dec_br_lt      = Output(Bool())
   val dec_br_ltu     = Output(Bool())
   val dec_br_aligned = Output(Bool())"""
)


# =========================================================
# 6. DATPATH - ID BRANCH TARGET WIRE
# =========================================================

d = replace_once(
    d,
    "   val if_pc_next          = Wire(UInt(32.W))",
    """   val if_pc_next          = Wire(UInt(32.W))
   val dec_br_target       = Wire(UInt(32.W))"""
)


# =========================================================
# 7. DATPATH - ID REDIRECT NEXT-PC SELECTION
# =========================================================

d = replace_once(
    d,
    "   // for a fencei, refetch the if_pc",
    """   // SODOR_C: redirect from ID only when
   // the original EX/exception path is inactive.

   when (io.ctl.dec_br_redirect)
   {
      if_pc_next := dec_br_target
   }

   // for a fencei, refetch the if_pc"""
)

d = replace_once(
    d,
    "   when (io.ctl.fencei && io.ctl.exe_pc_sel === PC_4 &&",
    """   when (io.ctl.fencei &&
          !io.ctl.dec_br_redirect &&
          io.ctl.exe_pc_sel === PC_4 &&"""
)


# =========================================================
# 8. DATPATH - TARGET CALCULATION AT ID
# =========================================================

d = replace_once(
    d,
    "   // Operand 2 Mux",
    """   // SODOR_C: conditional branch target at ID.
   dec_br_target := dec_reg_pc + imm_sbtype_sext

   io.dat.dec_br_aligned :=
      !dec_br_target(1, 0).orR

   // Operand 2 Mux"""
)


# =========================================================
# 9. DATPATH - REUSE EXISTING FORWARDED OPERANDS
# =========================================================

d = replace_once(
    d,
    "   io.dat.dec_inst   := dec_reg_inst",
    """   io.dat.dec_inst   := dec_reg_inst

   // Compare the original forwarded ID operands.
   io.dat.dec_br_eq :=
      dec_op1_data === dec_rs2_data

   io.dat.dec_br_lt :=
      dec_op1_data.asSInt < dec_rs2_data.asSInt

   io.dat.dec_br_ltu :=
      dec_op1_data < dec_rs2_data"""
)


# Write only after all source matches succeed.

(root / "cpath.scala").write_text(c)
(root / "dpath.scala").write_text(d)

print("SODOR_C source modification: SUCCESS")
print("Modified cpath.scala")
print("Modified dpath.scala")
