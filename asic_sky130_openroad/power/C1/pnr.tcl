
read_lef /home/claude/pdk/orfs/flow/platforms/sky130hd/lef/sky130_fd_sc_hd.tlef
read_lef /home/claude/pdk/orfs/flow/platforms/sky130hd/lef/sky130_fd_sc_hd_merged.lef
read_liberty /home/claude/pdk/orfs/flow/platforms/sky130hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read_verilog /root/claude-science-work/claude-042486f3/.cache/pnr_gl/C1/netlist.v
link_design cpu_core
create_clock -name clk -period 8.0 [get_ports clk]
# SRAM interface model: dout valid 4.41 ns after the rising edge; address/data/control setup 0.103 ns.
set_input_delay 4.41 -clock clk [get_ports {InstrF* ReadDataM*}]
set mem_out [get_ports {PCF* StallF ALUResultE* funct3E* ALUresultM* WriteDataM* mem_writeM funct3M*}]
set_output_delay 0.103 -clock clk $mem_out
# PCNextF, ZeroE, LessE and branchE drive no memory in the SoC (monitors only): left unconstrained.
set_load 0.005 [all_outputs]
set_false_path -from [get_ports reset]
set_driving_cell -lib_cell sky130_fd_sc_hd__buf_4 [delete_from_list [all_inputs] [get_ports clk]]
initialize_floorplan -utilization 30 -aspect_ratio 1 -core_space 2 -site unithd
source /home/claude/pdk/orfs/flow/platforms/sky130hd/make_tracks.tcl
# power grid omitted: with met1 rails and met4/met5 straps global routing fails on congestion at 25-30 % utilization
place_pins -hor_layers met3 -ver_layers met2
tapcell -distance 14 -tapcell_master sky130_fd_sc_hd__tapvpwrvgnd_1 -endcap_master sky130_fd_sc_hd__decap_3


source /home/claude/pdk/orfs/flow/platforms/sky130hd/setRC.tcl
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
write_verilog /root/claude-science-work/claude-042486f3/.cache/pnr_gl/C1/final.v
write_db /root/claude-science-work/claude-042486f3/.cache/pnr_gl/C1/final.odb
set_power_activity -input -activity 0.1
puts "RESULT_BEGIN"
report_wns
report_tns
report_worst_slack -max
report_worst_slack -min
report_checks -path_delay max -group_count 1 -fields {slew cap} -format full_clock_expanded
report_checks -from [all_registers -clock_pins] -to [all_registers -data_pins] -path_delay max
report_design_area
report_power
puts "RESULT_END"
