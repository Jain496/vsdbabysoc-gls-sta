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
