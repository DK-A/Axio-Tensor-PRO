@echo off
title Axio-Tensor PRO - Vivado Waveform Viewer
cd /d f:\HACKATHONS\Vconnect
echo ==============================================================================
echo Launching Vivado Simulation Waveform Viewer (tb_sim)...
echo ==============================================================================
start "" "G:\Xilinx\Vivado\2023.1\bin\xsim.bat" tb_sim -gui -view f:\HACKATHONS\Vconnect\tb_sim.wcfg
exit
