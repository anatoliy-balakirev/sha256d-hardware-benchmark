# Version 1.0.0

First public release candidate for a fixed-input-length double SHA-256 hardware benchmark.

- Compare the starting design and a banked implementation under matched 45 nm assumptions.
- Check five source files in seven configurations against the same 164 messages, including pauses.
- Inspect two later gate designs, R961 and R973, with functional models for digital simulation.
- Review the measured and derived tables, including rejected implementations, a separate 130 nm wrapper study, the screening history from R15 through R1000, 50 exploratory electrical studies and thirteen later component studies.
- Test the [integration study](docs/integration.md) against the published measurements. It includes the combined circuits, adverse outcomes, group activity and the effect of input adapters.
- Recalculate the comparisons offline. Repeat the 45 nm pair with a compatible toolchain and separately supplied platform files.

The complete methods and limitations are in [the results guide](docs/results.md) and [reproduction guide](docs/reproduce.md). Energy figures are estimates from simulation. See [license and attribution details](THIRD_PARTY.md) before redistributing.
