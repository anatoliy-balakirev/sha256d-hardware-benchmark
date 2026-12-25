"""Rebuild the two routed 45 nm cases using a locally supplied platform."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

FLOW = Path(__file__).resolve().parent
ROOT = FLOW.parent
SOURCES = {"reference": ("base-1-std-orig-plain", 1),
           "banked": ("quiet+pre-4-both-lean-trim1", 4)}


def model_files(directory):
    spec = json.loads((FLOW / "platform.json").read_text())
    for path, digest in spec["sha256"].items():
        source = directory / path
        if not source.is_file() or hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise SystemExit(f"Missing or mismatched platform file {path}")
        yield source


def invoke(cwd, log, *cmd):
    with (cwd / log).open("w") as out:
        result = subprocess.run(cmd, cwd=cwd, stdout=out, stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f"{cmd[0]} exited with {result.returncode}. See {cwd / log}")
    return (cwd / log).read_text(errors="replace")


def prepare(name, path):
    label, banks = SOURCES[name]
    path.mkdir()
    (path / "core.v").write_bytes((ROOT / "rtl" / (name + ".v")).read_bytes())
    (path / "maps.v").write_bytes((FLOW / "maps.v").read_bytes())
    lib = os.environ["NANGATE_LIB"]
    use_map = " -extra-map maps.v" if name == "banked" else ""
    ties = "hilomap -hicell LOGIC1_X1 Z -locell LOGIC0_X1 Z\n" if use_map else ""
    (path / "flow.ys").write_text(f"""read_verilog core.v
chparam -set BANKS {banks} sha80
read_liberty -lib "{lib}"
synth -top sha80 -flatten -noabc{use_map}
clockgate -pos CLKGATE_X1 E:CK:GCK -min_net_size 16
dfflibmap -liberty "{lib}"
abc -liberty "{lib}"
{ties}clean -purge
check -assert
stat -liberty "{lib}"
rename -hide
rename -enumerate
write_verilog -noattr -noexpr -nohex -nodec mapped.v
""")
    tcl = (FLOW / "place.tcl").read_text()
    if use_map:
        tcl = tcl.replace("-utilization 43", "-utilization 52").replace("-density 0.55", "-density 0.68")
        available = re.findall(r"^\s*cell\s*\((\w+_X\d+)\)", Path(lib).read_text(), re.M)
        skip = sorted(n for n in available if re.search(r"X(2|4|8|16|32)$", n)
                      and not n.startswith(("BUF", "CLK", "INV", "LOGIC")))
        if not skip:
            raise SystemExit("Could not identify drive strengths")
        tcl = tcl.replace("\nrepair_design\n", "\nset_dont_use {" + " ".join(skip)
                          + "}\nrepair_design -cap_margin 25 -slew_margin 15\n")
        tcl = re.sub(r"^clock_tree_synthesis .*", "clock_tree_synthesis -root_buf BUF_X2 "
                     "-buf_list {BUF_X2 BUF_X4} -sink_clustering_enable "
                     "-sink_clustering_size 24 -dont_use_dummy_load", tcl, flags=re.M)
    (path / "place.tcl").write_text(tcl)
    base = """source $::env(LAB)/flow/common.tcl
