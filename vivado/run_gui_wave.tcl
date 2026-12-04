# Tcl script to configure signals BEFORE running simulation
log_wave -r /tb_systolic_top/*

add_wave_divider "SYSTEM"
add_wave /tb_systolic_top/clk
add_wave /tb_systolic_top/rst_n

add_wave_divider "UART INTERFACE"
add_wave /tb_systolic_top/uart_rx
add_wave /tb_systolic_top/uart_tx

add_wave_divider "FSM STATE & TIMING"
add_wave /tb_systolic_top/dut/u_fsm/state
add_wave -radix unsigned /tb_systolic_top/dut/u_fsm/comp_cycle_cnt
add_wave -radix unsigned /tb_systolic_top/dut/u_fsm/cycle_timer
add_wave /tb_systolic_top/dut/u_fsm/sa_en
add_wave /tb_systolic_top/dut/u_fsm/sa_acc_en

add_wave_divider "PE[0,0] MULTIPLY & ACCUMULATE"
add_wave -radix dec /tb_systolic_top/dut/u_systolic_array/gen_rows[0]/gen_cols[0]/u_pe/mult_reg
add_wave -radix dec /tb_systolic_top/dut/u_systolic_array/gen_rows[0]/gen_cols[0]/u_pe/acc_reg
add_wave -radix dec /tb_systolic_top/dut/u_systolic_array/gen_rows[3]/gen_cols[3]/u_pe/mult_reg
add_wave -radix dec /tb_systolic_top/dut/u_systolic_array/gen_rows[3]/gen_cols[3]/u_pe/acc_reg

add_wave_divider "DRAIN & FIFO"
add_wave /tb_systolic_top/dut/fifo_empty
add_wave -radix hex /tb_systolic_top/dut/fifo_data_out

run all
wave zoom full
