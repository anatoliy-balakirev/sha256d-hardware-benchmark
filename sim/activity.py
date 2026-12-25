"""Recover clock activity and the selected replay windows from the unmodified digital designs."""
import argparse
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import subprocess
import sys
from groups import complete_groups
from run import ROOT, HERE, named_tools


def logical(label):
    net = (ROOT / "netlists" / (label + ".v")).read_text()
    return re.sub(r"\b(\w+_ASAP7_75t_)[A-Z0-9]+\b", r"\1SRAM", net)


def capture(folder, count):
    # Both circuits implement the same logic after cell-strength normalization.
    source = (ROOT / "netlists/R961.v").read_text()
    if logical("R961") != logical("R973"):
        raise ValueError("Functional designs differ")
    watches = []
    for wire, group in sorted(complete_groups(source).items()):
        pins = ",".join("dut." + p["D"] for _, p in reversed(group))
        watches.append(f'    always @(posedge dut.{wire}) if (!rst) '
                       f'$display("VALUE {wire} %0d %06h",n,{{{pins}}});')
    top = (HERE / "check.v").read_text().replace("endmodule", "\n".join(watches) + "\nendmodule")
    compiler, runtime = named_tools()
    (folder / "test.v").write_text(top)
    (folder / "gates.v").write_text(logical("R961"))
    subprocess.run([sys.executable, HERE / "vectors.py", folder], cwd=folder, check=True)
    subprocess.run([*compiler, "-g2012", "-s", "tb", "-DMAPPED", "-o", "test.vvp",
                    HERE / "asap7-functional.v", "gates.v", "test.v"], cwd=folder, check=True)
    out = subprocess.check_output([*runtime, "test.vvp", f"+N={count}"], cwd=folder, text=True)
    if f"PASS gate checked={count+1} timed={count}" not in out:
        raise ValueError("Digest check failed")
    trace = {}
    for line in out.splitlines():
        if line.startswith("VALUE "):
            _, name, index, word = line.split()
            trace.setdefault(name, []).append((int(index), int(word, 16)))
    return trace


def profiles(samples):
    # Exclude the first four positions of each 64-edge burst.
    viable = []
    for start in range(4, 3072, 4):
        if start % 64 == 0:
            continue
        words = samples[start-1:start+4]
        flips = sum((a ^ b).bit_count() for a, b in zip(words, words[1:]))
        viable.append((flips, start))
    viable.sort()
    if len(viable) != 720:
        raise ValueError("Wrong candidate window count")
    return dict(zip(("low", "median", "high"), (viable[0], viable[360], viable[-1])))


def audit(trace, n):
    with (ROOT / "data/activity.csv").open(encoding="utf-8", newline="") as f:
        exp = {(r["leaf"], int(r["messages"])): r for r in csv.DictReader(f)}
    if set(trace) != {k[0] for k in exp}:
        raise ValueError("Missing leaf")
    with (ROOT / "data/activity-bins.csv").open(encoding="utf-8", newline="") as f:
        bins = {(r["leaf"], int(r["messages"]), int(r["changes"])): int(r["windows"])
                for r in csv.DictReader(f)}
    for count in sorted({16, n}):
        total = 0
        for name, rows in sorted(trace.items()):
            expected = [i for i in range(count+1) for _ in range(192)]
            if [k for k, _ in rows[:len(expected)]] != expected or len(rows) != (n+1)*192:
                raise ValueError("Unexpected clocks")
            words = [x for _, x in rows[191:len(expected)]]
            flips = [a ^ b for a, b in zip(words, words[1:])]
            unchanged = sum(int((x & 4095) == 0) + int(x >> 12 == 0) for x in flips)
            total += unchanged
            stats = (len(flips), unchanged, sum(x.bit_count() for x in flips))
            rec = exp[name, count]
            if stats != tuple(int(rec[k]) for k in ("edges", "unchanged_halves", "bit_changes")):
                raise ValueError(f"Activity mismatch for {name}")
            bins_now = [0] * 97
            for i in range(4, len(flips), 4):
                if i % 64:
                    bins_now[sum(v.bit_count() for v in flips[i:i+4])] += 1
            if bins_now != [bins[name, count, i] for i in range(97)]:
                raise ValueError("Four-edge activity counts differ")
            if count == 16:
                for level, (changed, offset) in profiles(words[1:]).items():
                    if (changed, offset) != (int(rec[level + "_bits"]), int(rec[level + "_offset"])):
                        raise ValueError("Window mismatch")
        print(f"{count} measured inputs, {total} unchanged halves of {count*192*2*3} updates")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="also check all 163 post-warm-up messages")
    size = 163 if parser.parse_args().full else 16
    with TemporaryDirectory(prefix="clock-activity-") as tmp:
        audit(capture(Path(tmp), size), size)
