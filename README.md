# SHA256d Hardware Benchmark

[![Zenodo DOI for all versions](https://zenodo.org/badge/DOI/10.5281/zenodo.25640785.svg)](https://doi.org/10.5281/zenodo.25640785)

How much less energy can a circuit use while returning exactly the same answer? This project compares Verilog designs that each take an independent 80-byte message, apply SHA-256 twice and return a 32-byte digest. Each result takes 195 enabled clock cycles.

**The banked implementation used 53.95% less modeled core energy** in a matched 45 nm simulation. Both circuits processed the same inputs on the same technology model. The benchmark includes the original design so readers can check the comparison themselves.

| Routed design | Energy per result | Core power | Cell area | Hold margin |
| --- | ---: | ---: | ---: | ---: |
| [Reference](rtl/reference.v) | 11.039 nJ | 1,528.44 µW | 12,805 µm² | 50 ps |
| [Banked](rtl/banked.v) | 5.083 nJ | 703.80 µW | 11,144 µm² | 10 ps |

The smaller timing margin is a trade-off. Figures use the Nangate45 research library at 1.10 V and 25 °C, extracted wiring, approximate cell delays and 16 timed results after warm-up. Energy excludes the board, power conversion and cooling. We have no measurements from fabricated chips.

## Which design to use

Start with the 45 nm pair for a reproducible comparison. For the separate low-voltage research model, [R973](netlists/R973.v) offers the greater timing margin. [R961](netlists/R961.v) has the lower point estimate for energy. The difference in energy is less than 0.06% in either fitted model.

The [integration study](docs/integration.md) tested whether the improvements in small register banks and arithmetic cells could carry over to a complete design. Only three groups of 24 registers fit the tested wiring directly. Across 187,776 updates to their 12-bit halves, only 47 repeated the previous value. The distinction between a controlled test and the actual switching pattern matters.

## What changed

The [NIST standard](https://csrc.nist.gov/pubs/fips/180-4/upd1/final) defines the calculation. The starting circuit shifts a series of 16 stored words. The banked circuit divides those words into four groups, updates one group at a time, and registers the next word before use. It also limits switching in the final addition. The physical implementation changes the adder mapping, clock tree and cell sizing. The reported reduction covers the combination.

The simplest way to see the logic changes is to compare [reference.v](rtl/reference.v) and [banked.v](rtl/banked.v). The bank count is set when building each design. The test harness selects the documented settings.

## Try it

From the repository root, check the tables with Python 3.10 or later. This step uses only its standard library.

```sh
python3 verify.py
```

With Icarus Verilog and its runtime on the command path, check the HDL against Python's hashlib.

```sh
python3 sim/run.py --smoke
python3 sim/run.py
python3 sim/run.py --gates
```

The short check uses 17 messages. The full check uses 164 distinct messages with continuous clocks and again with pauses. The last command includes both later gate designs and can take considerably longer. These checks run offline. They verify the interface and output bytes. Power estimation is a separate step.

To check the three groups and their activity in both complete designs, run these additional tests. Add `--full` to use the full corpus.

```sh
python3 sim/groups.py
python3 sim/activity.py
```

## Explore the evidence

- [Reproduce the 45 nm comparison](docs/reproduce.md) with Yosys, OpenROAD and a separately supplied research library. The flow verifies six external inputs by checksum before using them.
- [Read the results and limitations](docs/results.md) for the original storage tests, the separate 130 nm prototype study, the predictive 7 nm models and failed cases.
- [Follow 50 earlier electrical studies](docs/results.md) and see why unused clock pulses matter.
- [Review all thirteen component studies](docs/components.md). One register bank saved 13.01% during full activity. Independent clock controls saved 14.88% when alternate halves were active. These are local savings under different conditions.
- [Compare R961](netlists/R961.v) and [R973](netlists/R973.v). Both passed the study's 18 timing checks. R973 had more timing margin for a very small increase in modeled energy.
- [Inspect the numerical tables](data/) or [review the sources and licenses](THIRD_PARTY.md).

The core processes predetermined inputs and returns every digest. It includes no search controller or network interface. The simulations do not establish commercial hardware performance, profitability or manufacturing readiness.

## How to cite

If you use the circuits, tests or data from version 1.0.0, please cite the archived release.

> SHA256d Hardware Benchmark contributors. (2026). *SHA256d Hardware Benchmark for 80-byte Messages* (Version 1.0.0) [Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.25640786>

[CITATION.cff](CITATION.cff) contains the citation metadata for this release. To reference the project across all versions, use [10.5281/zenodo.25640785](https://doi.org/10.5281/zenodo.25640785).

## Credit and reuse

The [MIT license](LICENSE) covers the project's own materials. The [ASAP7 functional models](sim/asap7-functional.v) retain their [BSD-3-Clause notices](LICENSES/ASAP7.txt). Other tools and process libraries remain separate. [Version 1.0.0 notes](RELEASE_NOTES.md) describe the scope.
