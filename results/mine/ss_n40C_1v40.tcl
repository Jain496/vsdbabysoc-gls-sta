read_liberty src/lib_sta/sky130_fd_sc_hd__ss_n40C_1v40.lib
read_liberty src/lib_sta/avsdpll.lib
read_liberty src/lib_sta/avsddac.lib
read_verilog output/synth/vsdbabysoc.synth.v
link_design vsdbabysoc
read_sdc ../vsdbabysoc-gls-sta/sdc/mine.sdc
puts "=== SETUP (max) ==="
report_checks -path_delay max -digits 4
puts "=== HOLD (min) ==="
report_checks -path_delay min -digits 4
puts "=== SUMMARY ==="
report_worst_slack -max -digits 4
report_worst_slack -min -digits 4
report_wns -max -digits 4
report_wns -min -digits 4
report_tns -max -digits 4
report_tns -min -digits 4
exit
