# Vivado Tcl template. Call once per crossing of ONE FIFO, after synthesis.
# Each collection must identify register cells, not ports or the entire hierarchy.
# Delay and skew budgets are in ns. Do not override these paths with clock groups.
proc constrain_fifo_gray {source_cells first_cells nbits max_ns skew_ns} {
    if {$nbits < 3 || [llength $source_cells] != $nbits ||
        [llength $first_cells] != $nbits} {
        error "FIFO Gray endpoints missing or ambiguous"
    }
    if {$max_ns <= 0 || $skew_ns <= 0} {
        error "FIFO Gray timing budgets must be positive"
    }
    foreach cell $first_cells {
        if {![get_property ASYNC_REG $cell]} {
            error "Missing ASYNC_REG on $cell"
        }
    }
    set_max_delay -datapath_only -from $source_cells -to $first_cells $max_ns
    set_bus_skew -from $source_cells -to $first_cells $skew_ns
}
# Example only for A=3, after selecting and reviewing four actual cell sets.
# constrain_fifo_gray $wgray_regs $wgray_r1_regs 4 3.40 3.20
# constrain_fifo_gray $rgray_regs $rgray_w1_regs 4 4.40 3.20
# Check all first-to-second-stage paths separately against local timing.
# Inspect the data memory paths independently before accepting any CDC waiver.

