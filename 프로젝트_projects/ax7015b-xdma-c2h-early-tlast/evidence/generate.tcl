# Generate only the XDMA IP in an empty working directory. Use vivado -mode batch -source generate.tcl
# No hardware manager, board, driver, synthesis or implementation is involved.
set ver [version -short]
if {[string match "2025.2*" $ver]} {
    set ipver "4.2"
} elseif {[string match "2024.1*" $ver]} {
    set ipver "4.1"
} else { error "Expected Vivado 2025.2 or 2024.1" }
if {[file exists ./fresh]} {error "Select an empty directory"}
set part xc7z015clg485-2
set mod design_1_xdma_0_0
puts "AUDIT_TOOL [version]"
create_project clean ./fresh -part $part
config_ip_cache -disable_cache
set_property target_language Verilog [current_project]
set vlnv xilinx.com:ip:xdma:$ipver
set def [get_ipdefs -all $vlnv]
if {[llength $def] != 1} {error "Unexpected IP catalog entry"}
puts "AUDIT_CATALOG $vlnv [get_property XML_FILE_NAME $def]"
create_ip -vlnv $vlnv -module_name $mod
set ip [get_ips $mod]
set cfg [list CONFIG.PF0_DEVICE_ID_mqdma {9022} CONFIG.PF0_SRIOV_VF_DEVICE_ID {0000} CONFIG.PF2_DEVICE_ID_mqdma {9022} CONFIG.PF3_DEVICE_ID_mqdma {9022} CONFIG.axisten_freq {125} CONFIG.copy_pf0 {true} CONFIG.enable_gen4 {false} CONFIG.pcie_id_if {false} CONFIG.pf0_device_id {7022} CONFIG.pf1_bar0_scale {Kilobytes} CONFIG.pf1_bar0_size {128} CONFIG.pf1_bar1_enabled {false} CONFIG.pl_link_cap_max_link_speed {5.0_GT/s} CONFIG.pl_link_cap_max_link_width {X2} CONFIG.plltype {QPLL1}]
set_property -dict $cfg $ip
foreach {k v} $cfg {puts "AUDIT_CFG $k requested=$v actual=[get_property $k $ip]"}
puts "AUDIT_MM [get_property CONFIG.xdma_axi_intf_mm $ip]"
if {[get_property CONFIG.xdma_axi_intf_mm $ip] ne "AXI_Memory_Mapped"} {error "Wrong interface"}
generate_target all $ip
set path [glob -nocomplain ./fresh/clean.gen/sources_1/ip/$mod/xdma_v*/hdl/verilog/${mod}_dma_req.sv]
if {[llength $path]!=1} {error "Check formatter path"}
file copy [lindex $path 0] ./fresh_dma_req.sv
file copy ./fresh/clean.srcs/sources_1/ip/$mod/${mod}.xci ./fresh.xci
puts "AUDIT_GENERATED [file size ./fresh_dma_req.sv] bytes"
close_project
exit

# Author: Yoon Il Pyung | Email: dlfvud777@naver.com | GitHub: https://github.com/yoonip
