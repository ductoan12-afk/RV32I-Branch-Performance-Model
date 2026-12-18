# Source in the same Vivado project after run_multiseed completes.
# export_multiseed A C:/fpga_lab4_dt/FPGA_multiseed/CPU_A/reports
# Exports six raw reports per run. Use a new directory to avoid overwriting evidence.
proc export_multiseed {cpu outdir} {
    set directives {Default Explore ExtraNetDelay_high ExtraNetDelay_low AltSpreadLogic_high AltSpreadLogic_low AltSpreadLogic_medium ExtraTimingOpt}
    if {[file exists $outdir]} {error "Choose a new output directory"}
    file mkdir $outdir
    set f [open [file join $outdir multiseed_${cpu}.csv] w]
    puts $f "cpu,directive,period_ns,wns_ns,whs_ns,fmax_mhz,lut,ff,global_wns_ns,global_whs_ns"
    set code [catch {
        foreach d $directives {
            set name ms_${d}
            if {![string match "*route_design Complete*" [get_property STATUS [get_runs $name]]]} {
                error "Missing routed run $name"
            }
            catch {close_design}
            open_run $name
            set dir [file join $outdir $d]
            file mkdir $dir
            set clk [get_clocks clk_out1_clk_wiz_0]
            set period [get_property PERIOD $clk]
            report_clocks -file [file join $dir clocks.rpt]
            report_timing_summary -delay_type min_max -max_paths 10 -file [file join $dir timing_summary.rpt]
            report_timing -from $clk -to $clk -delay_type max -max_paths 10 -file [file join $dir critical_paths.rpt]
            report_route_status -file [file join $dir route_status.rpt]
            report_utilization -file [file join $dir utilization.rpt]
            report_utilization -hierarchical -file [file join $dir utilization_hierarchical.rpt]
            set wns [get_property SLACK [get_timing_paths -from $clk -to $clk -delay_type max -max_paths 1]]
            set whs [get_property SLACK [get_timing_paths -from $clk -to $clk -delay_type min -max_paths 1]]
            set gwns [get_property SLACK [get_timing_paths -delay_type max -max_paths 1]]
            set gwhs [get_property SLACK [get_timing_paths -delay_type min -max_paths 1]]
            set u [report_utilization -return_string]
            if {![regexp {\|\s*Slice LUTs\*?\s*\|\s*(\d+)} $u -> lut]} {error "LUT count not found"}
            if {![regexp {\|\s*Slice Registers\s*\|\s*(\d+)} $u -> ff]} {error "FF count not found"}
            puts $f [format "%s,%s,%.3f,%.3f,%.3f,%.3f,%d,%d,%.3f,%.3f" $cpu $d $period $wns $whs [expr {1000.0 / ($period - $wns)}] $lut $ff $gwns $gwhs]
            flush $f
            close_design
        }
    } message options]
    close $f
    catch {close_design}
    if {$code != 0} {return -options $options $message}
}
