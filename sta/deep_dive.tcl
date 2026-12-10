# Step 5: deep dive at ss_100C_1v40 with MY constraints
read_liberty src/lib/sky130_fd_sc_hd__ss_100C_1v40.lib
read_liberty src/lib_sta/avsdpll.lib
read_liberty src/lib_sta/avsddac.lib
read_verilog output/synth/vsdbabysoc.synth.v
link_design vsdbabysoc
read_sdc ../vsdbabysoc-gls-sta/sdc/mine.sdc
puts "################ WORST SETUP PATH ################"
report_checks -path_delay max -fields {slew cap input_pins fanout} -digits 4
puts "################ WORST HOLD PATH #################"
report_checks -path_delay min -fields {slew cap input_pins fanout} -digits 4
exit
