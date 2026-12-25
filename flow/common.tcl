read_liberty $::env(NANGATE_LIB)
proc constrain {} {
    create_clock -name sys -period 37.037 [get_ports clk]
    set_input_delay -clock sys 0.5 [get_ports {rst en din[*]}]
    set_output_delay -clock sys 0.5 [all_outputs]
    set_input_transition 0.05 [all_inputs]
    set_load 3.0 [all_outputs]
    source $::env(NG_PLAT)/setRC.tcl
}
