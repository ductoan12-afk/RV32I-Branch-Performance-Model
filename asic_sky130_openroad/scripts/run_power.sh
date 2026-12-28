#!/bin/bash
# usage: run_power.sh <cpu>   (toggle coverage of 1.2M ROI cycles -> activity -> OpenSTA power at 100 MHz)
c=$1; W=$CS_WORKDIR; E=$W/.cache/eda; G=$W/.cache/pnr_gl/$c; S=$W/.cache/sim_gl/$c
PL=/home/claude/pdk/orfs/flow/platforms/sky130hd; LIB=$PL/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
python3 /home/claude/out/asic_dr/cov2act.py $S/coverage.dat 1200000 $G/act.tcl
python3 - "$G" "$LIB" "$PL" <<'P'
import sys
G,LIB,PL=sys.argv[1:4]
t=open('/home/claude/out/asic_dr/power_tcl.tmpl').read().format(LIB=LIB,D=G,PL=PL,ACT=G+'/act.tcl')
open(G+'/power.tcl','w').write(t)
P
$E/bin/openroad -no_init -exit $G/power.tcl > $G/power.log 2>&1
grep -E "ACT_MATCHED|^Total|^Sequential|^Combinational|^Clock|^Macro|^Pad" $G/power.log
