## ============================================================================
## Official Factory Pin & Timing Constraints for Nexys 4 DDR (XC7A100T-1CSG324C)
## Sub-Cycle 28nm Silicon Physics, DDR2-400 PHY Eye, JTAG BSCANE2 & ICAPE2 SEU
## ============================================================================

set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]

## --- 1. 100.000 MHz Primary Crystal Oscillator & Reset ---
set_property -dict { PACKAGE_PIN E3    IOSTANDARD LVCMOS33 } [get_ports { CLK100MHZ }]
create_clock -add -name sys_clk_pin -period 10.00 -waveform {0 5} [get_ports { CLK100MHZ }]

set_property -dict { PACKAGE_PIN C12   IOSTANDARD LVCMOS33 } [get_ports { CPU_RESETN }]

## --- 2. FT2232HQ High-Speed UART (921,600 bps, COM5) ---
set_property -dict { PACKAGE_PIN C4    IOSTANDARD LVCMOS33 } [get_ports { UART_TXD_IN }]
set_property -dict { PACKAGE_PIN D4    IOSTANDARD LVCMOS33 } [get_ports { UART_RXD_OUT }]

## --- 3. Bank 34 Micron MT47H64M16HR-25E 128 MiB DDR2 Interface (SSTL18_II) ---
set_property INTERNAL_VREF 0.900 [get_iobanks 34]

set_property -dict { PACKAGE_PIN L6    IOSTANDARD DIFF_SSTL18_II SLEW FAST } [get_ports { ddr2_ck_p }]
set_property -dict { PACKAGE_PIN L5    IOSTANDARD DIFF_SSTL18_II SLEW FAST } [get_ports { ddr2_ck_n }]
set_property -dict { PACKAGE_PIN M1    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_cke }]
set_property -dict { PACKAGE_PIN K6    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_cs_n }]
set_property -dict { PACKAGE_PIN N4    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_ras_n }]
set_property -dict { PACKAGE_PIN L1    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_cas_n }]
set_property -dict { PACKAGE_PIN N2    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_we_n }]
set_property -dict { PACKAGE_PIN M3    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_odt }]

set_property -dict { PACKAGE_PIN P2    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_ba[0] }]
set_property -dict { PACKAGE_PIN P3    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_ba[1] }]
set_property -dict { PACKAGE_PIN R1    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_ba[2] }]

set_property -dict { PACKAGE_PIN M4    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[0] }]
set_property -dict { PACKAGE_PIN P4    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[1] }]
set_property -dict { PACKAGE_PIN M6    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[2] }]
set_property -dict { PACKAGE_PIN T1    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[3] }]
set_property -dict { PACKAGE_PIN L3    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[4] }]
set_property -dict { PACKAGE_PIN P5    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[5] }]
set_property -dict { PACKAGE_PIN M2    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[6] }]
set_property -dict { PACKAGE_PIN N1    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[7] }]
set_property -dict { PACKAGE_PIN L4    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[8] }]
set_property -dict { PACKAGE_PIN N5    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[9] }]
set_property -dict { PACKAGE_PIN R2    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[10] }]
set_property -dict { PACKAGE_PIN K5    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[11] }]
set_property -dict { PACKAGE_PIN N6    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_addr[12] }]

set_property -dict { PACKAGE_PIN T6    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_dm[0] }]
set_property -dict { PACKAGE_PIN U1    IOSTANDARD SSTL18_II      SLEW FAST } [get_ports { ddr2_dm[1] }]

set_property -dict { PACKAGE_PIN U9    IOSTANDARD DIFF_SSTL18_II SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dqs_p[0] }]
set_property -dict { PACKAGE_PIN V9    IOSTANDARD DIFF_SSTL18_II SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dqs_n[0] }]
set_property -dict { PACKAGE_PIN U2    IOSTANDARD DIFF_SSTL18_II SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dqs_p[1] }]
set_property -dict { PACKAGE_PIN V2    IOSTANDARD DIFF_SSTL18_II SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dqs_n[1] }]

set_property -dict { PACKAGE_PIN R7    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[0] }]
set_property -dict { PACKAGE_PIN V6    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[1] }]
set_property -dict { PACKAGE_PIN R8    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[2] }]
set_property -dict { PACKAGE_PIN U7    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[3] }]
set_property -dict { PACKAGE_PIN V7    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[4] }]
set_property -dict { PACKAGE_PIN R6    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[5] }]
set_property -dict { PACKAGE_PIN U6    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[6] }]
set_property -dict { PACKAGE_PIN R5    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[7] }]
set_property -dict { PACKAGE_PIN T5    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[8] }]
set_property -dict { PACKAGE_PIN U3    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[9] }]
set_property -dict { PACKAGE_PIN V5    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[10] }]
set_property -dict { PACKAGE_PIN U4    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[11] }]
set_property -dict { PACKAGE_PIN V4    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[12] }]
set_property -dict { PACKAGE_PIN T4    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[13] }]
set_property -dict { PACKAGE_PIN V1    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[14] }]
set_property -dict { PACKAGE_PIN T3    IOSTANDARD SSTL18_II      SLEW FAST IN_TERM UNTUNED_SPLIT_50 } [get_ports { ddr2_dq[15] }]

