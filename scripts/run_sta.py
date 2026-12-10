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
