# VSDBabySoC: Gate-Level Simulation and Multi-Corner STA

Gate-level simulation (Yosys + Icarus Verilog) and static timing analysis (OpenSTA) of **VSDBabySoC** across 13 PVT corners of `sky130_fd_sc_hd`, comparing a reference constraint set with a custom one.

| Parameter | Reference | My run |
|---|---|---|
| Clock on `pll/CLK` | 10 ns | **13.50 ns** |
| Clock uncertainty | none | setup **0.15 ns**, hold **0.10 ns** |
| Focus corner | none | **ss_100C_1v40** |
| GLS checkpoint | none | **61.32 us** |

**Tools:** Yosys 0.52, Icarus Verilog, GTKWave, OpenSTA 3.2.0, Python (pandas, matplotlib), Ubuntu 26.04 on WSL.

**Links:** [VSDBabySoC](https://github.com/manili/VSDBabySoC) · [OpenSTA](https://github.com/The-OpenROAD-Project/OpenSTA) · [Day 19 loop reference](https://github.com/arunkpv/vsd-hdp/blob/main/docs/Day_19.md)

## Reproducibility notes
- `rvmyth.tlv` was converted to Verilog with `sandpiper-saas`, using the same command as the repo Makefile.
- Yosys and OpenSTA were run natively, not in the Docker image used by the repo Makefile. `yosys/synth.ys` is the repo's own `src/script/yosys.ys` with the paths adjusted.
- OpenSTA 3.2.0 rejects the `//` comments in `avsdpll.lib` (15 lines). They were converted to `/* */` in a copy of the library (`lib_patched/avsdpll.lib`). Nothing else was changed, and the original repo files are untouched.

---

## 1. Hand-drawn flow diagram (GLS + STA)
![Hand-drawn flow diagram](images/handdrawn/01_flow_diagram.jpeg)

---

## 2. Step 1: GLS vs RTL
Synthesis script: [`yosys/synth.ys`](yosys/synth.ys), tt_025C_1v80 library, 5893 cells. Run script: [`gls/run_gls.sh`](gls/run_gls.sh).

![Yosys cell statistics](images/sta_reports/yosys_stat.png)

At **t = 61.32 us** the two simulations agree:

| Signal | Pre-synthesis (RTL) | Post-synthesis (GLS) | Match |
|---|---|---|---|
| `RV_TO_DAC[9:0]` | `0000011100` (28) | `0000011100` (28) | yes |
| `OUT` | 0 | 0 | yes |

`OUT` reads 0 in both runs, so that match is weak evidence on its own. The `RV_TO_DAC` match is the primary proof of equivalence. The last change of `RV_TO_DAC` before the checkpoint is at 61.232188 us in RTL and 61.233188 us in GLS.

| RTL at 61.32 us | Gate level at 61.32 us |
|---|---|
| ![RTL](images/waveforms/pre_synth_6132us.png) | ![GLS](images/waveforms/post_synth_6132us.png) |

![Compare script output](images/waveforms/gls_compare_6132us.png)

### Start-up differences (X values and reset)
The testbench holds `reset` low until 20 ns and pulses it high from 20 ns to 120 ns. All registers start undefined, so `RV_TO_DAC` is X in both runs. The first defined value (17) is loaded at **162.5 ns** in RTL and at **163.5 ns** in the gate-level run. The 1 ns lag is the unit delay (`#1`) on the gate-level flip-flops, and the same 1 ns offset is seen at the checkpoint. Gate-level flip-flops also start as X, and X spreads through the logic until clocked values replace it. After the first defined value, both runs follow the same sequence. `OUT` is a `real` variable and reads 0 from time zero in both runs.

| RTL start-up | Gate-level start-up |
|---|---|
| ![RTL start](images/waveforms/pre_synth_startup.png) | ![GLS start](images/waveforms/post_synth_startup.png) |

---

## 3. Step 2: Reference STA (10 ns, no uncertainty, no I/O delays)
SDC: [`sdc/ref.sdc`](sdc/ref.sdc). Raw data: [`results/ref/summary.csv`](results/ref/summary.csv).

| Corner | Worst setup (ns) | Worst hold (ns) | WNS (ns) | TNS (ns) |
|---|---|---|---|---|
| tt_025C_1v80 | -0.0419 | 0.3096 | -0.0419 | -4.3450 |
| ff_100C_1v65 | 1.3464 | 0.2491 | 0.0 | 0.0 |
| ff_100C_1v95 | 2.7659 | 0.1960 | 0.0 | 0.0 |
| ff_n40C_1v56 | -0.0622 | 0.2915 | -0.0622 | -8.0679 |
| ff_n40C_1v65 | 0.9603 | 0.2551 | 0.0 | 0.0 |
| ff_n40C_1v76 | 1.8565 | 0.2243 | 0.0 | 0.0 |
| ss_100C_1v40 | -14.4015 | 0.9053 | -14.4015 | -9215.7197 |
| ss_100C_1v60 | -7.5384 | 0.6420 | -7.5384 | -3904.4185 |
| ss_n40C_1v28 | -77.8905 | 1.8296 | -77.8905 | -40451.4297 |
| ss_n40C_1v35 | -46.5748 | 1.3475 | -46.5748 | -25919.9082 |
| ss_n40C_1v40 | -34.2707 | 1.1249 | -34.2707 | -19447.3887 |
| ss_n40C_1v44 | -28.3124 | 0.9909 | -28.3124 | -15705.5146 |
| ss_n40C_1v76 | -5.7641 | 0.5038 | -5.7641 | -2906.1963 |

![Reference table](images/sta_reports/ref_summary.png)

---

## 4. Step 3: Prediction (hand-written before Step 4)
**Hand-written calculation:**

![Hand prediction: calculation](images/handdrawn/02_prediction_calc.jpeg)

**Hand-drawn sketch of the expected setup-slack-vs-corner graph:**

![Hand prediction: graph sketch](images/handdrawn/02_prediction_graph.jpeg)

```
Setup slack = T - U_setup - (data arrival + t_setup)
S_new = S_ref + (13.50 - 10) - 0.15 = S_ref + 3.35 ns
H_new = H_ref - 0.10 ns            (hold slack does not depend on the period)

At ss_100C_1v40:
  S_new = -14.4015 + 3.35 = -11.0515 ns
  H_new =   0.9053 - 0.10 =  +0.8053 ns
```
Assumptions: the same path stays the worst, the clock is ideal and cell delays do not change. WNS equals the worst slack while it is negative. TNS cannot be predicted from the worst slack, because it sums every failing endpoint.

---

## 5. Step 4: My STA (13.50 ns, uncertainty 0.15 / 0.10)
SDC: [`sdc/mine.sdc`](sdc/mine.sdc). Raw data: [`results/mine/summary.csv`](results/mine/summary.csv).

| Corner | Worst setup (ns) | Worst hold (ns) | WNS (ns) | TNS (ns) |
|---|---|---|---|---|
| tt_025C_1v80 | 3.3081 | 0.2096 | 0.0 | 0.0 |
| ff_100C_1v65 | 4.6964 | 0.1491 | 0.0 | 0.0 |
| ff_100C_1v95 | 6.1159 | 0.0960 | 0.0 | 0.0 |
| ff_n40C_1v56 | 3.2878 | 0.1915 | 0.0 | 0.0 |
| ff_n40C_1v65 | 4.3103 | 0.1551 | 0.0 | 0.0 |
| ff_n40C_1v76 | 5.2065 | 0.1243 | 0.0 | 0.0 |
| ss_100C_1v40 | -11.0515 | 0.8053 | -11.0515 | -6260.3623 |
| ss_100C_1v60 | -4.1884 | 0.5420 | -4.1884 | -1644.8663 |
| ss_n40C_1v28 | -74.5405 | 1.7296 | -74.5405 | -37164.6797 |
| ss_n40C_1v35 | -43.2248 | 1.2475 | -43.2248 | -22660.3594 |
| ss_n40C_1v40 | -30.9207 | 1.0249 | -30.9207 | -16195.8311 |
| ss_n40C_1v44 | -24.9624 | 0.8909 | -24.9624 | -12502.7500 |
| ss_n40C_1v76 | -2.4141 | 0.4038 | -2.4141 | -717.9404 |

![My table](images/sta_reports/mine_summary.png)

### The four graphs (reference vs my run)

| Worst setup slack | Worst hold slack |
|---|---|
| ![setup](images/graphs/worst_setup.png) | ![hold](images/graphs/worst_hold.png) |

| WNS (setup) | TNS (setup) |
|---|---|
| ![wns](images/graphs/wns_setup.png) | ![tns](images/graphs/tns_setup.png) |

### Prediction vs result
The equations `S_new = S_ref + 3.35` and `H_new = H_ref - 0.10` matched the OpenSTA result **exactly at all 13 corners** (setup error 0.0, hold error 0.0). Full table: [`results/prediction_vs_actual.csv`](results/prediction_vs_actual.csv).

| At ss_100C_1v40 | Predicted | Actual |
|---|---|---|
| Worst setup slack | -11.0515 ns | -11.0515 ns |
| Worst hold slack | +0.8053 ns | +0.8053 ns |
| WNS (setup) | -11.0515 ns | -11.0515 ns |
| TNS (setup) | not predictable | -6260.3623 ns (was -9215.7197) |

![Prediction vs actual](images/sta_reports/prediction_vs_actual.png)

---

## 6. Step 5: Deep dive at ss_100C_1v40
Script: [`sta/deep_dive.tcl`](sta/deep_dive.tcl). Full report: [`results/deep_dive_ss_100C_1v40.rpt`](results/deep_dive_ss_100C_1v40.rpt)

| Worst setup path report | Worst hold path report |
|---|---|
| ![setup report](images/sta_reports/deep_dive_setup.png) | ![hold report](images/sta_reports/deep_dive_hold.png) |

**Worst setup path** `_10392_` to `_10233_` (slack -11.0515 ns):

| Stage | Cell | Fanout | Delay (ns) | Time (ns) |
|---|---|---|---|---|
| `_10392_/Q` | dfxtp_1 | 253 | 9.2421 | 9.2421 |
| `_8062_/Y` | clkinv_1 | 260 | 12.2278 | 21.4700 |
| `_9277_/Y` | o21ai_0 | 1 | 1.8743 | 23.3443 |
| `_9278_/Y` | a21oi_1 | 1 | 0.4499 | 23.7942 |

Required time = 13.5000 - 0.1500 (uncertainty) - 0.6072 (setup) = 12.7428 ns. Slack = 12.7428 - 23.7942 = **-11.0515 ns**. The launch flop and one inverter, with fanouts of 253 and 260, take 21.47 ns of the 23.79 ns path.

**Why the ss corners fail so badly.** In this worst path two cells do almost all the work: the launch flop `_10392_` drives 253 loads (0.5987 pF) and the inverter `_8062_` drives 260 loads (0.4121 pF). Together they account for 21.47 ns of the 23.79 ns arrival (about 90%), while the two fanout-1 gates after them add only 2.32 ns. The netlist has no buffer tree, because my synthesis script does not insert buffers or resize cells, so one minimum-size flop and one minimum-size inverter each have to charge several hundred gate inputs. The delay of such a driver is roughly its effective output resistance times the load it sees, and a heavy load multiplies any weakening of the driver. Low supply voltage weakens it sharply, because the transistors then run close to their threshold voltage and their drive current drops steeply. The same two cells show this when I compare ss_100C_1v40 with the reference run at tt_025C_1v80 (`results/ref/tt_025C_1v80.log`, same startpoint `_10392_` and same inverter `_8062_`): the flop's clock-to-Q grows from 4.3072 ns to 9.2421 ns (2.1x) and the inverter from 5.0504 ns to 12.2278 ns (2.4x). The slow edges also hurt the next stage: `_9277_` has fanout 1 and only 0.0024 pF of load, yet it takes 1.87 ns, which is consistent with its 8.21 ns input slew. The same effect explains the trend inside the ss_n40C family, where my worst setup slack goes from -2.41 ns at 1.76 V to -24.96 ns at 1.44 V and -74.54 ns at 1.28 V, roughly 30 times worse over a 0.48 V drop. I only examined the full path at ss_100C_1v40, so I have not confirmed that the same two cells limit the other corners. At tt this path already arrives at 9.91 ns against a 10 ns clock (slack -0.0419 ns), so it has almost no margin before the corner gets slower. In a real flow, buffering, cell sizing and clock-tree synthesis would break up these two nets, so these violations reflect an unbuffered post-synthesis netlist and not a hard limit of the design.

**Worst hold path** `_9423_` to `_10265_` (slack +0.8053 ns): a direct flop-to-flop connection with delay 0.7516 ns. Required time = 0 + 0.1000 (uncertainty) + (-0.1537) (hold time) = -0.0537 ns. Slack = 0.7516 - (-0.0537) = **+0.8053 ns**.

![Hand-drawn setup path](images/handdrawn/03_setup_path.jpeg)

![Hand-drawn hold path](images/handdrawn/04_hold_path.jpeg)

---

## 7. Step 6: Setup vs hold violation
![Hand-written answer](images/handdrawn/05_step6_answer.jpeg)

A hold violation is more dangerous on real silicon than a setup violation, mainly because it cannot be repaired once the chip is made. A setup violation means data reaches the capture flop too late, so the clock period appears in the slack equation. For my worst path at ss_100C_1v40, the slack is T - 24.5514 ns. It is -11.0515 ns at my 13.50 ns clock and would pass at about 24.55 ns (roughly 40.7 MHz), so the chip would only run slower and still work correctly. A hold violation means new data arrives before the capture flop has finished holding the old value. Its slack, arrival - t_hold - U_hold (0.7516 - (-0.1537) - 0.10 = +0.8053 ns at the same corner), contains no clock period, so slowing the clock cannot fix it. The flop captures wrong data at every frequency, and the cure is to add delay buffers and re-tape-out. My hold margin is also thin at the fast corners, with a minimum of +0.096 ns at ff_100C_1v95, and my 0.10 ns uncertainty alone removed about half of the reference margin of 0.196 ns. My analysis used an ideal clock with no skew, and real clock skew subtracts directly from hold slack, so this margin could disappear on silicon. In my own results, setup failed at all 7 ss corners and hold passed at all 13 corners, so my data shows a setup problem and not a hold problem. The argument for hold is about consequence and fixability, not about which one failed in my runs.

---

## 8. Conclusion
**(Replace this paragraph with your own words before uploading.)** The hand prediction (setup = reference + 3.35 ns, hold = reference - 0.10 ns) matched OpenSTA exactly at all 13 corners, including -11.0515 ns and +0.8053 ns at ss_100C_1v40, so there was no difference to explain for worst slack and WNS. It worked because the worst path is a fixed register-to-register path, the clock is ideal and the cell delays do not depend on the SDC. TNS was the exception: it improved from -9215.72 ns to -6260.36 ns, which a single shift of the worst slack cannot predict, because it sums every failing endpoint. The large violations at the ss corners come from an unbuffered post-synthesis netlist with fanouts above 250, and the prediction would not hold with a propagated clock or if the worst path changed.

---

## Code

### `yosys/synth.ys`
```
# Yosys synthesis of VSDBabySoC, tt_025C_1v80. Run from the VSDBabySoC repo root.
# Based on the repo's own src/script/yosys.ys, with paths adjusted for a native (non-Docker) run.
read_verilog src/module/vsdbabysoc.v
read_verilog -Isrc/include -Ioutput/compiled_tlv output/compiled_tlv/rvmyth.v
read_verilog -Isrc/include src/module/clk_gate.v
read_liberty -lib src/lib/avsdpll.lib
read_liberty -lib src/lib/avsddac.lib
read_liberty -lib src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
synth -top vsdbabysoc
dfflibmap -liberty src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
opt
abc -liberty src/lib/sky130_fd_sc_hd__tt_025C_1v80.lib -script +strash;scorr;ifraig;retime;{D};strash;dch,-f;map,-M,1,{D}
flatten
setundef -zero
clean -purge
rename -enumerate
stat
write_verilog -noattr output/synth/vsdbabysoc.synth.v
```

### `sdc/ref.sdc`
```
# REFERENCE: clock only. No uncertainty, no I/O delays.
create_clock -name clk -period 10 [get_pins pll/CLK]
```

### `sdc/mine.sdc`
```
# MY RUN: period 13.50 ns, uncertainty setup 0.15 / hold 0.10
create_clock -name clk -period 13.50 [get_pins pll/CLK]
set_clock_uncertainty -setup 0.15 [get_clocks clk]
set_clock_uncertainty -hold  0.10 [get_clocks clk]
```

### `gls/run_gls.sh`
```bash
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
```

### `scripts/gls_compare.py`
```python
#!/usr/bin/env python3
"""Compare chosen signals (exact hierarchical paths) from two VCDs at a checkpoint time."""
import argparse, re

UNIT = {"s": 1e6, "ms": 1e3, "us": 1.0, "ns": 1e-3, "ps": 1e-6, "fs": 1e-9}

def read_at(path, targets, t_us):
    scope, id2paths, width, vals, when = [], {}, {}, {}, {}
    scale, header, t = 1.0, True, 0.0
    with open(path) as f:
        for line in f:
            tok = line.split()
            if not tok:
                continue
            if header:
                if tok[0] == "$timescale":
                    s = line if "$end" in line else line + f.readline()
                    m = re.search(r"(\d+)\s*(s|ms|us|ns|ps|fs)", s)
                    scale = int(m.group(1)) * UNIT[m.group(2)]
                elif tok[0] == "$scope":
                    scope.append(tok[2])
                elif tok[0] == "$upscope":
                    scope.pop()
                elif tok[0] == "$var":
                    p = ".".join(scope + [tok[4]])
                    if p in targets:
                        id2paths.setdefault(tok[3], []).append(p)
                        width[p] = int(tok[2])
                elif tok[0] == "$enddefinitions":
                    header = False
                continue
            if tok[0].startswith("$"):
                continue
            if tok[0].startswith("#"):
                t = int(tok[0][1:]) * scale
                if t > t_us:
                    break
                continue
            if tok[0][0] in "bBrR" and len(tok) == 2:
                vid, v = tok[1], tok[0]
            elif tok[0][0] in "01xzXZ":
                vid, v = tok[0][1:], tok[0]
            else:
                continue
            if vid in id2paths:
                for p in id2paths[vid]:
                    vals[p], when[p] = v, t
    return {p: (vals.get(p), when.get(p), width.get(p)) for p in targets}

def norm(v, w):
    """Return (display string, comparable key)."""
    if v is None:
        return "not found / never assigned", None
    if v[0] in "rR":
        return v[1:], ("real", float(v[1:]))
    bits = v[1:] if v[0] in "bB" else v
    if w and len(bits) < w:  # VCD drops leading bits: 0 extends with 0, x/z extend with x/z
        bits = (bits[0] if bits[0] in "xXzZ" else "0") * (w - len(bits)) + bits
    shown = bits
    if set(bits) <= {"0", "1"}:
        shown += f"  (dec {int(bits, 2)}, hex 0x{int(bits, 2):X})"
    elif set(bits.lower()) & {"x", "z"}:
        shown += "  (contains X/Z)"
    return shown, ("bits", bits.lower())

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pre"); ap.add_argument("post")
    ap.add_argument("--time-us", type=float, default=61.32)
    ap.add_argument("--signals", nargs="+",
                    default=["vsdbabysoc_tb.uut.RV_TO_DAC", "vsdbabysoc_tb.OUT"])
    a = ap.parse_args()
    pre = read_at(a.pre, set(a.signals), a.time_us)
    post = read_at(a.post, set(a.signals), a.time_us)
    print(f"Checkpoint t = {a.time_us} us\n")
    for s in a.signals:
        (v1, t1, w1), (v2, t2, w2) = pre[s], post[s]
        d1, k1 = norm(v1, w1); d2, k2 = norm(v2, w2)
        print(s)
        print(f"  pre-synth  : {d1}   (last change at {t1} us)")
        print(f"  post-synth : {d2}   (last change at {t2} us)")
        same = k1 is not None and k2 is not None and k1[0] == k2[0] and (
            abs(k1[1] - k2[1]) < 1e-6 if k1[0] == "real" else k1[1] == k2[1])
        print(f"  -> {'MATCH' if same else 'DIFFERENT / CHECK'}\n")
```

### `sta/corners.txt`
```
# The 13 corners from Day 19, in the same order
tt_025C_1v80
ff_100C_1v65
ff_100C_1v95
ff_n40C_1v56
ff_n40C_1v65
ff_n40C_1v76
ss_100C_1v40
ss_100C_1v60
ss_n40C_1v28
ss_n40C_1v35
ss_n40C_1v40
ss_n40C_1v44
ss_n40C_1v76
```

### `scripts/run_sta.py`
Run from the VSDBabySoC folder with `--lib-dir src/lib_sta` (the folder holding the patched PLL library and links to the corner libraries).
```python
#!/usr/bin/env python3
"""Day-19-style loop: run OpenSTA at every corner, collect worst slack / WNS / TNS into a CSV.
Run from the VSDBabySoC repo root:  run_sta.py --sdc <sdc> --tag ref"""
import argparse, csv, re, subprocess, pathlib

ap = argparse.ArgumentParser()
ap.add_argument("--sdc", required=True); ap.add_argument("--tag", required=True)
ap.add_argument("--lib-dir", default="src/lib")
ap.add_argument("--netlist", default="output/synth/vsdbabysoc.synth.v")
ap.add_argument("--corners", default="sta/corners.txt")
ap.add_argument("--outdir", default="results")
ap.add_argument("--sta", default="sta")
a = ap.parse_args()

out = pathlib.Path(a.outdir) / a.tag; out.mkdir(parents=True, exist_ok=True)
corners = [l.strip() for l in open(a.corners) if l.strip() and not l.startswith("#")]
TEMPLATE = """read_liberty {lib}/sky130_fd_sc_hd__{c}.lib
read_liberty {lib}/avsdpll.lib
read_liberty {lib}/avsddac.lib
read_verilog {net}
link_design vsdbabysoc
read_sdc {sdc}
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
"""
num = r"(-?\d+\.?\d*(?:e[-+]?\d+)?)"
rows = []
for c in corners:
    tcl = out / f"{c}.tcl"
    tcl.write_text(TEMPLATE.format(lib=a.lib_dir, c=c, net=a.netlist, sdc=a.sdc))
    res = subprocess.run([a.sta, "-no_init", "-exit", str(tcl)], capture_output=True, text=True)
    (out / f"{c}.log").write_text(res.stdout + res.stderr)
    def g(key, mode):
        m = re.search(rf"{key} {mode}\s+{num}", res.stdout)
        return float(m.group(1)) if m else float("nan")
    rows.append(dict(corner=c,
        worst_setup=g("worst slack", "max"), worst_hold=g("worst slack", "min"),
        wns_setup=g("wns", "max"), wns_hold=g("wns", "min"),
        tns_setup=g("tns", "max"), tns_hold=g("tns", "min")))
    print(rows[-1])

with open(out / "summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(f"Wrote {out/'summary.csv'}")
```

### `sta/deep_dive.tcl`
```tcl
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
```

### `scripts/plot_graphs.py`
```python
#!/usr/bin/env python3
"""4 graphs: worst setup, worst hold, WNS, TNS vs corner - reference vs mine. Run from the project root."""
import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ref = pd.read_csv("results/ref/summary.csv"); mine = pd.read_csv("results/mine/summary.csv")
FOCUS = "ss_100C_1v40"
plots = [("worst_setup", "Worst setup slack (ns)"), ("worst_hold", "Worst hold slack (ns)"),
         ("wns_setup", "Setup WNS (ns)"), ("tns_setup", "Setup TNS (ns)")]
for col, title in plots:
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(ref["corner"], ref[col], "o-", label="Reference (10 ns, no uncertainty)")
    ax.plot(mine["corner"], mine[col], "s--", label="Mine (13.50 ns, unc. 0.15/0.10)")
    if FOCUS in list(ref["corner"]):
        ax.axvline(list(ref["corner"]).index(FOCUS), color="grey", ls=":", label=f"focus: {FOCUS}")
    ax.axhline(0, color="k", lw=0.8)
    ax.set_title(f"{title} vs PVT corner"); ax.set_ylabel(title); ax.set_xlabel("Corner")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right"); ax.grid(alpha=.3); ax.legend()
    fig.tight_layout(); fig.savefig(f"images/graphs/{col}.png", dpi=150); plt.close(fig)
print("Graphs saved in images/graphs/")
```
