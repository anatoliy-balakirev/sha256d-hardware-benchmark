# Sources, attribution and license scope

## Project materials

The project credit is **SHA256d Hardware Benchmark contributors**. Development and technical writing used AI assistance. The [MIT license](LICENSE) applies to the project's contributions, including the benchmark code, documentation and data compilation, to the extent those rights are held by the contributors. The separate functional models described below retain their own license. No upstream maintainer is represented as an author or sponsor of this benchmark.

- The earliest preserved Verilog module in this project is the source of [reference.v](rtl/reference.v). The archived module is identical across three early project packages. The starting records cite external standards and technology inputs and identify no upstream SHA-256 core repository. This describes the available provenance. It does not establish independent authorship of every line.
- [banked.v](rtl/banked.v) is the generated four-bank comparison source. [onehot4.v](rtl/onehot4.v), [onehot8.v](rtl/onehot8.v) and [stationary.v](rtl/stationary.v) preserve later designs. The eight-bank file contains only the digest module from the prototype.
- The [gate netlists](netlists/) preserve the R961 and R973 gate connections. Their cell names refer to technology-specific interfaces. The test runner uses the functional subset below for digital checks.
- The arithmetic specification comes from [NIST FIPS 180-4, Secure Hash Standard](https://csrc.nist.gov/pubs/fips/180-4/upd1/final). This benchmark uses SHA-256 twice. Python's [hashlib](https://docs.python.org/3/library/hashlib.html) supplies the independent expected values. No standard text or Python implementation is bundled.

## Included third-party material

[sim/asap7-functional.v](sim/asap7-functional.v) contains 94 selected gate models derived from the [ASAP7 7.5-track standard cells](https://github.com/The-OpenROAD-Project/asap7sc7p5t_28) via Yosys, plus the behavioral clock gate used by the project. The selected module bodies are preserved from the simulation library. The test adapter maps electrical suffixes to functional equivalents in a temporary copy.

Retain both [BSD-3-Clause copyright notices, license conditions and disclaimers](LICENSES/ASAP7.txt) in redistributions that include these models. The notices cover Lawrence T. Clark, Vinay Vashishtha, or Arizona State University, 2020 and 2022. The authors and contributors have not endorsed this release.

The [ASU description of ASAP7](https://asap.asu.edu/) explains the predictive research scope. The project also acknowledges L. T. Clark and coauthors, *ASAP7, a 7-nm FinFET predictive process design kit*, Microelectronics Journal 53 (2016), pp. 105–115.

## External inputs and tools

| Source | Use and distribution |
| --- | --- |
| [OpenROAD-flow-scripts, Nangate45](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/tree/master/flow/platforms/nangate45) | Research-only reference platform. [platform.json](flow/platform.json) lists the pinned revision and file hashes. Users supply their own copies. The platform has a [directory license](https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts/blob/a535bec8a8ea1c271d62033715aa6553ed124e4b/flow/platforms/nangate45/LICENSE) and individual upstream notices. This package conveys no rights to redistribute those inputs. |
| [ASAP7](https://github.com/The-OpenROAD-Project/asap7) | Predictive technology for historical estimates. The distribution excludes device cards, fitted power and timing libraries, process kits and physical designs. |
| [IHP Open PDK](https://github.com/IHP-GmbH/IHP-Open-PDK) and [Tiny Tapeout IHP template](https://github.com/TinyTapeout/ttihp-verilog-template) | Separate SG13G2 prototype study. The template, wrapper, process files and layout are excluded. |
| [Icarus Verilog](https://github.com/steveicarus/iverilog), [Yosys](https://github.com/YosysHQ/yosys), [OpenROAD](https://github.com/The-OpenROAD-Project/OpenROAD) and [OpenSTA](https://github.com/The-OpenROAD-Project/OpenSTA) | Simulation, synthesis, placement, routing, timing and power. The project includes its own scripts. Install the tools separately under their respective licenses. |
| [ngspice](https://ngspice.sourceforge.io/) and [VA-Models](https://github.com/dwarning/VA-Models) | Historical component simulations. Data summaries are included. Simulator binaries, model implementations and device decks are excluded. |

Technology and project names identify the inputs and comparison conditions. The documents and estimates have no foundry or standards-body certification.
