@echo off
title Axio-Tensor PRO Waveform Viewer
cd /d f:\HACKATHONS\Vconnect
echo Launching Vivado Simulator with automatic waveform logging...
G:\Xilinx\Vivado\2023.1\bin\xsim.bat tb_sim -gui -tclbatch f:\HACKATHONS\Vconnect\vivado\run_gui_wave.tcl
