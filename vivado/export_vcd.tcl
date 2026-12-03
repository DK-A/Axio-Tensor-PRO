# Export full simulation waveform to standard IEEE 1364 VCD format
open_vcd f:/HACKATHONS/Vconnect/axio_tensor_pro.vcd
log_vcd /tb_systolic_top/*
log_vcd /tb_systolic_top/dut/*
log_vcd /tb_systolic_top/dut/u_fsm/*
log_vcd /tb_systolic_top/dut/u_systolic_array/*
run all
flush_vcd
close_vcd
quit
