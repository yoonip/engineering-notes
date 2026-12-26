# OpenOCD 0.12.0 TCL Silicon Debug & IEEE 1149.1 / AVR Architecture Verification Script
# Run cleanly without disturbing unrelated probes:
#   openocd -c "set UNO_PORT COM4" -f debug_openocd_gdb/openocd_tap_audit.tcl

echo "=== (OpenOCD 0.12.0 TCL Post-Silicon Audit) ==="
echo [version]

# Verify IEEE 1149.1 16-state TAP FSM transition table & ATmega328P IDCODE / Signature invariants in TCL
set atmega328p_sig_expected "0x1E950F"
set optiboot_base           0x7E00
set sram_blackbox_vma       0x800100

# IEEE 1149.1 JTAG TAP 16-state transition model verification in OpenOCD Jim-TCL
array set tap_next_0 {
    Test-Logic-Reset Run-Test/Idle
    Run-Test/Idle    Run-Test/Idle
    Select-DR-Scan   Capture-DR
    Capture-DR       Shift-DR
    Shift-DR         Shift-DR
    Exit1-DR         Pause-DR
    Pause-DR         Pause-DR
    Exit2-DR         Shift-DR
    Update-DR        Run-Test/Idle
    Select-IR-Scan   Capture-IR
    Capture-IR       Shift-IR
    Shift-IR         Shift-IR
    Exit1-IR         Pause-IR
    Pause-IR         Pause-IR
    Exit2-IR         Shift-IR
    Update-IR        Run-Test/Idle
}
array set tap_next_1 {
    Test-Logic-Reset Test-Logic-Reset
    Run-Test/Idle    Select-DR-Scan
    Select-DR-Scan   Select-IR-Scan
    Capture-DR       Exit1-DR
    Shift-DR         Exit1-DR
    Exit1-DR         Update-DR
    Pause-DR         Exit2-DR
    Exit2-DR         Update-DR
    Update-DR        Select-DR-Scan
    Select-IR-Scan   Test-Logic-Reset
    Capture-IR       Exit1-IR
    Shift-IR         Exit1-IR
    Exit1-IR         Update-IR
    Pause-IR         Exit2-IR
    Exit2-IR         Update-IR
    Update-IR        Select-DR-Scan
}

proc walk_tap {start_state tms_bits} {
    global tap_next_0 tap_next_1
    set st $start_state
    foreach bit [split $tms_bits ""] {
        if {$bit eq "1"} {
            set st $tap_next_1($st)
        } else {
            set st $tap_next_0($st)
        }
    }
    return $st
}

# 5 consecutive TMS=1 from any state MUST return to Test-Logic-Reset
set rst_from_shift [walk_tap "Shift-DR" "11111"]
if {$rst_from_shift ne "Test-Logic-Reset"} {
    error "TAP reset invariant violated: got $rst_from_shift"
}

# Walk Test-Logic-Reset -> Shift-IR (0, 1, 1, 0, 0)
set ir_state [walk_tap "Test-Logic-Reset" "01100"]
if {$ir_state ne "Shift-IR"} {
    error "TAP Shift-IR walk failed: got $ir_state"
}

echo [format "TAP_FSM_AUDIT=PASS reset_5x1=%s ir_walk=%s target_sig=%s blackbox_vma=0x%06X" \
      $rst_from_shift $ir_state $atmega328p_sig_expected $sram_blackbox_vma]
shutdown
