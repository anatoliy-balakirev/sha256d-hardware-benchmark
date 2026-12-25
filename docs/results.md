# Results and limitations

## What the 53.95% figure means

A result is one full double SHA-256 digest of an independent 80-byte input. The models count energy in the core, including its clock tree, switching nets, cells, leakage and modeled loads. The arithmetic is `100 × (1 − candidate energy / reference energy)`.

| Same 45 nm platform | Reference | Banked |
| --- | ---: | ---: |
| Internal cell power | 707.840 µW | 289.723 µW |
| Switching on nets | 503.830 µW | 196.425 µW |
| Leakage | 316.772 µW | 217.651 µW |
| Total | 1,528.442 µW | 703.799 µW |
| Energy per result | 11.0387346 nJ | 5.0829891 nJ |
| Setup margin | 34.45 ns | 33.09 ns |
| Hold margin | 0.05 ns | 0.01 ns |

The banked configuration gave **2.1717 times as many results per joule** in this comparison. The core still took 195 enabled clocks. Most of the modeled reduction came from internal cell activity and net switching. Timing margin decreased. The simultaneous changes to storage, data movement, arithmetic mapping and clock distribution prevent attribution to a single change.

The initial 45 nm test used zero-delay gate simulation and coarser routing estimates. Under that method, the reference used 7.435617 nJ and shared arithmetic with two banks used 6.480872 nJ, a 12.84% reduction. The combined variant used 6.890350 nJ, losing some of that benefit. The later 53.95% figure uses a different baseline. The percentages cannot be added.

## Separate comparisons

**130 nm prototype.** The independent SG13G2 study included an 8-bit wrapper and built-in test. At 10 MHz, 1.20 V and 25 °C it estimated 18.69862 nJ for the reference and 16.84155 nJ for the eight-bank ripple configuration, down 9.93%. This comparison used global routing, 16 warm-up results and 16 measured results. A different implementation reached detailed layout. Neither was submitted for fabrication. The released eight-bank source contains only the inner core.

**7 nm research model.** The earlier routed 0.70 V case used 0.5277 nJ on the selected typical model. A later 0.32 V projection appeared to beat the historical 45 nm reference by 107.17× but had 15,795 pin-transition violations. Repairing the reported violations raised the estimate to 146.01 pJ. We excluded the failed projection from the headline result.

**Earlier trials.** The original whole-core trial R14 predates the component studies. The [86 design trials from R15 to R100](../data/earlier-trials.csv) include 81 small timing screens and five larger grids. R89 was retained. Comparing the two batches in [validation.csv](../data/validation.csv) gives the longer-test means below. Short screening estimates and longer-test means can differ.

**Later trials.** The 900 entries numbered R101 to R1000 are individual design trials. Of those, 617 passed all six short screening checks. Five of those 900 have a full qualification grid recorded, with four passing all 18 checks. The long comparisons also include earlier controls. Each mean below combines two equal sets of 16 results in each model at an 8,350 ps period.

| Trial | TT50 | SS100 | Checks | Minimum timing margin |
| --- | ---: | ---: | ---: | ---: |
| R89, previous control | 93.832 pJ | 117.832 pJ | 18/18 | 11.16 ps |
| R961, selected with 10 ps minimum | 90.757 pJ | 115.118 pJ | 18/18 | 11.16 ps |
| R973, selected with 20 ps minimum | 90.779 pJ | 115.179 pJ | 18/18 | 20.73 ps |
| R1000, final trial | 90.743 pJ | 115.117 pJ | 15/18 | −53.84 ps |

R961 saved 3.277% and 2.303% against R89. R973 retained more timing margin. R1000 failed the timing requirement despite slightly lower energy. The small energy difference between the two selected designs has no established significance in silicon.

TT50 and SS100 identify fitted table sets. Both inherited slow, 100 °C header metadata. Some models reuse physical assumptions and scaled power data. Wire extraction was held fixed. Sixteen unused outputs lacked parasitic annotations. The estimates apply to the defined test conditions. The 0.32 V values rely on research models without foundry qualification. A ratio between 45 nm and this study also changes technology, voltage, clock and modeling method.

## How the component work fits

The [50 exploratory electrical studies](../data/exploratory.csv) came before the more structured [thirteen studies](components.md). The earlier work had 1,474 aggregate comparisons. In four of them there were no valid matches, so the energy comparison is blank. The other 1,470 rows can be checked directly from the paired means. Each row uses its own reference and conditions. Similar labels can represent different loads. In study 19, the offset labels begin with `offset_` so spreadsheets read negative offsets as text.

For example, the six-fin clock control in study 50 used 6.5037 fJ per cycle against 7.1403 fJ for a free-running clock, a saving of 8.92%. This average gave five clock schedules equal weight across three models. A request was already available. The later work charged for more of the surrounding circuitry and tested other schedules. [The closing study](integration.md) checks those circuit ideas against clock groups in the two selected designs.

## How to read the data

| File | Contents | Important distinction |
| --- | --- | --- |
| [initial.csv](../data/initial.csv) | Nine globally routed 45 nm cases with clock gating | Compare within this file. Gate delays were omitted. |
| [routed.csv](../data/routed.csv) | Twelve extracted-wire rows, including diagnostics | Filter by platform, corner, trace, input range and delay method. The power breakdown by circuit group overlaps the breakdown by power type. |
| [rejected.csv](../data/rejected.csv) | Six unsuccessful designs and first observed failures | A wrong digest or input handshake disqualifies the attempted design. |
| [wrapper.csv](../data/wrapper.csv) | Nine separate 130 nm cases | Includes the wrapper and its clocking. |
| [earlier-trials.csv](../data/earlier-trials.csv) | 86 design trials in the earlier R15 to R100 screen | Stress counts vary. The energy columns use the short comparison. |
| [exploratory.csv](../data/exploratory.csv) | 50 exploratory electrical studies | The detail and confirmation rows can cover different workloads. |
| [screen.csv](../data/screen.csv) | Short-test outcomes for all 900 later trials | Blank grid cells mean a full grid was not recorded. Each trial is a variant. Parent IDs can refer to earlier controls. |
| [validation.csv](../data/validation.csv) | Two input sets and two models for seven designs | `independent` and `blind` identify different input batches. The grid columns summarize wider checks than the energy row. |

The [component](components.md) and [integration](integration.md) guides describe their additional tables. The tables contain selected numerical records from simulations. There is no silicon measurement, statistical confidence interval or whole-system power result. A single component's saving cannot be applied to every part of a device. The release contains no production design kit, external power supply model or revenue estimate.
