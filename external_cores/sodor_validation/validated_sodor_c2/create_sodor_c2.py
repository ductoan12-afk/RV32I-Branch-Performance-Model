from pathlib import Path

root = Path.cwd()

base = root / "validated_sodor_c/source/rv32_5stage"

live = (
    root.parent /
    "chipyard/generators/riscv-sodor/"
    "src/main/scala/sodor/rv32_5stage"
)

dp = (base / "dpath.scala").read_text()
cp = (base / "cpath.scala").read_text()

# Ensure the live implementation is the validated C.

assert dp == (live / "dpath.scala").read_text()
assert cp == (live / "cpath.scala").read_text()


def replace_once(src, old, new):

    assert src.count(old) == 1, old

    return src.replace(old, new, 1)


# ====================================================
# 1. Datapath-to-control hazard signal
# ====================================================

dp = replace_once(
    dp,
    "val dec_br_aligned = Output(Bool())",
    """val dec_br_aligned = Output(Bool())
   val dec_br_mem_hazard = Output(Bool())"""
)


# ====================================================
# 2. Dedicated branch operands: EX / WB / RF
# ====================================================

old = """   // Compare the original forwarded ID operands.
   io.dat.dec_br_eq :=
      dec_op1_data === dec_rs2_data

   io.dat.dec_br_lt :=
      dec_op1_data.asSInt < dec_rs2_data.asSInt

   io.dat.dec_br_ltu :=
      dec_op1_data < dec_rs2_data"""

new = """   // SODOR_C2: dedicated branch operands without MEM bypass.

   def br_match(
      rs: UInt, rd: UInt, wen: Bool, valid: Bool
   ): Bool = {
      valid && wen && (rs =/= 0.U) && (rd === rs)
   }

   val br_rs1_ex = br_match(
      dec_rs1_addr, exe_reg_wbaddr,
      exe_reg_ctrl_rf_wen, exe_reg_valid
   )

   val br_rs2_ex = br_match(
      dec_rs2_addr, exe_reg_wbaddr,
      exe_reg_ctrl_rf_wen, exe_reg_valid
   )

   val br_rs1_mem = br_match(
      dec_rs1_addr, mem_reg_wbaddr,
      mem_reg_ctrl_rf_wen, mem_reg_valid
   )

   val br_rs2_mem = br_match(
      dec_rs2_addr, mem_reg_wbaddr,
      mem_reg_ctrl_rf_wen, mem_reg_valid
   )

   val br_rs1_wb = br_match(
      dec_rs1_addr, wb_reg_wbaddr,
      wb_reg_ctrl_rf_wen, wb_reg_valid
   )

   val br_rs2_wb = br_match(
      dec_rs2_addr, wb_reg_wbaddr,
      wb_reg_ctrl_rf_wen, wb_reg_valid
   )

   val dec_br_op1 = Wire(UInt(conf.xprlen.W))
   val dec_br_op2 = Wire(UInt(conf.xprlen.W))

   if (USE_FULL_BYPASSING)
   {
      // EX has priority over WB and RF.
      // MEM forwarding is deliberately absent.

      dec_br_op1 := MuxCase(rf_rs1_data, Seq(
         br_rs1_ex -> exe_alu_out,
         br_rs1_wb -> wb_reg_wbdata
      ))

      dec_br_op2 := MuxCase(rf_rs2_data, Seq(
         br_rs2_ex -> exe_alu_out,
         br_rs2_wb -> wb_reg_wbdata
      ))

      // Stall only when MEM holds the newest producer.
      // A matching EX producer supersedes MEM.

      io.dat.dec_br_mem_hazard :=
         (br_rs1_mem && !br_rs1_ex) ||
         (br_rs2_mem && !br_rs2_ex)
   }
   else
   {
      dec_br_op1 := dec_op1_data
      dec_br_op2 := dec_rs2_data

      io.dat.dec_br_mem_hazard := false.B
   }

   io.dat.dec_br_eq :=
      dec_br_op1 === dec_br_op2

   io.dat.dec_br_lt :=
      dec_br_op1.asSInt < dec_br_op2.asSInt

   io.dat.dec_br_ltu :=
      dec_br_op1 < dec_br_op2"""

dp = replace_once(dp, old, new)


# ====================================================
# 3. Move branch decode before stall logic
# ====================================================

a = cp.index("val dec_cond_branch =")
start = cp.rfind("\n", 0, a) + 1

b = cp.index("val dec_br_taken", a)
end = cp.rfind("\n", 0, b) + 1

branch_decode = cp[start:end]

cp = cp[:start] + cp[end:]

a = cp.index(
    "// Stall signal stalls instruction fetch"
)

start = cp.rfind("\n", 0, a) + 1

cp = cp[:start] + branch_decode + cp[start:]


# ====================================================
# 4. Add branch-only MEM interlock
# ====================================================

a = cp.index(
    "// Stall signal stalls instruction fetch"
)

start = cp.rfind("\n", 0, a) + 1

interlock = """   // SODOR_C2: branch-only MEM dependency interlock.
   val dec_br_mem_stall =
      io.dat.dec_valid &&
      cs_val_inst &&
      dec_cond_branch &&
      io.dat.dec_br_aligned &&
      !deckill &&
      io.dat.dec_br_mem_hazard

"""

cp = cp[:start] + interlock + cp[start:]

cp = replace_once(
    cp,
    "(exe_reg_is_csr)\n   }",
    "(exe_reg_is_csr) ||\n                dec_br_mem_stall\n   }"
)


# ====================================================
# 5. Save implementation
# ====================================================

(live / "dpath.scala").write_text(dp)
(live / "cpath.scala").write_text(cp)

print("SODOR_C2 source created successfully")
print("Modified: dpath.scala")
print("Modified: cpath.scala")
