source $::env(LAB)/flow/common.tcl
read_db placed.db
# The baseline writer may retain an unused constant net with no physical pins.
foreach net [[ord::get_db_block] getNets] {
    if {[$net getName] eq "zero_" && [$net getSigType] eq "GROUND"
        && [llength [$net getITerms]] == 0 && [llength [$net getBTerms]] == 0} {
        puts "Ignoring unconnected constant net zero_ with no terminals."
        $net setSpecial
    }
}
constrain
set_propagated_clock [all_clocks]
set_routing_layers -signal metal2-metal10 -clock metal4-metal10
global_route -congestion_iterations 30
detailed_route -output_drc route.drc -output_maze route.maze -verbose 1 -droute_end_iter 32
write_db detailed.db
define_process_corner -ext_model_index 0 X
extract_parasitics -ext_model_file $::env(NG_PLAT)/rcx_patterns.rules -corner_cnt 1
write_spef wires.spef
report_design_area
report_clock_min_period
report_worst_slack -max
report_worst_slack -min
report_check_types -max_slew -max_capacitance -max_fanout -violators -digits 5

