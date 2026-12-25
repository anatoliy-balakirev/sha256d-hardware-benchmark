# Reproduce the benchmark

The release supports three checks of increasing cost. All run locally. The scripts make no network requests.

| Check | Software | Output |
| --- | --- | --- |
| Table arithmetic | Python 3.10+ | Recomputed totals, paired savings, screen counts and timing outcomes |
| Functional verification | Python and Icarus Verilog, including vvp | Pass or fail for every configuration, with continuous clocks and with pauses |
| Routed 45 nm pair | Linux, Python, Icarus, Yosys with ABC, OpenROAD with OpenSTA and OpenRCX, separately obtained model files | Fresh circuit implementations, routing reports, timing logs, activity and power estimates |

## 1. Check the published arithmetic

Run `python3 verify.py` from the repository root. It reads the tables in [data](../data/). It recomputes the comparisons and checks the number of input cases, energy components, reported timing outcomes and common observation window. This check uses the recorded measurements. A fresh 45 nm power estimate requires step 3.

## 2. Check the functional designs

Run these commands from the same directory.

```sh
python3 sim/run.py
python3 sim/run.py --gates
```

Use `--smoke` with either command for the first 17 inputs. The runner requires `iverilog` and `vvp` on PATH. It creates a temporary directory for each run. Icarus 12.0 was used in the original study.

The [vector generator](../sim/vectors.py) supplies 164 distinct 80-byte messages. It includes an all-zero message, 128 deterministic generated messages, three patterned messages and 32 single-bit messages. Python's hashlib produces the expected digests. The [test bench](../sim/check.v) checks the input requests, word count, completion signal, cycle count and all 256 output bits. Paused tests disable two of every 17 clocks. These checks cover the specified corpus and interface behavior. They do not constitute a formal proof over all messages.

### Selecting a circuit

Each source defines the same top-level module, `sha80`. Compile one configuration at a time. The runner sets the parameters shown below. Some archival modules have a generic default of one bank.

| Label | Verilog | BANKS | Extra define |
| --- | --- | ---: | --- |
| Reference | [reference.v](../rtl/reference.v) | 1 | — |
| Two banks | [reference.v](../rtl/reference.v) | 2 | — |
| Shared arithmetic | [reference.v](../rtl/reference.v) | 2 | SHARE_FINAL |
| Banked 45 nm candidate | [banked.v](../rtl/banked.v) | 4 | — |
| Four-bank one-hot selector | [onehot4.v](../rtl/onehot4.v) | 4 | — |
| Eight-bank prototype core | [onehot8.v](../rtl/onehot8.v) | 8 | — |
| Sixteen stationary slots | [stationary.v](../rtl/stationary.v) | 16 | — |

The interface uses a rising clock edge, synchronous active-high reset and an enable. Present each of 20 big-endian 32-bit words when the core requests data. Sample the returned digest when `valid` is asserted. The wrapper and external power supply lie outside this interface.

### Later gate designs

The [runner](../sim/run.py) preserves the files in [netlists](../netlists/). In a temporary copy it matches each cell to a functional model with the same gate family and drive designation. It collapses the electrical suffixes to the model set in [asap7-functional.v](../sim/asap7-functional.v). A missing model fails the run. This tests digital behavior only. It removes timing, power and threshold differences that were relevant to the historical electrical study.

### Optional register-group tests

Run `python3 sim/groups.py --full` for both complete designs and both clock schedules. [The script](../sim/groups.py) substitutes a behavioral storage model in a temporary netlist and preserves the input and output polarities. Each of the three clock groups drives two halves with the same command. It checks the original output bytes and 192 delivered pulses per group for each measured result. The first message warms up the circuit. This checks logical behavior only. No timing arcs or analog cells are inserted into the gate netlist.

Run `python3 sim/activity.py --full` to check the update counts and window selection from the original [gate models](../netlists/). [The script](../sim/activity.py) first checks that their normalized logic is identical, then records the data sampled on each active clock. Its 16 measured inputs yield the nine selected replay windows. Its 163 measured inputs provide a wider activity check. Both commands also accept the default short input set when the flag is omitted.

See [the integration study](integration.md) for the numerical replay conditions. The public tables support checking the recorded results without a transistor simulator.

## 3. Repeat the 45 nm power comparison

Run on Linux with Python assertions enabled. Use simple paths without spaces. The original tools were Yosys 0.52 (commit `fee39a3284c90249e1d9684cf6944ffbbcbb8f90`), Icarus Verilog 12.0 and OpenROAD `v2.0-17598-ga008522d8`. Different builds, placement decisions and routing can change the figures. Allow several GB of free space. The flow retains its waveforms for inspection.

Obtain the [OpenROAD-flow-scripts platform](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/tree/a535bec8a8ea1c271d62033715aa6553ed124e4b/flow/platforms/nangate45) separately, subject to its terms. Use commit `a535bec8a8ea1c271d62033715aa6553ed124e4b`. [platform.json](../flow/platform.json) lists the six expected paths and SHA-256 checksums. Keep the folder structure. The script checks all files before it creates the run directory and links to the external inputs.

From the repository root, set `PLATFORM` to the external `nangate45` directory. The example assumes an adjacent OpenROAD-flow-scripts checkout. Each output directory must be new and outside the repository.

```sh
PLATFORM=../OpenROAD-flow-scripts/flow/platforms/nangate45
python3 flow/reproduce.py "$PLATFORM" ../digest-preflight --prepare-only
python3 flow/reproduce.py "$PLATFORM" ../digest-run
```

The first command prepares the scripts and reference vectors. The full command independently prepares both circuits, maps them, builds the clock trees, routes the layouts, extracts wire parasitics, simulates the mapped gates and estimates power. Inspect `run.csv` together with each case's `detail.log`, `route.drc`, `delay.log`, `sim.log`, `window.log` and `power.log`. A successful run requires an empty routing marker file, passing digest comparison, nonnegative reported timing margins, usable activity annotation and no reported electrical violations.

The output directory can contain third-party library links, generated cell models and host-specific paths. Keep it separate from any redistributed source.

### Conditions to match

- Use one warm-up message and 16 measured results beginning at index 1. Each result uses 195 clocks at 37,037 ps per clock.
- Use the typical 1.10 V, 25 °C library, the same input and output constraints and the extracted wiring for each circuit. The timing approximation uses median positive cell and branch delays, with one inertial rise and fall delay per output.
- Rebase the waveform to the start of the measured interval. The expected duration is 115,555,440 ps. Multiply total power in watts by 195 × 37.037 ns to get nJ per result.
- Compare against the two rows labeled `rcxmids1n16` in [routed.csv](../data/routed.csv). If results differ, compare mapped cells, placement, routing markers, timing margins and annotated pin counts before interpreting changes.

This flow targets only the two matched 45 nm designs. The other platforms are represented by their recorded data and the selected digital designs. Reproducing their power estimates requires additional model and implementation files outside this release.
