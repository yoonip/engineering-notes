# ==============================================================================
# Pure-CLI Non-Project In-Memory Vivado 2024.1 Physical Implementation Flow
# Target Silicon: Xilinx Artix-7 XC7A100T-1CSG324C (Digilent Nexys 4 DDR)
# ==============================================================================

set root_dir [file normalize [file join [file dirname [info script]] ".."]]
set build_dir [file join $root_dir "build"]
set rpt_dir   [file join $build_dir "reports"]
set ev_dir    [file join $root_dir "evidence"]
file mkdir $build_dir
file mkdir $rpt_dir
file mkdir $ev_dir

set part_name "xc7a100tcsg324-1"
set_part $part_name
set_param general.maxThreads 8

puts "=== \[1/6\] Reading SystemVerilog RTL & Factory Constraints ==="
read_verilog -sv [list \
    [file join $root_dir "rtl/core/uart_crc16_mmio_bridge.sv"] \
    [file join $root_dir "rtl/track1_physics/die_dna_and_xadc_mon.sv"] \
    [file join $root_dir "rtl/track1_physics/mmcm_ps_shmoo_and_power_virus.sv"] \
    [file join $root_dir "rtl/track1_physics/carry4_tdc_ro_metastability.sv"] \
    [file join $root_dir "rtl/track2_ddr2/ddr2_direct_phy_characterizer.sv"] \
    [file join $root_dir "rtl/track3_safety_dft/bscan_jtag_dtm_and_trace.sv"] \
    [file join $root_dir "rtl/track3_safety_dft/icap_seu_ecc_and_tmr.sv"] \
    [file join $root_dir "rtl/track3_peripherals/onboard_multichip_slt.sv"] \
    [file join $root_dir "rtl/top/nexys4ddr_psv_top.sv"] \
]

read_xdc [file join $root_dir "rtl/constraints/nexys4ddr_silicon_val.xdc"]

puts "=== \[2/6\] Running 28nm RTL Synthesis (xc7a100tcsg324-1) ==="
synth_design -top nexys4ddr_psv_top -part $part_name

# Separate asynchronous clock domains cleanly so router focuses 100% on real synchronous paths
catch {
    set c_sys [get_clocks -of_objects [get_pins u_mmcm_shmoo_pv/u_mmcm_adv/CLKOUT2]]
    set c_eth [get_clocks -of_objects [get_pins u_mmcm_shmoo_pv/u_mmcm_adv/CLKOUT3]]
    set c_200 [get_clocks -of_objects [get_pins {u_mmcm_shmoo_pv/u_mmcm_adv/CLKOUT0 u_mmcm_shmoo_pv/u_mmcm_adv/CLKOUT1 u_mmcm_shmoo_pv/u_mmcm_adv/CLKOUT4}]]
    set_clock_groups -asynchronous -group $c_sys -group $c_200 -group $c_eth
}

# Async clock group between JTAG BSCANE2 TCK and internal MMCM clocks
set bscan_tcks [get_pins -quiet -hierarchical -filter {NAME =~ *u_bscan_user*/TCK}]
if {[llength $bscan_tcks] > 0} {
    create_clock -name jtag_tck_u1 -period 33.333 [lindex $bscan_tcks 0]
    if {[llength $bscan_tcks] > 1} {
        create_clock -name jtag_tck_u2 -period 33.333 [lindex $bscan_tcks 1]
        set_clock_groups -asynchronous -group [get_clocks {jtag_tck_u1 jtag_tck_u2}]
    } else {
        set_clock_groups -asynchronous -group [get_clocks {jtag_tck_u1}]
    }
}

puts "=== \[3/6\] Physical Die Floorplanning: 5-Region Spatial Ring-Oscillator Mesh ==="
# Query physical clock regions on XC7A100T and assign RO[0..4] across distinct die quadrants
# (Exclude X1Y1 which hosts Bank 34 DDR2 SelectIO so DDR2 routing has zero interference)
set all_crs [lsort [get_clock_regions]]
puts "Available XC7A100T Clock Regions: $all_crs"
set ro_target_crs [list]
foreach cr $all_crs {
    set cr_name [get_property NAME $cr]
    if {$cr_name ne "X1Y1" && [llength $ro_target_crs] < 5} {
        lappend ro_target_crs $cr_name
    }
}
puts "Selected 5 Spatial RO Clock Regions: $ro_target_crs"

