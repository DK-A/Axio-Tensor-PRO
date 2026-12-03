# Tcl script to open the waveform database and configure wave viewer
open_wave_database f:/HACKATHONS/Vconnect/tb_sim.wdb
current_wave_config

# Add key signals organized by hierarchy
add_wave_divider "TOP-LEVEL SYSTEM & CLOCKS"
add_wave /tb_systolic_top/clk
add_wave /tb_systolic_top/rst_n

add_wave_divider "UART PROTOCOL & PACKETS"
add_wave /tb_systolic_top/uart_rx
add_wave /tb_systolic_top/uart_tx
add_wave /tb_systolic_top/u_dut/u_fsm/state

add_wave_divider "FSM CONTROLLER & TIMING COUNTER"
add_wave -radix unsigned /tb_systolic_top/u_dut/u_fsm/comp_cycle_cnt
add_wave -radix unsigned /tb_systolic_top/u_dut/u_fsm/cycle_timer
add_wave /tb_systolic_top/u_dut/u_fsm/sa_en
add_wave /tb_systolic_top/u_dut/u_fsm/sa_acc_en
add_wave /tb_systolic_top/u_dut/u_fsm/sa_clr_acc
add_wave /tb_systolic_top/u_dut/u_fsm/flag_acc_keep

add_wave_divider "TRIANGULAR SKEW BUFFERS"
add_wave -radix hex /tb_systolic_top/u_dut/skewed_a
add_wave -radix hex /tb_systolic_top/u_dut/skewed_b

add_wave_divider "4x4 SYSTOLIC ARRAY MESH & PE ACCUMULATORS"
add_wave -radix dec /tb_systolic_top/u_dut/u_array/acc_flat
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[0].gen_col[0].u_pe/mult_reg
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[0].gen_col[0].u_pe/acc_reg
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[3].gen_col[3].u_pe/mult_reg
add_wave -radix dec /tb_systolic_top/u_dut/u_array/gen_row[3].gen_col[3].u_pe/acc_reg

add_wave_divider "OUTPUT DRAIN & FIFO"
add_wave /tb_systolic_top/u_dut/fifo_wr_en
add_wave /tb_systolic_top/u_dut/fifo_rd_en
add_wave -radix hex /tb_systolic_top/u_dut/fifo_dout
add_wave /tb_systolic_top/u_dut/fifo_empty

add_wave_divider "STATUS & MONITORING"
add_wave /tb_systolic_top/u_dut/sticky_overflow
add_wave /tb_systolic_top/led
add_wave /tb_systolic_top/rgb_led_g
add_wave /tb_systolic_top/rgb_led_r
add_wave /tb_systolic_top/rgb_led_b

# Zoom to show the compute and packet phases clearly
# Waveform total duration ~230 us
wave zoom full
