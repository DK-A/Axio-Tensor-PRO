# Tcl script to configure signals BEFORE running simulation
# Log all signals in design hierarchy
log_wave -r /tb_systolic_top/*

# Add waves to waveform window
add_wave_divider "SYSTEM"
add_wave /tb_systolic_top/clk
add_wave /tb_systolic_top/rst_n

add_wave_divider "UART INTERFACE"
add_wave /tb_systolic_top/uart_rx
add_wave /tb_systolic_top/uart_tx

add_wave_divider "FSM STATE & TIMING"
add_wave /tb_systolic_top/u_dut/u_fsm/state
add_wave -radix unsigned /tb_systolic_top/u_dut/u_fsm/comp_cycle_cnt
add_wave -radix unsigned /tb_systolic_top/u_dut/u_fsm/cycle_timer
add_wave /tb_systolic_top/u_dut/u_fsm/sa_en
add_wave /tb_systolic_top/u_dut/u_fsm/sa_acc_en

add_wave_divider "SKEW BUFFERS"
add_wave -radix hex /tb_systolic_top/u_dut/skewed_a
add_wave -radix hex /tb_systolic_top/u_dut/skewed_b

add_wave_divider "PE ACCUMULATORS"
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[0].gen_col[0].u_pe/mult_reg
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[0].gen_col[0].u_pe/acc_reg
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[3].gen_col[3].u_pe/mult_reg
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[3].gen_col[3].u_pe/acc_reg

add_wave_divider "DRAIN & FIFO"
add_wave /tb_systolic_top/u_dut/fifo_empty
add_wave -radix hex /tb_systolic_top/u_dut/fifo_dout

# Run simulation now that waves are logged
run all

# Fit all waveform on screen
wave zoom full
