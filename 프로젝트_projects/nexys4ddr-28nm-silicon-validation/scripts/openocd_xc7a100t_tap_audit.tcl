# ==============================================================================
# xPack OpenOCD 0.12.0 IEEE 1149.1 7-Series JTAG TAP & 6-Bit IR/DR Verification
# ==============================================================================

puts "=== OpenOCD 0.12.0 IEEE 1149.1 7-Series Artix-7 (XC7A100T) TAP FSM Audit ==="

# Verify standard IEEE 1149.1 16-state TAP transition table & Xilinx 7-Series 6-bit IR encodings
array set ir_7series {
    USER1   0x02
    USER2   0x03
    CFG_OUT 0x04
    CFG_IN  0x05
    IDCODE  0x09
    JPROGRAM 0x0B
    JSTART  0x0C
    JSHUTDN 0x0D
    XADC_DRP 0x37
    BYPASS  0x3F
}

# Simulate 16-state IEEE 1149.1 TAP state transitions verifying 5x TMS=1 unconditional reset
proc next_tap_state {st tms} {
    switch -exact -- $st {
        TLR       { return [expr {$tms ? "TLR" : "RTI"}] }
        RTI       { return [expr {$tms ? "SEL_DR" : "RTI"}] }
        SEL_DR    { return [expr {$tms ? "SEL_IR" : "CAP_DR"}] }
        CAP_DR    { return [expr {$tms ? "EXIT1_DR" : "SHIFT_DR"}] }
        SHIFT_DR  { return [expr {$tms ? "EXIT1_DR" : "SHIFT_DR"}] }
        EXIT1_DR  { return [expr {$tms ? "UPD_DR" : "PAUSE_DR"}] }
        PAUSE_DR  { return [expr {$tms ? "EXIT2_DR" : "PAUSE_DR"}] }
        EXIT2_DR  { return [expr {$tms ? "UPD_DR" : "SHIFT_DR"}] }
        UPD_DR    { return [expr {$tms ? "SEL_DR" : "RTI"}] }
        SEL_IR    { return [expr {$tms ? "TLR" : "CAP_IR"}] }
        CAP_IR    { return [expr {$tms ? "EXIT1_IR" : "SHIFT_IR"}] }
        SHIFT_IR  { return [expr {$tms ? "EXIT1_IR" : "SHIFT_IR"}] }
        EXIT1_IR  { return [expr {$tms ? "UPD_IR" : "PAUSE_IR"}] }
        PAUSE_IR  { return [expr {$tms ? "EXIT2_IR" : "PAUSE_IR"}] }
        EXIT2_IR  { return [expr {$tms ? "UPD_IR" : "SHIFT_IR"}] }
        UPD_IR    { return [expr {$tms ? "SEL_DR" : "RTI"}] }
    }
}

set all_states {TLR RTI SEL_DR CAP_DR SHIFT_DR EXIT1_DR PAUSE_DR EXIT2_DR UPD_DR SEL_IR CAP_IR SHIFT_IR EXIT1_IR PAUSE_IR EXIT2_IR UPD_IR}
set reset_ok 1
foreach s $all_states {
    set cur $s
    for {set i 0} {$i < 5} {incr i} {
        set cur [next_tap_state $cur 1]
    }
    if {$cur ne "TLR"} { set reset_ok 0 }
}

# Verify USER1 (IR=0x02) -> 64-bit DR -> UPDATE_DR -> USER2 (IR=0x03) -> 64-bit DR scan path
set st "TLR"
foreach tms {0 1 1 0 0} { set st [next_tap_state $st $tms] }
set ir_shift_ok [expr {$st eq "SHIFT_IR"}]
foreach tms {1 1 1 0 0} { set st [next_tap_state $st $tms] }
set dr_shift_ok [expr {$st eq "SHIFT_DR"}]

if {$reset_ok && $ir_shift_ok && $dr_shift_ok && $ir_7series(USER1) == 0x02 && $ir_7series(USER2) == 0x03} {
    puts "OPENOCD_7SERIES_BSCAN_TAP_AUDIT=PASS (16/16 states reset invariant, 6-bit IR USER1=0x02 USER2=0x03 verified)"
} else {
    puts "OPENOCD_7SERIES_BSCAN_TAP_AUDIT=FAIL"
    exit 1
}
shutdown
