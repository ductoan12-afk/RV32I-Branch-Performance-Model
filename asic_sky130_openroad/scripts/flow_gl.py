"""Core-only SKY130 HD flow that writes the post-global-route netlist and database for activity-based power: Yosys synthesis + OpenROAD floorplan/place/CTS/global route + OpenSTA.

Usage: python3 flow.py <cpu> <period_ns> <workdir> <eda_prefix> [util] [t_in_ns] [t_setup_ns]
Writes <workdir>/<cpu>/... and prints a one-line summary.
"""
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = "/home/claude/ductoan12-afk/rv32i-branch-performance-model/rtl/fpga"
PL = "/home/claude/pdk/orfs/flow/platforms/sky130hd"
LIB = PL + "/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
DONT = "*lpflow* *probe* *clkbuf* *_0 *dlygate* *dlymetal* *clkdlybuf*"
CORE = {"riscv_pipelined.sv", "Controller.sv", "Hazard_Unit.sv", "Register_file.sv", "alu.sv", "Alu_decoder.sv",
        "Main_decoder.sv", "Branch_Comparator.sv", "adder.sv", "extend.sv", "mux2.sv", "mux3.sv", "mux4.sv",
        "reg_ex_mem.sv", "reg_id_ex.sv", "reg_if_id.sv", "reg_mem_wb.sv"}


def files(cpu):
    d = {}
    for f in glob.glob(f"{ROOT}/CPU_{cpu}/**/*.sv", recursive=True):
        if "/sim_1/" not in f and "/ip/" not in f:
            d.setdefault(os.path.basename(f), f)
    return d


def synth(cpu, W, E):
    d = f"{W}/{cpu}"; fs = files(cpu); os.makedirs(d + "/src", exist_ok=True)
    srcs = []
    for b in sorted(CORE):
        if b in fs:
            shutil.copy(fs[b], f"{d}/src/{b}"); srcs.append(f"{d}/src/{b}")
    du = " ".join(f"-dont_use {x}" for x in DONT.split())
    lines = [f"read_verilog -sv {s}" for s in srcs] + [
        f"read_verilog {d}/cpu_core.v", "hierarchy -check -top cpu_core", "synth -flatten -top cpu_core",
        f"dfflibmap -liberty {LIB}", "opt",
        f"abc {du} -liberty {LIB} -script +strash;dch,-f;map;topo;buffer,-p;upsize;dnsize", "opt_clean -purge",
        "setundef -zero", "hilomap -singleton -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO",
        "splitnets -ports", "insbuf -buf sky130_fd_sc_hd__buf_4 A X", "opt_clean -purge",
        f"tee -q -o {d}/synth_stat.txt stat -liberty {LIB}",
        f"write_verilog -noattr -noexpr -nohex -nodec {d}/netlist.v"]
    open(d + "/synth.ys", "w").write("\n".join(lines) + "\n")
    r = subprocess.run([E + "/bin/yosys", "-q", "-l", d + "/yosys.log", "-s", d + "/synth.ys"],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])