read_db placed.db
constrain
set_propagated_clock [all_clocks]
read_spef wires.spef
report_design_area
report_clock_min_period
report_worst_slack -max
report_worst_slack -min
report_check_types -max_slew -max_capacitance -max_fanout -violators -digits 5
"""
    (path / "sdf.tcl").write_text(base + "write_sdf -digits 5 est.sdf\n")
    (path / "power.tcl").write_text(base + "read_vcd -scope tb/dut activity.vcd\nreport_power -digits 7\n")
    invoke(path, "vectors.log", sys.executable, ROOT / "sim/vectors.py", ".")
    print("Prepared", label, flush=True)


def evaluate(path):
    def road(log, script, threads=1):
        return invoke(path, log, "openroad", "-threads", str(threads), "-no_init", "-exit", script)

    invoke(path, "synth.log", "yosys", "-Q", "-T", "-s", "flow.ys")
    road("place.log", "place.tcl")
    lib = os.environ["NANGATE_LIB"]
    invoke(path, "cells.log", "yosys", "-Q", "-T", "-p",
           f"read_liberty -ignore_miss_func -ignore_miss_dir -ignore_miss_data_latch {lib}; "
           "write_verilog -noattr cells.v")
    if "module CLKGATE_X1(" not in (path / "cells.v").read_text():
        with (path / "cells.v").open("a") as out:
            out.write((FLOW / "icg.v").read_text())
    road("detail.log", FLOW / "detail.tcl", 4)
    if (path / "route.drc").stat().st_size:
        raise SystemExit(f"Routing markers found in {path}")
    road("sdf.log", "sdf.tcl")
    invoke(path, "delay.log", sys.executable, FLOW / "transients.py", "mid")
    ivl = os.environ.get("IVLBASE")
    invoke(path, "compile.log", "iverilog", *(["-B" + ivl] if ivl else []),
           "-g2012", "-s", "tb", "-DMAPPED", "-o", "timed", "timed.v", ROOT / "sim/check.v")
    sim = invoke(path, "sim.log", "vvp", *(["-M" + ivl] if ivl else []),
                 "timed", "+trace", "+N=16", "+START=1")
    if "PASS gate checked=17 timed=16 cycles_per_digest=195" not in sim:
        raise SystemExit("Gate comparison failed")
    invoke(path, "window.log", sys.executable, FLOW / "rebase.py", "activity.vcd", "16")
    report = road("power.log", "power.tcl")
    slack = [float(x) for x in re.findall(r"worst slack\s+([-+.\d]+)", report)]
    annotated = re.search(r"Annotated (\d+) pin activities", report)
    if (len(slack) != 2 or min(slack) < 0 or not annotated or int(annotated[1]) < 10000
            or re.search(r"VIOLATED|period .*differs|^Error", report, re.M | re.I)):
        raise SystemExit(f"Check timing, electrical and annotation reports in {path}")
    total = next(line for line in report.splitlines() if line.startswith("Total "))
    watts = float(total.split()[4])
    energy = watts * 195 * 37.037
    print(f"{path.name}  {energy:.7f} nJ   setup/hold {slack} ns", flush=True)
    return energy


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("platform", type=Path, help="path to the pinned nangate45 directory")
    cli.add_argument("output", type=Path, help="a new local directory outside this repository")
    cli.add_argument("--prepare-only", action="store_true")
    args = cli.parse_args()
    if not __debug__:
        raise SystemExit("Run Python with assertions enabled")
    models = list(model_files(args.platform.resolve()))
    out = args.output.resolve()
    if out == ROOT or ROOT in out.parents or out.exists():
        raise SystemExit("Choose a new directory outside the repository")
    if any(not re.fullmatch(r"[/a-zA-Z0-9_.+-]+", str(p)) for p in (ROOT, out)):
        raise SystemExit("Use simple absolute Linux paths without spaces")
    if os.environ.get("PYTHONOPTIMIZE"):
        raise SystemExit("Unset PYTHONOPTIMIZE")
    out.mkdir(parents=True)
    deps = out / "external"
    deps.mkdir()
    for source in models:
        (deps / source.name).symlink_to(source)
    os.environ.update(LAB=str(ROOT), NG_PLAT=str(deps),
                      NANGATE_LIB=str(deps / "NangateOpenCellLibrary_typical.lib"),
                      OMP_NUM_THREADS="1")
    for name in SOURCES:
        prepare(name, out / name)
    if args.prepare_only:
        return
    reference, banked = [evaluate(out / name) for name in SOURCES]
    print(f"Energy reduction {100*(1-banked/reference):.3f}%")
    with (out / "run.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["design", "nJ"])
        writer.writerows(zip(SOURCES, [reference, banked]))


if __name__ == "__main__":
    main()
