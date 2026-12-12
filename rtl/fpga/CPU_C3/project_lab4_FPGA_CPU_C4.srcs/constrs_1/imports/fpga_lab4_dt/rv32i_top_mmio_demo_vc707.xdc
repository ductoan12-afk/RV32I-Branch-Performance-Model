# ============================================================
# VC707 - XC7VX485T-2FFG1761C
# Target top: rv32i_top_mmio_demo_vc707
# ============================================================

# Configuration settings for VC707
set_property CFGBVS GND [current_design]
set_property CONFIG_VOLTAGE 1.8 [current_design]

# UART TX: FPGA -> USB-to-UART bridge
set_property PACKAGE_PIN AU36 [get_ports uart_tx]
set_property IOSTANDARD LVCMOS18 [get_ports uart_tx]
# VC707 USB-UART receive: FPGA receives data from host PC
set_property PACKAGE_PIN AU33 [get_ports uart_rx]
set_property IOSTANDARD LVCMOS18 [get_ports uart_rx]
# ============================================================
# 1. SYSTEM CLOCK: 200 MHz DIFFERENTIAL
# SYSCLK_P = E19
# SYSCLK_N = E18
# ============================================================

set_property PACKAGE_PIN E19 [get_ports sysclk_p]
set_property PACKAGE_PIN E18 [get_ports sysclk_n]

set_property IOSTANDARD LVDS [get_ports sysclk_p]
set_property IOSTANDARD LVDS [get_ports sysclk_n]



# ============================================================
# 2. DEDICATED CPU RESET PUSHBUTTON: SW8
# CPU_RESET = AV40
# Active-high
# ============================================================

set_property PACKAGE_PIN AV40 [get_ports cpu_reset]
set_property IOSTANDARD LVCMOS18 [get_ports cpu_reset]


# ============================================================
# 3. DIRECTIONAL USER PUSHBUTTONS
# North = AR40
# East  = AU38
# South = AP40
# West  = AW40
# ============================================================

set_property PACKAGE_PIN AR40 [get_ports gpio_btn_n]
set_property IOSTANDARD LVCMOS18 [get_ports gpio_btn_n]

set_property PACKAGE_PIN AU38 [get_ports gpio_btn_e]
set_property IOSTANDARD LVCMOS18 [get_ports gpio_btn_e]

set_property PACKAGE_PIN AP40 [get_ports gpio_btn_s]
set_property IOSTANDARD LVCMOS18 [get_ports gpio_btn_s]

set_property PACKAGE_PIN AW40 [get_ports gpio_btn_w]
set_property IOSTANDARD LVCMOS18 [get_ports gpio_btn_w]


# ============================================================
# 4. DIP SWITCHES: SW2
# ============================================================

set_property PACKAGE_PIN AV30 [get_ports {gpio_dip_sw[0]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[0]}]

set_property PACKAGE_PIN AY33 [get_ports {gpio_dip_sw[1]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[1]}]

set_property PACKAGE_PIN BA31 [get_ports {gpio_dip_sw[2]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[2]}]

set_property PACKAGE_PIN BA32 [get_ports {gpio_dip_sw[3]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[3]}]

set_property PACKAGE_PIN AW30 [get_ports {gpio_dip_sw[4]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[4]}]

set_property PACKAGE_PIN AY30 [get_ports {gpio_dip_sw[5]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[5]}]

set_property PACKAGE_PIN BA30 [get_ports {gpio_dip_sw[6]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[6]}]

set_property PACKAGE_PIN BB31 [get_ports {gpio_dip_sw[7]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_dip_sw[7]}]


# ============================================================
# 5. USER LEDs: DS2-DS9
# ============================================================

set_property PACKAGE_PIN AM39 [get_ports {gpio_led[0]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[0]}]

set_property PACKAGE_PIN AN39 [get_ports {gpio_led[1]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[1]}]

set_property PACKAGE_PIN AR37 [get_ports {gpio_led[2]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[2]}]

set_property PACKAGE_PIN AT37 [get_ports {gpio_led[3]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[3]}]

set_property PACKAGE_PIN AR35 [get_ports {gpio_led[4]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[4]}]

set_property PACKAGE_PIN AP41 [get_ports {gpio_led[5]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[5]}]

set_property PACKAGE_PIN AP42 [get_ports {gpio_led[6]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[6]}]

set_property PACKAGE_PIN AU39 [get_ports {gpio_led[7]}]
set_property IOSTANDARD LVCMOS18 [get_ports {gpio_led[7]}]

connect_debug_port dbg_hub/clk [get_nets clk_cpu]

