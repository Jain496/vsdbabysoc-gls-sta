#!/usr/bin/env bash
# Run from the VSDBabySoC repo root:  bash ../vsdbabysoc-gls-sta/gls/run_gls.sh
set -euo pipefail
P=../vsdbabysoc-gls-sta
mkdir -p output/synth output/pre_synth_sim output/post_synth_sim $P/results/gls

echo "[1/4] Yosys synthesis"
yosys -s $P/yosys/synth.ys | tee output/synth/synth.log

echo "[2/4] Pre-synthesis (RTL) simulation"
iverilog -o output/pre_synth_sim/pre_synth_sim.out -DPRE_SYNTH_SIM src/module/testbench.v \
  -I src/include -I src/module -I output/compiled_tlv
(cd output/pre_synth_sim && ./pre_synth_sim.out)

echo "[3/4] Post-synthesis (gate-level) simulation"
iverilog -o output/post_synth_sim/post_synth_sim.out -DPOST_SYNTH_SIM -DFUNCTIONAL '-DUNIT_DELAY=#1' \
  src/module/testbench.v -I src/include -I src/module -I src/gls_model -I output/synth
(cd output/post_synth_sim && ./post_synth_sim.out)

echo "[4/4] Compare at the 61.32 us checkpoint"
python3 $P/scripts/gls_compare.py output/pre_synth_sim/pre_synth_sim.vcd \
  output/post_synth_sim/post_synth_sim.vcd --time-us 61.32 | tee $P/results/gls/compare_61.32us.txt
cp output/synth/vsdbabysoc.synth.v output/synth/synth.log $P/results/gls/
