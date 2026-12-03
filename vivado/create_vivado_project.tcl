# ==============================================================================
# Script: create_vivado_project.tcl
# Project: Axio-Tensor PRO
# Description: Creates a persistent Vivado GUI project (.xpr) with all RTL,
#              constraints, and simulation testbenches configured.
# Usage:
#   vivado -mode batch -source vivado/create_vivado_project.tcl -tclargs <PART> <N>
# ==============================================================================

if { $argc > 0 } {
    set target_part [lindex $argv 0]
} else {
    set target_part "xc7s25csga324-1"
}

if { $argc > 1 } {
    set array_n [lindex $argv 1]
} else {
    set array_n 4
}

set proj_name "axio_tensor_pro"
set proj_dir  "./vivado/axio_tensor_pro_proj"

puts "================================================================================"
puts "AXIO-TENSOR PRO: CREATING PERSISTENT VIVADO PROJECT (.xpr)"
puts "Target Part : $target_part"
puts "Array Size  : ${array_n}x${array_n}"
puts "Project Dir : $proj_dir"
puts "================================================================================"

create_project $proj_name $proj_dir -part $target_part -force

# Add all synthesizable RTL SystemVerilog files
add_files -fileset sources_1 [list \
    "./rtl/pe.sv" \
    "./rtl/skew_buffer.sv" \
    "./rtl/systolic_array.sv" \
    "./rtl/matrix_buffer.sv" \
    "./rtl/output_fifo.sv" \
    "./rtl/onchip_benchmark_rom.sv" \
    "./rtl/crc8.sv" \
    "./rtl/uart_rx.sv" \
    "./rtl/uart_tx.sv" \
    "./rtl/fsm_controller.sv" \
    "./rtl/axio_tensor_top.sv" \
]

set_property file_type SystemVerilog [get_files -of_objects [get_filesets sources_1]]
set_property top axio_tensor_top [get_filesets sources_1]
set_property generic [list N=$array_n K=$array_n] [get_filesets sources_1]

# Add physical constraints
add_files -fileset constrs_1 -norecurse "./constrs/arty_s7.xdc"

# Add simulation testbenches
add_files -fileset sim_1 [list \
    "./tb/tb_systolic_top.sv" \
    "./tb/tb_mutation_test.sv" \
]
set_property file_type SystemVerilog [get_files -of_objects [get_filesets sim_1]]
set_property top tb_systolic_top [get_filesets sim_1]
set_property top_lib xil_defaultlib [get_filesets sim_1]

update_compile_order -fileset sources_1
update_compile_order -fileset sim_1

puts "================================================================================"
puts "PROJECT CREATED: $proj_dir/$proj_name.xpr"
puts "You can now open it in Vivado GUI or run Synthesis / Implementation / Simulation."
puts "================================================================================"
exit 0
