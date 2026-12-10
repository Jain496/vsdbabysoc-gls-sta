# REFERENCE: clock only. No uncertainty, no I/O delays.
create_clock -name clk -period 10 [get_pins pll/CLK]
