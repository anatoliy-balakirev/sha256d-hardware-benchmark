source $::env(LAB)/flow/common.tcl
read_lef $::env(NG_PLAT)/NangateOpenCellLibrary.tech.lef
read_lef $::env(NG_PLAT)/NangateOpenCellLibrary.macro.mod.lef
read_verilog mapped.v
link_design sha80
constrain
initialize_floorplan -utilization 43 -aspect_ratio 1.0 -core_space 5 -site FreePDK45_38x28_10R_NP_162NW_34O
source $::env(NG_PLAT)/make_tracks.tcl
place_pins -hor_layers metal5 -ver_layers metal6
global_placement -density 0.55
estimate_parasitics -placement
repair_design
detailed_placement
clock_tree_synthesis -root_buf BUF_X4 -buf_list {BUF_X2 BUF_X4 BUF_X8 BUF_X16} -sink_clustering_enable
detailed_placement
check_placement
estimate_parasitics -placement
set_propagated_clock [all_clocks]
report_design_area
report_worst_slack -max
report_worst_slack -min
write_db placed.db
write_verilog placed.v

