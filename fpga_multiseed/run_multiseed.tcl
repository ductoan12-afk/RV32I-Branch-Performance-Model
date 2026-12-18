# Vivado 2019.2 project-mode replay of the placement-directive experiment.
# Run from Tcl Console in a COPY of the appropriate RF1 project, with synth_1 complete:
#   source C:/path/to/run_multiseed.tcl
#   run_multiseed A
# Uses the original project clock constraints; never resets synth_1 or impl_1.
proc run_multiseed {cpu} {
    set periods [dict create A 7.299 C 8.333 C1 7.246 C2 8.000 C3 6.711]
    if {![dict exists $periods $cpu]} {error "Unknown CPU: $cpu"}
    set directives {Default Explore ExtraNetDelay_high ExtraNetDelay_low AltSpreadLogic_high AltSpreadLogic_low AltSpreadLogic_medium ExtraTimingOpt}
    set synth [get_runs synth_1]
    set ref [get_runs impl_1]
    if {[llength $synth] != 1 || [llength $ref] != 1} {error "Required project runs missing"}
    if {![string match "*synth_design Complete*" [get_property STATUS $synth]]} {error "synth_1 must already be complete"}
    if {[string match "*Complete*" [get_property STATUS $ref]] == 0} {error "Reference implementation must be complete"}
    catch {close_design}
    open_run impl_1
    set clk [get_clocks -quiet clk_out1_clk_wiz_0]
    if {[llength $clk] != 1} {close_design; error "CPU clock not uniquely identified"}
    set observed [get_property PERIOD $clk]
    close_design
    if {abs($observed - [dict get $periods $cpu]) > 0.001} {error "Clock period mismatch; use correct RF1 project"}
    foreach d $directives {
        set name ms_${d}
        if {[llength [get_runs -quiet $name]]} {error "Run $name already exists; use a clean copy"}
    }
    set valid [list_property_value STEPS.PLACE_DESIGN.ARGS.DIRECTIVE $ref]
    foreach d $directives {
        if {[lsearch -exact $valid $d] < 0} {error "Unsupported placer directive: $d"}
    }
    foreach d $directives {
        set name ms_${d}
        create_run $name -parent_run synth_1 -flow [get_property FLOW $ref] -strategy [get_property STRATEGY $ref] -constrset [get_property CONSTRSET $ref]
        set r [get_runs $name]
        set_property STEPS.OPT_DESIGN.ARGS.DIRECTIVE Default $r
        set_property STEPS.PLACE_DESIGN.ARGS.DIRECTIVE $d $r
        set_property STEPS.PHYS_OPT_DESIGN.IS_ENABLED true $r
        set_property STEPS.PHYS_OPT_DESIGN.ARGS.DIRECTIVE Default $r
        set_property STEPS.ROUTE_DESIGN.ARGS.DIRECTIVE Default $r
        launch_runs $name -to_step route_design -jobs 4
        wait_on_run $name
        set status [get_property STATUS $r]
        puts "$name : $status"
        if {![string match "*route_design Complete*" $status]} {error "Routing did not complete: $name"}
    }
}