TCL = r"""
read_lef {PL}/lef/sky130_fd_sc_hd.tlef
read_lef {PL}/lef/sky130_fd_sc_hd_merged.lef
read_liberty {LIB}
read_verilog {D}/netlist.v
link_design cpu_core
create_clock -name clk -period {P} [get_ports clk]
# SRAM interface model: dout valid {TIN} ns after the rising edge; address/data/control setup {TSU} ns.
set_input_delay {TIN} -clock clk [get_ports {{InstrF* ReadDataM*}}]
set mem_out [get_ports {{PCF* StallF ALUResultE* funct3E* ALUresultM* WriteDataM* mem_writeM funct3M*}}]
set_output_delay {TSU} -clock clk $mem_out
# PCNextF, ZeroE, LessE and branchE drive no memory in the SoC (monitors only): left unconstrained.
set_load 0.005 [all_outputs]
set_false_path -from [get_ports reset]
set_driving_cell -lib_cell sky130_fd_sc_hd__buf_4 [delete_from_list [all_inputs] [get_ports clk]]
initialize_floorplan -utilization {U} -aspect_ratio 1 -core_space 2 -site unithd
source {PL}/make_tracks.tcl
# power grid omitted: with met1 rails and met4/met5 straps global routing fails on congestion at 25-30 % utilization
place_pins -hor_layers met3 -ver_layers met2
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1 -endcap_master sky130_fd_sc_hd__decap_3


source {PL}/setRC.tcl
global_placement -density 0.60
estimate_parasitics -placement
repair_design
detailed_placement
clock_tree_synthesis -root_buf sky130_fd_sc_hd__clkbuf_16 -buf_list sky130_fd_sc_hd__clkbuf_4 -sink_clustering_enable
set_propagated_clock [all_clocks]
estimate_parasitics -placement
repair_timing -setup
repair_timing -hold
detailed_placement
check_placement -verbose
set_global_routing_layer_adjustment met1-met5 0.2
set_routing_layers -signal met1-met5 -clock met3-met5
global_route
estimate_parasitics -global_routing
puts "GRT_BEGIN"
report_worst_slack -max
puts "GRT_END"
write_verilog {D}/final.v
write_db {D}/final.odb
set_power_activity -input -activity 0.1
puts "RESULT_BEGIN"
report_wns
report_tns
report_worst_slack -max
report_worst_slack -min
report_checks -path_delay max -group_count 1 -fields {{slew cap}} -format full_clock_expanded
report_checks -from [all_registers -clock_pins] -to [all_registers -data_pins] -path_delay max
report_design_area
report_power
puts "RESULT_END"
"""


def pnr(cpu, P, W, E, U=30, TIN=0.0, TSU=0.0):
    d = f"{W}/{cpu}"
    tcl = TCL.format(PL=PL, LIB=LIB, D=d, P=P, U=U, TIN=TIN, TSU=TSU, PDN="/home/claude/out/asic_dr/pdn_core.tcl", RCX="/home/claude/pdk/orfs/flow/platforms/sky130hs/rcx_patterns.rules")
    open(f"{d}/pnr.tcl", "w").write(tcl)
    r = subprocess.run([E + "/bin/openroad", "-no_init", "-exit", f"{d}/pnr.tcl"],
                       capture_output=True, text=True, timeout=7200)
    open(f"{d}/pnr.log", "w").write(r.stdout + "\n" + r.stderr)
    return r.stdout


def summarize(out, P):
    res = out[out.find("RESULT_BEGIN"):]
    wns = re.search(r"wns\s+(-?[0-9.]+)", res)
    ws = re.search(r"worst slack\s+(-?[0-9.]+)", res)
    area = re.search(r"Design area\s+([0-9.]+)\s+u\^2\s+([0-9.]+)% utilization", res)
    pw = re.search(r"^Total\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)\s+([0-9.eE+-]+)", res, re.M)
    slacks = re.findall(r"(-?[0-9.]+)\s+slack \((?:MET|VIOLATED)\)", res)
    slack = float(ws.group(1)) if ws else (float(slacks[0]) if slacks else float("nan"))
    r2r = float(slacks[-1]) if slacks else float("nan")
    return dict(period=P, worst_slack=slack, fmax=1000.0 / (P - slack), r2r_slack=r2r,
                fmax_r2r=1000.0 / (P - r2r) if r2r == r2r else float("nan"),
                area=float(area.group(1)) if area else float("nan"),
                util=float(area.group(2)) if area else float("nan"),
                p_internal=float(pw.group(1)) if pw else float("nan"),
                p_switch=float(pw.group(2)) if pw else float("nan"),
                p_leak=float(pw.group(3)) if pw else float("nan"),
                p_total=float(pw.group(4)) if pw else float("nan"))


if __name__ == "__main__":
    cpu, P, W, E = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
    U = int(sys.argv[5]) if len(sys.argv) > 5 else 30
    TIN = float(sys.argv[6]) if len(sys.argv) > 6 else 0.0
    TSU = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0
    synth(cpu, W, E)
    out = pnr(cpu, P, W, E, U, TIN, TSU)
    s = summarize(out, P)
    print("SUMMARY", cpu, " ".join(f"{k}={v}" for k, v in s.items()))
