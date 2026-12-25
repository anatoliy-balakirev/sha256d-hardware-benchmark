"""Verify the three complete W11 groups in a temporary digital model."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import subprocess
import sys

from run import ROOT, HERE, named_tools

# Each existing leaf has a single common command. Expose it to both lanes.
# The direct inverted input requires the explicit polarity adapter here.
GROUP = """
module capture24(input source, input [23:0] d, output [23:0] qn);
    wire [23:0] raw = ~d;
    reg [23:0] capture;
    wire left_clock, right_clock;
    ICGx1_ASAP7_75t_SRAM left(source, 1'b1, 1'b0, left_clock);
    ICGx1_ASAP7_75t_SRAM right(source, 1'b1, 1'b0, right_clock);
    always @(posedge left_clock) capture[11:0] <= raw[11:0];
    always @(posedge right_clock) capture[23:12] <= raw[23:12];
    assign qn = capture;
endmodule
"""


def complete_groups(src):
    entries = list(re.finditer(r"^ (\w+) (\w+) \((.*?)\);", src, re.M | re.S))
    if len(entries) != 5890:
        raise ValueError("Unexpected cell count")
    groups = {}
    for cell in entries:
        if cell[1] == "DFFHQNx1_ASAP7_75t_W11":
            pins = dict(re.findall(r"\.(\w+)\(([^()]+)\)", cell[3]))
            groups.setdefault(pins["CLK"], []).append((cell, pins))
    if sum(map(len, groups.values())) != 524:
        raise ValueError("Unexpected W11 population")
    selected = {k: v for k, v in groups.items() if len(v) == 24}
    if len(selected) != 3:
        raise ValueError("Expected three intact groups")
    return selected


def prepare(label):
    net = (ROOT / "netlists" / (label + ".v")).read_text()
    replacements = {}
    monitors = []
    for j, (leaf, group) in enumerate(sorted(complete_groups(net).items())):
        # Keep a portable per-edge activity counter. The first case is warm-up.
        sources = ",".join(p["D"] for _, p in group)
        outputs = ",".join(p["QN"] for _, p in group)
        for match, pins in group:
            replacements[match.start()] = ""
        replacements[group[0][0].start()] = (
            f" capture24 group{j}(.source({leaf}),.d({{{sources}}}),.qn({{{outputs}}}));")
        monitors.append(f"""
    integer edges{j}=0;
    always @(posedge dut.{leaf}) if (n>0 && !rst) edges{j}=edges{j}+1;
    final $display("LEAF {leaf} %0d",edges{j});
""")
    net = re.sub(r"^ (\w+) (\w+) \((.*?)\);",
                 lambda m: replacements.get(m.start(), m[0]), net, flags=re.M | re.S)
    net = re.sub(r"\b(\w+_ASAP7_75t_)[A-Z0-9]+\b", r"\1SRAM", net)
    tb = (HERE / "check.v").read_text().replace("endmodule", "".join(monitors) + "endmodule")
    return net + GROUP, tb


def exercise(label, tmp, count, stalls):
    compiler, runtime = named_tools()
    net, tb = prepare(label)
    (tmp / "groups.v").write_text(net)
    (tmp / "test.v").write_text(tb)
    subprocess.run([*compiler, "-g2012", "-s", "tb", "-DMAPPED", "-o", "groups.vvp",
                    HERE / "asap7-functional.v", "groups.v", "test.v"], cwd=tmp, check=True)
    for stop in stalls:
        args = [*runtime, "groups.vvp", f"+N={count-1}"]
        if stop:
            args.append("+stall")
        run = subprocess.run(args, cwd=tmp, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        pulses = re.findall(r"^LEAF (\w+) (\d+)", run.stdout, re.M)
        if (run.returncode or f"PASS gate checked={count} timed={count-1}" not in run.stdout
                or len({k for k,_ in pulses}) != 3 or len(pulses) != 3
                or any(int(x) != 192*(count-1) for _, x in pulses)):
            raise SystemExit(run.stdout)
        for name, n in pulses:
            print(label, "stalled" if stop else "continuous", name, "pulses", n,
                  "per measured digest", int(n)/(count-1), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", action="store_true", help="use 164 inputs instead of 17")
    n = 164 if p.parse_args().full else 17
    with TemporaryDirectory(prefix="group-check-") as folder:
        tmp = Path(folder)
        subprocess.run([sys.executable, HERE / "vectors.py", folder], cwd=tmp, check=True)
        for label in ("R961", "R973"):
            exercise(label, tmp, n, [False, True])


if __name__ == "__main__":
    main()
