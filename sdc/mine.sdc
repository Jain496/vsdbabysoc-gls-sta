# MY RUN: period 13.50 ns, uncertainty setup 0.15 / hold 0.10
create_clock -name clk -period 13.50 [get_pins pll/CLK]
set_clock_uncertainty -setup 0.15 [get_clocks clk]
set_clock_uncertainty -hold  0.10 [get_clocks clk]
