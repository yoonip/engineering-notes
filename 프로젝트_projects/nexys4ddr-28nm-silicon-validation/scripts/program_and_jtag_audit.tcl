# ==============================================================================
# Live JTAG Bitstream Programming & Custom BSCANE2 (USER1/USER2) Raw TAP Audit
# Target: Digilent Nexys 4 DDR (210292646115A -> xc7a100t_0)
# ==============================================================================

set root_dir [file normalize [file join [file dirname [info script]] ".."]]
set bit_path [file join $root_dir "build/nexys4ddr_psv_top.bit"]
set ev_path  [file join $root_dir "evidence/jtag_bscan_live_audit.json"]

open_hw_manager
connect_hw_server -allow_non_jtag

set target ""
foreach t [get_hw_targets] {
    if {[string match "*210292*" $t] || [string match "*Digilent*" $t]} {
        set target $t
        break
    }
}
if {$target eq ""} {
    set target [lindex [get_hw_targets] 0]
}

puts "Opening JTAG target: $target"
open_hw_target $target

set dev [lindex [get_hw_devices xc7a100t*] 0]
current_hw_device $dev
refresh_hw_device $dev

set idcode_hex [get_property IDCODE_HEX $dev]
set fuse_dna   [get_property REGISTER.EFUSE.FUSE_DNA $dev]
puts "Pre-Program IDCODE=0x$idcode_hex, FUSE_DNA=0x$fuse_dna"

set_property PROGRAM.FILE $bit_path $dev
program_hw_devices $dev
refresh_hw_device $dev

set done_pin [get_property REGISTER.CONFIG_STATUS.BIT14_DONE_PIN $dev]
puts "Post-Program DONE_PIN=$done_pin"

# Sample post-program live XADC via JTAG System Monitor before switching target to raw jtag_mode
set mons [get_hw_sysmons -of_objects $dev]
set jtag_temp "0.0"
set jtag_vccint "0.0"
set jtag_vccaux "0.0"
if {[llength $mons] > 0} {
    refresh_hw_sysmon [lindex $mons 0]
    set jtag_temp   [get_property TEMPERATURE [lindex $mons 0]]
    set jtag_vccint [get_property VCCINT [lindex $mons 0]]
    set jtag_vccaux [get_property VCCAUX [lindex $mons 0]]
}

# Close high-level mode and reopen target in low-level IEEE 1149.1 raw JTAG scan mode (`-jtag_mode on`)
close_hw_target $target
open_hw_target -jtag_mode on $target

# Helper proc: Execute 64-bit Custom BSCANE2 DTM Transaction (USER1 IR=0x02, USER2 IR=0x03)
proc bscan_mmio_tx {we addr16 wdata32} {
    set flags [expr {$we ? 0xC000 : 0x8000}]
    set hi32  [expr {(($flags & 0xFFFF) << 16) | ($addr16 & 0xFFFF)}]
    set cmd_hex [format "%08x%08x" $hi32 [expr {$wdata32 & 0xFFFFFFFF}]]

    # Shift 6-bit IR = 0x02 (USER1) and 64-bit Command DR -> exits through UPDATE-DR into IDLE!
    run_state_hw_jtag RESET
    run_state_hw_jtag IDLE
    scan_ir_hw_jtag 6 -tdi 02
    scan_dr_hw_jtag 64 -tdi $cmd_hex
    run_state_hw_jtag IDLE

    # Wait 5 ms for CDC + 100 MHz internal MMIO bus ACK, then read 64-bit response from USER2 (IR = 0x03)
    after 5
    scan_ir_hw_jtag 6 -tdi 03
    set rsp_hex [scan_dr_hw_jtag 64 -tdi 0000000000000000]
    run_state_hw_jtag IDLE
    return [string toupper $rsp_hex]
}

# Wait 10 ms for MMCM lock, DNA_PORT shift, DDR2 240-us JEDEC init & QSPI auto-probe to finish
after 15

set rsp_magic  [bscan_mmio_tx 0 0x0000 0x00000000]
set rsp_status [bscan_mmio_tx 0 0x000C 0x00000000]
set rsp_dna_lo [bscan_mmio_tx 0 0x0010 0x00000000]
set rsp_dna_hi [bscan_mmio_tx 0 0x0014 0x00000000]
# Write signature 0x55AA7100 to SCRATCH_REG (0x0028) over raw JTAG BSCANE2 so UART COM5 can verify dual-master coherence!
set rsp_wr_scr [bscan_mmio_tx 1 0x0028 0x55AA7100]
set rsp_rd_scr [bscan_mmio_tx 0 0x0028 0x00000000]

puts "BSCANE2_MAGIC_RSP : 0x$rsp_magic"
puts "BSCANE2_STATUS_RSP: 0x$rsp_status"
puts "BSCANE2_DNA_LO_RSP: 0x$rsp_dna_lo"
puts "BSCANE2_DNA_HI_RSP: 0x$rsp_dna_hi"
puts "BSCANE2_SCRATCH_RD: 0x$rsp_rd_scr"

set fp [open $ev_path "w"]
puts $fp "\{"
puts $fp "  \"jtag_target\": \"$target\","
puts $fp "  \"idcode_hex\": \"0x$idcode_hex\","
puts $fp "  \"jtag_efuse_dna_hex\": \"0x$fuse_dna\","
puts $fp "  \"done_pin\": $done_pin,"
puts $fp "  \"jtag_sysmon\": \{\"temp_c\": $jtag_temp, \"vccint_v\": $jtag_vccint, \"vccaux_v\": $jtag_vccaux\},"
puts $fp "  \"bscan_user1_user2_raw_audit\": \{"
puts $fp "    \"rsp_arch_magic_64b\": \"0x$rsp_magic\","
puts $fp "    \"rsp_sys_status_64b\": \"0x$rsp_status\","
puts $fp "    \"rsp_dna_lo_64b\": \"0x$rsp_dna_lo\","
puts $fp "    \"rsp_dna_hi_64b\": \"0x$rsp_dna_hi\","
puts $fp "    \"rsp_scratch_poke_readback_64b\": \"0x$rsp_rd_scr\""
puts $fp "  \}"
puts $fp "\}"
close $fp

close_hw_target $target
disconnect_hw_server
close_hw_manager
puts "JTAG_PROGRAM_AND_BSCAN_AUDIT_OK"
exit
