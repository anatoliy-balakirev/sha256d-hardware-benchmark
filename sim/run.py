"""Check the archived circuits with Icarus Verilog and Python's hashlib."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import os
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
# Design label, source file, banks, optional Verilog defines.
RTL = (
    ("reference", "reference", 1, ()),
    ("two banks", "reference", 2, ()),
    ("shared", "reference", 2, ("SHARE_FINAL",)),
    ("banked", "banked", 4, ()),
    ("onehot4", "onehot4", 4, ()),
    ("onehot8", "onehot8", 8, ()),
    ("stationary", "stationary", 16, ()),
)


def named_tools():
    # Optional overrides for non-system Icarus installations.
    base = os.environ.get("IVLBASE")
    return (["iverilog"] + (["-B" + base] if base else []),
            ["vvp"] + (["-M" + base] if base else []))


def simulation(directory, label, sources, flags, n):
    compiler, runtime = named_tools()
    subprocess.run([*compiler, "-g2012", "-s", "tb", "-o", "sim.vvp",
                    *flags, *sources, HERE / "check.v"], cwd=directory, check=True)
    for stall in (False, True):
        args = [*runtime, "sim.vvp", "+N=" + str(n - 1), "+START=1"]
        if stall:
            args.append("+stall")
        out = subprocess.run(args, cwd=directory, text=True,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if out.returncode or not re.search(
                rf"^PASS (?:gate )?checked={n} timed={n-1} cycles_per_digest=195\b",
                out.stdout, re.M):
            raise SystemExit(f"{label} failed, stall={stall}\n{out.stdout}")
        print(f"{label:<12} {'stalls' if stall else 'continuous':<10} {n:>3} passed",
              flush=True)


def check_gates(directory, name, n):
    # Keep archived files intact. Collapse electrical suffixes only in a temp copy.
    text = (ROOT / "netlists" / (name + ".v")).read_text(encoding="ascii")
    functional = HERE / "asap7-functional.v"
    models = set(re.findall(r"^module (\w+)\(", functional.read_text(encoding="ascii"), re.M))

    def replace(m):
        target = m[1] + "SRAM"
        if target not in models:
            raise ValueError(f"Missing functional model for {m[0]}")
        return target

    mapped, count = re.subn(r"\b(\w+_ASAP7_75t_)[A-Z0-9]+\b", replace, text)
    if not count:
        raise ValueError("No cell names found")
    net = directory / "logical.v"
    net.write_text(mapped, encoding="ascii")
    simulation(directory, name, [functional, net], ["-DMAPPED"], n)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--gates", action="store_true", help="also simulate R961 and R973")
    cli.add_argument("--smoke", action="store_true", help="use only the first 17 inputs")
    args = cli.parse_args()
    n = 17 if args.smoke else 164
    with TemporaryDirectory(prefix="digest-test-") as tmp:
        folder = Path(tmp)
        subprocess.run([sys.executable, HERE / "vectors.py", folder], cwd=tmp, check=True)
        vectors = (folder / "vectors.hex").read_text(encoding="ascii").splitlines()
        if len(vectors) != 164 or len({s[:160] for s in vectors}) != 164:
            raise SystemExit("Invalid reference corpus")
        for label, src, banks, defs in RTL:
            flags = [f"-DBANK_COUNT={banks}"] + ["-D" + d for d in defs]
            simulation(folder, label, [ROOT / "rtl" / (src + ".v")], flags, n)
        if args.gates:
            for name in ("R961", "R973"):
                check_gates(folder, name, n)


if __name__ == "__main__":
    main()