for {set idx 0} {$idx < [llength $ro_target_crs]} {incr idx} {
    set cr_name [lindex $ro_target_crs $idx]
    set ro_cell [get_cells -quiet "u_tdc_ro_meta/u_ro_reg${idx}"]
    if {[llength $ro_cell] > 0} {
        set pb_name "pblock_spatial_ro${idx}"
        create_pblock $pb_name
        resize_pblock $pb_name -add "CLOCKREGION_${cr_name}:CLOCKREGION_${cr_name}"
        add_cells_to_pblock $pb_name $ro_cell
    }
}

puts "=== \[4/6\] Running opt_design, place_design & route_design ==="
opt_design -directive RuntimeOptimized
place_design -directive RuntimeOptimized
route_design -directive RuntimeOptimized

puts "=== \[5/6\] Generating Timing, Utilization, Power & Silicon Coordinate Reports ==="
report_utilization -file [file join $rpt_dir "utilization.rpt"]
report_timing_summary -file [file join $rpt_dir "timing_summary.rpt"]
report_power -file [file join $rpt_dir "power_summary.rpt"]
report_clock_utilization -file [file join $rpt_dir "clock_utilization.rpt"]

# Extract exact physical SLICE_X/Y coordinates of all 5 Ring Oscillators & TDC start/end CARRY4
set wns [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -setup]]
set whs [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -hold]]
set lut_used [llength [get_cells -hierarchical -filter {PRIMITIVE_GROUP == LUT}]]
set ff_used  [llength [get_cells -hierarchical -filter {PRIMITIVE_GROUP == FLOP_LATCH}]]
set carry_used [llength [get_cells -hierarchical -filter {REF_NAME == CARRY4}]]

set json_fp [open [file join $ev_dir "vivado_physical_implementation.json"] "w"]
puts $json_fp "\{"
puts $json_fp "  \"part\": \"$part_name\","
puts $json_fp "  \"vivado_version\": \"[version -short]\","
puts $json_fp "  \"wns_ns\": $wns,"
puts $json_fp "  \"whs_ns\": $whs,"
puts $json_fp "  \"primitive_counts\": \{\"lut_cells\": $lut_used, \"ff_cells\": $ff_used, \"carry4_chains\": $carry_used\},"
puts $json_fp "  \"spatial_ring_oscillators\": \["
for {set idx 0} {$idx < 5} {incr idx} {
    set nand_cell [get_cells -quiet "u_tdc_ro_meta/u_ro_reg${idx}/u_ro_nand"]
    set loc_str "UNPLACED"
    set cr_str  "UNKNOWN"
    if {[llength $nand_cell] > 0} {
        set loc_str [get_property LOC $nand_cell]
        set cr_str  [get_property CLOCK_REGION $nand_cell]
    }
    set comma [expr {$idx < 4 ? "," : ""}]
    puts $json_fp "    \{\"ro_index\": $idx, \"clock_region\": \"$cr_str\", \"anchor_slice\": \"$loc_str\"\}$comma"
}
puts $json_fp "  \],"
set tdc0 [get_cells -quiet "u_tdc_ro_meta/g_tdc_carry4\[0\].g_first.u_c4_0"]
set tdc31 [get_cells -quiet "u_tdc_ro_meta/g_tdc_carry4\[31\].g_next.u_c4_n"]
set tdc0_loc [expr {[llength $tdc0] > 0 ? [get_property LOC $tdc0] : "NA"}]
set tdc31_loc [expr {[llength $tdc31] > 0 ? [get_property LOC $tdc31] : "NA"}]
puts $json_fp "  \"carry4_tdc_128tap_span\": \{\"tap0_slice\": \"$tdc0_loc\", \"tap127_slice\": \"$tdc31_loc\"\}"
puts $json_fp "\}"
close $json_fp

puts "=== \[6/6\] Writing Compressed 28nm Bitstream ==="
set bit_path [file join $build_dir "nexys4ddr_psv_top.bit"]
write_bitstream -force $bit_path
puts "BITSTREAM_READY: $bit_path (WNS=${wns}ns, WHS=${whs}ns)"
exit