## --- 4. LAN8720A 100BASE-TX RMII Ethernet PHY ---
set_property -dict { PACKAGE_PIN C9    IOSTANDARD LVCMOS33 } [get_ports { ETH_MDC }]
set_property -dict { PACKAGE_PIN A9    IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { ETH_MDIO }]
set_property -dict { PACKAGE_PIN B3    IOSTANDARD LVCMOS33 } [get_ports { ETH_RSTN }]
set_property -dict { PACKAGE_PIN D9    IOSTANDARD LVCMOS33 } [get_ports { ETH_CRSDV }]
set_property -dict { PACKAGE_PIN C10   IOSTANDARD LVCMOS33 } [get_ports { ETH_RXERR }]
set_property -dict { PACKAGE_PIN C11   IOSTANDARD LVCMOS33 } [get_ports { ETH_RXD[0] }]
set_property -dict { PACKAGE_PIN D10   IOSTANDARD LVCMOS33 } [get_ports { ETH_RXD[1] }]
set_property -dict { PACKAGE_PIN B9    IOSTANDARD LVCMOS33 SLEW FAST } [get_ports { ETH_TXEN }]
set_property -dict { PACKAGE_PIN A10   IOSTANDARD LVCMOS33 SLEW FAST } [get_ports { ETH_TXD[0] }]
set_property -dict { PACKAGE_PIN A8    IOSTANDARD LVCMOS33 SLEW FAST } [get_ports { ETH_TXD[1] }]
set_property -dict { PACKAGE_PIN D5    IOSTANDARD LVCMOS33 SLEW FAST } [get_ports { ETH_REFCLK }]

## --- 5. ADT7420 I2C Thermal, ADXL362 SPI MEMS, ADMP421 PDM Mic, S25FL128S QSPI ---
set_property -dict { PACKAGE_PIN C14   IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { TMP_SCL }]
set_property -dict { PACKAGE_PIN C15   IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { TMP_SDA }]

set_property -dict { PACKAGE_PIN E15   IOSTANDARD LVCMOS33 } [get_ports { ACL_MISO }]
set_property -dict { PACKAGE_PIN F14   IOSTANDARD LVCMOS33 } [get_ports { ACL_MOSI }]
set_property -dict { PACKAGE_PIN F15   IOSTANDARD LVCMOS33 } [get_ports { ACL_SCLK }]
set_property -dict { PACKAGE_PIN D15   IOSTANDARD LVCMOS33 } [get_ports { ACL_CSN }]

set_property -dict { PACKAGE_PIN J5    IOSTANDARD LVCMOS33 } [get_ports { M_CLK }]
set_property -dict { PACKAGE_PIN H5    IOSTANDARD LVCMOS33 } [get_ports { M_DATA }]
set_property -dict { PACKAGE_PIN F5    IOSTANDARD LVCMOS33 } [get_ports { M_LRSEL }]

set_property -dict { PACKAGE_PIN K17   IOSTANDARD LVCMOS33 } [get_ports { QSPI_DQ[0] }]
set_property -dict { PACKAGE_PIN K18   IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { QSPI_DQ[1] }]
set_property -dict { PACKAGE_PIN L14   IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { QSPI_DQ[2] }]
set_property -dict { PACKAGE_PIN M14   IOSTANDARD LVCMOS33 PULLUP TRUE } [get_ports { QSPI_DQ[3] }]
set_property -dict { PACKAGE_PIN L13   IOSTANDARD LVCMOS33 } [get_ports { QSPI_CSN }]

## --- 6. LEDs & 8-Digit 7-Segment Telemetry ---
set_property -dict { PACKAGE_PIN H17   IOSTANDARD LVCMOS33 } [get_ports { LED[0] }]
set_property -dict { PACKAGE_PIN K15   IOSTANDARD LVCMOS33 } [get_ports { LED[1] }]
set_property -dict { PACKAGE_PIN J13   IOSTANDARD LVCMOS33 } [get_ports { LED[2] }]
set_property -dict { PACKAGE_PIN N14   IOSTANDARD LVCMOS33 } [get_ports { LED[3] }]
set_property -dict { PACKAGE_PIN R18   IOSTANDARD LVCMOS33 } [get_ports { LED[4] }]
set_property -dict { PACKAGE_PIN V17   IOSTANDARD LVCMOS33 } [get_ports { LED[5] }]
set_property -dict { PACKAGE_PIN U17   IOSTANDARD LVCMOS33 } [get_ports { LED[6] }]
set_property -dict { PACKAGE_PIN U16   IOSTANDARD LVCMOS33 } [get_ports { LED[7] }]
set_property -dict { PACKAGE_PIN V16   IOSTANDARD LVCMOS33 } [get_ports { LED[8] }]
set_property -dict { PACKAGE_PIN T15   IOSTANDARD LVCMOS33 } [get_ports { LED[9] }]
set_property -dict { PACKAGE_PIN U14   IOSTANDARD LVCMOS33 } [get_ports { LED[10] }]
set_property -dict { PACKAGE_PIN T16   IOSTANDARD LVCMOS33 } [get_ports { LED[11] }]
set_property -dict { PACKAGE_PIN V15   IOSTANDARD LVCMOS33 } [get_ports { LED[12] }]
set_property -dict { PACKAGE_PIN V14   IOSTANDARD LVCMOS33 } [get_ports { LED[13] }]
set_property -dict { PACKAGE_PIN V12   IOSTANDARD LVCMOS33 } [get_ports { LED[14] }]
set_property -dict { PACKAGE_PIN V11   IOSTANDARD LVCMOS33 } [get_ports { LED[15] }]