create_debug_core u_ila_0 ila
set_property ALL_PROBE_SAME_MU true [get_debug_cores u_ila_0]
set_property ALL_PROBE_SAME_MU_CNT 1 [get_debug_cores u_ila_0]
set_property C_ADV_TRIGGER false [get_debug_cores u_ila_0]
set_property C_DATA_DEPTH 1024 [get_debug_cores u_ila_0]
set_property C_EN_STRG_QUAL false [get_debug_cores u_ila_0]
set_property C_INPUT_PIPE_STAGES 0 [get_debug_cores u_ila_0]
set_property C_TRIGIN_EN false [get_debug_cores u_ila_0]
set_property C_TRIGOUT_EN false [get_debug_cores u_ila_0]
set_property port_width 1 [get_debug_ports u_ila_0/clk]
connect_debug_port u_ila_0/clk [get_nets [list u_cpu_demo/u_clk_wiz_0/inst/clk_out1]]
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe0]
set_property port_width 32 [get_debug_ports u_ila_0/probe0]
connect_debug_port u_ila_0/probe0 [get_nets [list {u_cpu_demo/perf_branch_count[0]} {u_cpu_demo/perf_branch_count[1]} {u_cpu_demo/perf_branch_count[2]} {u_cpu_demo/perf_branch_count[3]} {u_cpu_demo/perf_branch_count[4]} {u_cpu_demo/perf_branch_count[5]} {u_cpu_demo/perf_branch_count[6]} {u_cpu_demo/perf_branch_count[7]} {u_cpu_demo/perf_branch_count[8]} {u_cpu_demo/perf_branch_count[9]} {u_cpu_demo/perf_branch_count[10]} {u_cpu_demo/perf_branch_count[11]} {u_cpu_demo/perf_branch_count[12]} {u_cpu_demo/perf_branch_count[13]} {u_cpu_demo/perf_branch_count[14]} {u_cpu_demo/perf_branch_count[15]} {u_cpu_demo/perf_branch_count[16]} {u_cpu_demo/perf_branch_count[17]} {u_cpu_demo/perf_branch_count[18]} {u_cpu_demo/perf_branch_count[19]} {u_cpu_demo/perf_branch_count[20]} {u_cpu_demo/perf_branch_count[21]} {u_cpu_demo/perf_branch_count[22]} {u_cpu_demo/perf_branch_count[23]} {u_cpu_demo/perf_branch_count[24]} {u_cpu_demo/perf_branch_count[25]} {u_cpu_demo/perf_branch_count[26]} {u_cpu_demo/perf_branch_count[27]} {u_cpu_demo/perf_branch_count[28]} {u_cpu_demo/perf_branch_count[29]} {u_cpu_demo/perf_branch_count[30]} {u_cpu_demo/perf_branch_count[31]}]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe1]
set_property port_width 32 [get_debug_ports u_ila_0/probe1]
connect_debug_port u_ila_0/probe1 [get_nets [list {u_cpu_demo/perf_retired_count[0]} {u_cpu_demo/perf_retired_count[1]} {u_cpu_demo/perf_retired_count[2]} {u_cpu_demo/perf_retired_count[3]} {u_cpu_demo/perf_retired_count[4]} {u_cpu_demo/perf_retired_count[5]} {u_cpu_demo/perf_retired_count[6]} {u_cpu_demo/perf_retired_count[7]} {u_cpu_demo/perf_retired_count[8]} {u_cpu_demo/perf_retired_count[9]} {u_cpu_demo/perf_retired_count[10]} {u_cpu_demo/perf_retired_count[11]} {u_cpu_demo/perf_retired_count[12]} {u_cpu_demo/perf_retired_count[13]} {u_cpu_demo/perf_retired_count[14]} {u_cpu_demo/perf_retired_count[15]} {u_cpu_demo/perf_retired_count[16]} {u_cpu_demo/perf_retired_count[17]} {u_cpu_demo/perf_retired_count[18]} {u_cpu_demo/perf_retired_count[19]} {u_cpu_demo/perf_retired_count[20]} {u_cpu_demo/perf_retired_count[21]} {u_cpu_demo/perf_retired_count[22]} {u_cpu_demo/perf_retired_count[23]} {u_cpu_demo/perf_retired_count[24]} {u_cpu_demo/perf_retired_count[25]} {u_cpu_demo/perf_retired_count[26]} {u_cpu_demo/perf_retired_count[27]} {u_cpu_demo/perf_retired_count[28]} {u_cpu_demo/perf_retired_count[29]} {u_cpu_demo/perf_retired_count[30]} {u_cpu_demo/perf_retired_count[31]}]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe2]
set_property port_width 32 [get_debug_ports u_ila_0/probe2]
connect_debug_port u_ila_0/probe2 [get_nets [list {u_cpu_demo/perf_taken_count[0]} {u_cpu_demo/perf_taken_count[1]} {u_cpu_demo/perf_taken_count[2]} {u_cpu_demo/perf_taken_count[3]} {u_cpu_demo/perf_taken_count[4]} {u_cpu_demo/perf_taken_count[5]} {u_cpu_demo/perf_taken_count[6]} {u_cpu_demo/perf_taken_count[7]} {u_cpu_demo/perf_taken_count[8]} {u_cpu_demo/perf_taken_count[9]} {u_cpu_demo/perf_taken_count[10]} {u_cpu_demo/perf_taken_count[11]} {u_cpu_demo/perf_taken_count[12]} {u_cpu_demo/perf_taken_count[13]} {u_cpu_demo/perf_taken_count[14]} {u_cpu_demo/perf_taken_count[15]} {u_cpu_demo/perf_taken_count[16]} {u_cpu_demo/perf_taken_count[17]} {u_cpu_demo/perf_taken_count[18]} {u_cpu_demo/perf_taken_count[19]} {u_cpu_demo/perf_taken_count[20]} {u_cpu_demo/perf_taken_count[21]} {u_cpu_demo/perf_taken_count[22]} {u_cpu_demo/perf_taken_count[23]} {u_cpu_demo/perf_taken_count[24]} {u_cpu_demo/perf_taken_count[25]} {u_cpu_demo/perf_taken_count[26]} {u_cpu_demo/perf_taken_count[27]} {u_cpu_demo/perf_taken_count[28]} {u_cpu_demo/perf_taken_count[29]} {u_cpu_demo/perf_taken_count[30]} {u_cpu_demo/perf_taken_count[31]}]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe3]
set_property port_width 32 [get_debug_ports u_ila_0/probe3]
connect_debug_port u_ila_0/probe3 [get_nets [list {u_cpu_demo/perf_branch_stall_count[0]} {u_cpu_demo/perf_branch_stall_count[1]} {u_cpu_demo/perf_branch_stall_count[2]} {u_cpu_demo/perf_branch_stall_count[3]} {u_cpu_demo/perf_branch_stall_count[4]} {u_cpu_demo/perf_branch_stall_count[5]} {u_cpu_demo/perf_branch_stall_count[6]} {u_cpu_demo/perf_branch_stall_count[7]} {u_cpu_demo/perf_branch_stall_count[8]} {u_cpu_demo/perf_branch_stall_count[9]} {u_cpu_demo/perf_branch_stall_count[10]} {u_cpu_demo/perf_branch_stall_count[11]} {u_cpu_demo/perf_branch_stall_count[12]} {u_cpu_demo/perf_branch_stall_count[13]} {u_cpu_demo/perf_branch_stall_count[14]} {u_cpu_demo/perf_branch_stall_count[15]} {u_cpu_demo/perf_branch_stall_count[16]} {u_cpu_demo/perf_branch_stall_count[17]} {u_cpu_demo/perf_branch_stall_count[18]} {u_cpu_demo/perf_branch_stall_count[19]} {u_cpu_demo/perf_branch_stall_count[20]} {u_cpu_demo/perf_branch_stall_count[21]} {u_cpu_demo/perf_branch_stall_count[22]} {u_cpu_demo/perf_branch_stall_count[23]} {u_cpu_demo/perf_branch_stall_count[24]} {u_cpu_demo/perf_branch_stall_count[25]} {u_cpu_demo/perf_branch_stall_count[26]} {u_cpu_demo/perf_branch_stall_count[27]} {u_cpu_demo/perf_branch_stall_count[28]} {u_cpu_demo/perf_branch_stall_count[29]} {u_cpu_demo/perf_branch_stall_count[30]} {u_cpu_demo/perf_branch_stall_count[31]}]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe4]
set_property port_width 32 [get_debug_ports u_ila_0/probe4]
connect_debug_port u_ila_0/probe4 [get_nets [list {u_cpu_demo/perf_cycle_count[0]} {u_cpu_demo/perf_cycle_count[1]} {u_cpu_demo/perf_cycle_count[2]} {u_cpu_demo/perf_cycle_count[3]} {u_cpu_demo/perf_cycle_count[4]} {u_cpu_demo/perf_cycle_count[5]} {u_cpu_demo/perf_cycle_count[6]} {u_cpu_demo/perf_cycle_count[7]} {u_cpu_demo/perf_cycle_count[8]} {u_cpu_demo/perf_cycle_count[9]} {u_cpu_demo/perf_cycle_count[10]} {u_cpu_demo/perf_cycle_count[11]} {u_cpu_demo/perf_cycle_count[12]} {u_cpu_demo/perf_cycle_count[13]} {u_cpu_demo/perf_cycle_count[14]} {u_cpu_demo/perf_cycle_count[15]} {u_cpu_demo/perf_cycle_count[16]} {u_cpu_demo/perf_cycle_count[17]} {u_cpu_demo/perf_cycle_count[18]} {u_cpu_demo/perf_cycle_count[19]} {u_cpu_demo/perf_cycle_count[20]} {u_cpu_demo/perf_cycle_count[21]} {u_cpu_demo/perf_cycle_count[22]} {u_cpu_demo/perf_cycle_count[23]} {u_cpu_demo/perf_cycle_count[24]} {u_cpu_demo/perf_cycle_count[25]} {u_cpu_demo/perf_cycle_count[26]} {u_cpu_demo/perf_cycle_count[27]} {u_cpu_demo/perf_cycle_count[28]} {u_cpu_demo/perf_cycle_count[29]} {u_cpu_demo/perf_cycle_count[30]} {u_cpu_demo/perf_cycle_count[31]}]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe5]
set_property port_width 32 [get_debug_ports u_ila_0/probe5]
connect_debug_port u_ila_0/probe5 [get_nets [list {u_cpu_demo/perf_stall_count[0]} {u_cpu_demo/perf_stall_count[1]} {u_cpu_demo/perf_stall_count[2]} {u_cpu_demo/perf_stall_count[3]} {u_cpu_demo/perf_stall_count[4]} {u_cpu_demo/perf_stall_count[5]} {u_cpu_demo/perf_stall_count[6]} {u_cpu_demo/perf_stall_count[7]} {u_cpu_demo/perf_stall_count[8]} {u_cpu_demo/perf_stall_count[9]} {u_cpu_demo/perf_stall_count[10]} {u_cpu_demo/perf_stall_count[11]} {u_cpu_demo/perf_stall_count[12]} {u_cpu_demo/perf_stall_count[13]} {u_cpu_demo/perf_stall_count[14]} {u_cpu_demo/perf_stall_count[15]} {u_cpu_demo/perf_stall_count[16]} {u_cpu_demo/perf_stall_count[17]} {u_cpu_demo/perf_stall_count[18]} {u_cpu_demo/perf_stall_count[19]} {u_cpu_demo/perf_stall_count[20]} {u_cpu_demo/perf_stall_count[21]} {u_cpu_demo/perf_stall_count[22]} {u_cpu_demo/perf_stall_count[23]} {u_cpu_demo/perf_stall_count[24]} {u_cpu_demo/perf_stall_count[25]} {u_cpu_demo/perf_stall_count[26]} {u_cpu_demo/perf_stall_count[27]} {u_cpu_demo/perf_stall_count[28]} {u_cpu_demo/perf_stall_count[29]} {u_cpu_demo/perf_stall_count[30]} {u_cpu_demo/perf_stall_count[31]}]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe6]
set_property port_width 1 [get_debug_ports u_ila_0/probe6]
connect_debug_port u_ila_0/probe6 [get_nets [list u_cpu_demo/perf_active]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA_AND_TRIGGER [get_debug_ports u_ila_0/probe7]
set_property port_width 1 [get_debug_ports u_ila_0/probe7]
connect_debug_port u_ila_0/probe7 [get_nets [list u_cpu_demo/perf_done]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe8]
set_property port_width 1 [get_debug_ports u_ila_0/probe8]
connect_debug_port u_ila_0/probe8 [get_nets [list u_cpu_demo/perf_start_w]]
create_debug_port u_ila_0 probe
set_property PROBE_TYPE DATA [get_debug_ports u_ila_0/probe9]
set_property port_width 1 [get_debug_ports u_ila_0/probe9]
connect_debug_port u_ila_0/probe9 [get_nets [list u_cpu_demo/perf_stop_w]]
set_property C_CLK_INPUT_FREQ_HZ 300000000 [get_debug_cores dbg_hub]
set_property C_ENABLE_CLK_DIVIDER false [get_debug_cores dbg_hub]
set_property C_USER_SCAN_CHAIN 1 [get_debug_cores dbg_hub]
connect_debug_port dbg_hub/clk [get_nets u_ila_0_clk_out1]