set_property -dict { PACKAGE_PIN R12   IOSTANDARD LVCMOS33 } [get_ports { LED16_B }]
set_property -dict { PACKAGE_PIN M16   IOSTANDARD LVCMOS33 } [get_ports { LED16_G }]
set_property -dict { PACKAGE_PIN R11   IOSTANDARD LVCMOS33 } [get_ports { LED17_G }]
set_property -dict { PACKAGE_PIN N16   IOSTANDARD LVCMOS33 } [get_ports { LED17_R }]

set_property -dict { PACKAGE_PIN T10   IOSTANDARD LVCMOS33 } [get_ports { CA }]
set_property -dict { PACKAGE_PIN R10   IOSTANDARD LVCMOS33 } [get_ports { CB }]
set_property -dict { PACKAGE_PIN K16   IOSTANDARD LVCMOS33 } [get_ports { CC }]
set_property -dict { PACKAGE_PIN K13   IOSTANDARD LVCMOS33 } [get_ports { CD }]
set_property -dict { PACKAGE_PIN P15   IOSTANDARD LVCMOS33 } [get_ports { CE }]
set_property -dict { PACKAGE_PIN T11   IOSTANDARD LVCMOS33 } [get_ports { CF }]
set_property -dict { PACKAGE_PIN L18   IOSTANDARD LVCMOS33 } [get_ports { CG }]
set_property -dict { PACKAGE_PIN H15   IOSTANDARD LVCMOS33 } [get_ports { DP }]

set_property -dict { PACKAGE_PIN J17   IOSTANDARD LVCMOS33 } [get_ports { AN[0] }]
set_property -dict { PACKAGE_PIN J18   IOSTANDARD LVCMOS33 } [get_ports { AN[1] }]
set_property -dict { PACKAGE_PIN T9    IOSTANDARD LVCMOS33 } [get_ports { AN[2] }]
set_property -dict { PACKAGE_PIN J14   IOSTANDARD LVCMOS33 } [get_ports { AN[3] }]
set_property -dict { PACKAGE_PIN P14   IOSTANDARD LVCMOS33 } [get_ports { AN[4] }]
set_property -dict { PACKAGE_PIN T14   IOSTANDARD LVCMOS33 } [get_ports { AN[5] }]
set_property -dict { PACKAGE_PIN K2    IOSTANDARD LVCMOS33 } [get_ports { AN[6] }]
set_property -dict { PACKAGE_PIN U13   IOSTANDARD LVCMOS33 } [get_ports { AN[7] }]

## --- 7. Silicon Characterization Exceptions (Ring Oscillators & Swept Fine-PS Clocks) ---
set_property ALLOW_COMBINATORIAL_LOOPS TRUE [get_nets -hierarchical -filter {NAME =~ *u_ro_reg*/*}]
set_property SEVERITY {Warning} [get_drc_checks LUTLP-1]
set_property SEVERITY {Warning} [get_drc_checks NSTD-1]

## False-path intentional asynchronous CDC / Phase-Shmoo characterization crossings
set_false_path -to [get_cells -hierarchical -filter {NAME =~ *swept_capt_q_reg*}]
set_false_path -from [get_cells -hierarchical -filter {NAME =~ *swept_capt_q_reg*}]
set_false_path -to [get_cells -hierarchical -filter {NAME =~ *golden_q1_reg*}]
set_false_path -to [get_cells -hierarchical -filter {NAME =~ *tdc_capt_q_reg*}]
set_false_path -from [get_cells -hierarchical -filter {NAME =~ *tdc_capt_q_reg*}]
set_false_path -to [get_cells -hierarchical -filter {NAME =~ *ff_meta_q_reg*}]
set_false_path -from [get_cells -hierarchical -filter {NAME =~ *ff_meta_q_reg*}]
set_false_path -to [get_cells -hierarchical -filter {NAME =~ *meta_early_neg_q_reg*}]
set_false_path -from [get_cells -hierarchical -filter {NAME =~ *meta_early_neg_q_reg*}]
