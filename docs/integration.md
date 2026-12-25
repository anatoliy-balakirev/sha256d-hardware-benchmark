# Can the component savings carry over?

**The best complete designs remain R961 and R973.** R961 gives the lowest energy estimate among the later designs that passed all 18 timing checks. R973 is the more conservative choice. It gives up less than 0.06% of modeled energy for 20.73 ps of minimum timing margin instead of 11.16 ps. Both [gate designs](../netlists/) are included.

This closing study asked whether the earlier component improvements could be combined in those circuits. It used the same engineering review structure as the [thirteen component studies](components.md). This is a separate study. Its label does not refer to the much earlier full-core design trial R14.

## Start with the existing circuits

Both [R961](../netlists/R961.v) and [R973](../netlists/R973.v) have 5,890 cells. Each contains 524 of the W11 registers used for the register-bank comparison. Only three local clock branches have exactly 24 of them and no other loads. That gives a direct match for 72 registers and three exclusive drivers. The other registers would require regrouping or a different circuit. Those operations would change the wiring and timing.

The [instance table](../data/leaf-power.csv) accounts for these 75 cells. The totals below use two 16-result sets for each of the two fitted models. An energy of zero for the selected region gives an intentionally optimistic limit at fixed throughput, assuming everything else stays the same.

| Whole design and model | Whole core, pJ | Selected groups, pJ | Share | If that region were free, pJ |
| --- | ---: | ---: | ---: | ---: |
| R961 TT50 | 90.7567 | 3.7458 | 4.127% | 87.0109 |
| R961 SS100 | 115.1180 | 4.0722 | 3.537% | 111.0457 |
| R973 TT50 | 90.7790 | 3.7458 | 4.126% | 87.0331 |
| R973 SS100 | 115.1795 | 4.0723 | 3.536% | 111.1072 |

For context, one hundredth of the historical 45 nm reference is 110.3873 pJ. R961 would need to save 4.7306 pJ at SS100. Removing all the selected energy would still leave it 0.6584 pJ above that target. A switch to a different node and different voltage also changes how energy is modeled. This ratio cannot measure the contribution of a circuit change alone.

## Check whether the useful workload exists

A behavioral replacement of the three groups preserved both complete designs' digital outputs under continuous clocks and pauses. There is one command per whole group. The existing upstream clock control already suppresses three pulses out of every 195. Gating either half independently would need a separate reason to skip an update.

In [the recorded activity](../data/activity.csv), only **47 of 187,776 updates to a 12-bit half** repeated its preceding value over 163 inputs after warm-up. This gives a retrospective upper bound on skips based only on unchanged data for these particular halves. A real decision circuit would also need time and energy.

For the first 16 measured inputs, each group provided 720 eligible four-edge windows. Four consecutive updates of a 24-bit register can change at most 96 bits in total. Exclude the first four-edge window of each 64-pulse burst, then rank by changes and break ties by position. Use the minimum, the upper middle and the maximum. The nine selected windows have 27 to 73 changes. The later 163-input count includes the first 16 inputs.

| Local clock group | Low | Middle | High | Unchanged halves, 163 inputs |
| --- | ---: | ---: | ---: | ---: |
| 3 | 27 | 48 | 71 | 24 |
| 4 | 27 | 49 | 73 | 11 |
| 6 | 27 | 48 | 68 | 12 |

Only **64 of 22,005 windows** in the longer check reached even the smallest selected high count of 68. [The distribution](../data/activity-bins.csv) shows how often each count occurred. This is descriptive. It does not define a threshold for switching circuit designs. No future activity was assumed known to a controller.

## Controlled comparisons

The main study ran 1,912 transistor simulations. It used 1,112 discovery runs, 448 primary runs and 352 confirmations. A second set of 480 runs revisited every crossed data-return setting. The [measurement table](../data/integration.csv) includes all 2,392 observations. The [3 ps diagnostic table](../data/refinement.csv) holds 72 additional tests. A [further convergence check](../data/convergence.csv) covers 48 runs at smaller steps. Results retain the original classifications even when later resolution changed a borderline finding.

Energy is signed supply energy plus positive energy delivered by input sources. The bank figures include input drive, clock wiring, registers and control over four measured cycles at 0.32 V, with an 8,350 ps period and a 3,950 ps high phase. Compare the sums of matched energies within the same activity class. A positive saving means less energy. The two fitted models are TT50 and SS100. The receiver stress sweep adds other load and temperature conditions.

### Storage and clocks

The reference is the two-lane register bank from R006 with a matched entry wire. A isolates the output driver as in R010. B creates two complementary clock roots upstream of the long local wires, each driving two six-bit branches. AB uses both changes. The primary test required a 3% reduction over both models with alternating half-bank writes, no new errors on qualifying captures, no more than 80 ps of added delay, edge times at most 320 ps and agreement within 0.5 percentage points per model.

| Change | Alternating, primary | Alternating, confirmation | Full, confirmation | Idle, confirmation |
| --- | ---: | ---: | ---: | ---: |
| A · output isolation | 2.0845% | 2.0827% | 2.4595% | 0.0624% |
| B · earlier inverse clock | −0.0180% | −0.0169% | −0.0492% | 0.1827% |
| AB · both | 2.0606% | 2.0611% | 2.4119% | 0.1812% |

The combined circuit finished 75 to 80 ps earlier for alternating writes, but used slightly more energy than A on its own. In the slow model for the primary half-bank test, adding B to A trimmed about 0.015 fJ from the branch and added about 0.014 fJ to the registers plus 0.002 fJ to the sources. Those costs nearly canceled. Neither A nor AB met the 3% threshold.

A and AB each passed 24 of 24 loaded receiver stresses, improving on 21 of 24 for the reference and B. In stress 022 the reference register output crossed the midpoint about 4,588 ps after launch. A brought this down to 446 ps. This gain in tolerance is worth preserving as a separate finding.

All 48 working reference captures with return commands of 190 ps or later survived in each method. At 140 ps, AB lost three working reference cases in both methods. The failure mode was sensitive to numerical resolution. In case 033 the coarse solution gave no output edge. The finer method produced an edge that crossed too slowly. A capture can fail the timing requirement even when the final level is correct.

**Two of the three short-return failures persisted.** In case 053, Gear and trapezoidal integration gave 332.72 and 317.55 ps at a 3 ps step. Both passed at 1.5 ps and again at 0.75 ps. At the smallest step, 053 gave 313.74 and 312.91 ps. Cases 033 and 043 still exceeded 348 ps in both methods. On the adjacent 149 ps commands, all three combinations passed at a 3 ps step. These are source commands in the test fixture, so they cannot set a safe input timing limit for a new layout.

### Arithmetic

Here the labels identify different changes. A uses the factored carry circuit from R007. B uses the partially shared sum circuit from R013. AB combines them. The reference uses a buffered carry. The powered tests include three driving cells, the cell under test and their loads. Every profile covers all 64 ordered transitions of three inputs.

| Circuit | Isolated saving, primary / confirmation | Powered saving, primary / confirmation | Powered profiles passing, each run | Profiles with more unwanted crossings or incomplete swings |
| --- | ---: | ---: | ---: | ---: |
| A · factored carry | 6.59% / 6.69% | 4.38% / 4.38% | 64 of 64 | 18 / 17 |
| B · shared sum | −4.19% / −4.34% | −2.62% / −2.64% | 64 of 64 | 24 / 22 |
| AB · both | 3.01% / 3.04% | 1.85% / 1.83% | 64 of 64 | 23 / 27 |

Isolated savings use only working pairs. A and AB each matched 15 of 18 reference cases in the primary run and 16 of 18 in confirmation. B matched 13 in each. All three alternatives passed the powered output and slew checks across both runs. Separately, the adoption rule rejected any increase in unwanted transitions in any profile. A met the energy threshold and failed this rule. AB missed both requirements. This restores the output coverage lost in R013, where the combination passed only 40 and 41 powered profiles.

One directly driven reference case changed from a 320.07 ps edge to 319.06 ps. A 3 ps check crossed both transition sequences with both methods. The four times were 318.88 to 318.92 ps. The B variant exceeded 325 ps each time. The original pass counts stay visible.

Across the study, 49 selected decks were simulated again. A separate calculation checked each saved supply integral, point count and 10,944 sampled levels in total, including the slower and failing conditions. The largest energy difference was below 0.000001 fJ. The largest voltage difference was below 0.000001 V. These checks test numerical reproducibility on the same simulator and device model.

## Testing the actual interfaces

For each of the nine selected windows, the additional experiment replayed the preceding value and four data updates on a loaded bank. It repeated nine circuit versions with both models and numerical methods. The [324 replays](../data/loaded-windows.csv) all passed the electrical checks. An independent calculation from their raw waveforms checked the energy and output levels. The replays assume a 70 ps clock edge, 2,470 ps of nominal setup with up to 75 ps of stagger, lumped loads from the existing layouts, and the same input polarity as the W11 registers. No skipped half-bank clocks are assumed. The two local requests remain high during the burst.

The percentages below are energy savings against the W11 implementation. Each entry gives equal weight to the nine four-clock windows, then takes the ratio of summed energies. These are deliberately selected extremes and middle cases. They do not estimate the frequency of each condition in service.

| Identifier | Tested change | TT50 Gear | TT50 trap | SS100 Gear | SS100 trap |
| --- | --- | ---: | ---: | ---: | ---: |
| R005 | Switched feedback and shared clock phase | −5.75% | −5.64% | −5.59% | −5.46% |
| R006A | Independent requests | −8.72% | −8.62% | −9.74% | −9.63% |
| R006AB | Requests plus inverted input | −11.59% | −11.57% | −14.42% | −14.37% |
| R010A | R006AB plus isolated output | −9.33% | −9.31% | −12.23% | −12.18% |
| fork | R006AB plus earlier inverse clock | −11.46% | −11.44% | −14.25% | −14.20% |
| both | R006AB plus both changes | −9.23% | −9.20% | −12.06% | −12.01% |
| wordfork | Earlier inverse clock and original input, no half gates | −5.67% | −5.56% | −5.49% | −5.37% |
| wordboth | Earlier inverse clock and isolated output, no half gates | −6.26% | −6.23% | −7.92% | −7.85% |

No replacement met the requirement of 3% savings in each model and method with no individual loss. The largest paired change between methods was under 0.15 percentage points. For the best alternative, `wordfork`, the worst loss was 27.96% in the low-activity window of group 4. It won 12 of 36 comparisons, all in the high-activity windows.

| Changes in four clocks | W11, fJ/cycle | wordfork, fJ/cycle | Saving |
| --- | ---: | ---: | ---: |
| Low | 5.0955 | 6.3768 | −25.15% |
| Middle | 7.3865 | 7.8187 | −5.85% |
| High | 9.7742 | 9.2894 | 4.96% |

The clock branch for `wordfork` consumed about 2.16 fJ more per cycle across all three activity levels. The receiving registers saved only 1.33 fJ at low activity. They saved 3.41 fJ at high activity, enough to pay the extra source and clock costs in those windows. In the fully gated `both` design the input-polarity adapters alone drew an average 0.778 fJ per cycle. Their energy is already part of the source column.

## What readers can check

- Run `python3 verify.py` to recompute the paired results, coverage, energy components and shares of the existing designs. The [reproduction guide](reproduce.md) explains how to exercise the full gate models and repeat the clock activity checks.
- In the [main table](../data/integration.csv), use `phase`, `domain` and `test` to group equal cases. The fields `spacing_ps` and `pins` mean return time and setup for discovery cases. On arithmetic paths they mean input spacing and pin order. Test numbers reset on confirmation. Match conditions across phases.
- Gear integration used a maximum step of 12 ps, except for 8 ps on receiver stresses. Trapezoidal integration used 6 ps and a second input ordering on the arithmetic cases. The 3 ps diagnostic runs cover both methods. In the [refinements](../data/refinement.csv), the cell case uses the primary ID and includes the sequence seed.
- `total_fJ` is the sum of core, source, receiver and overhead. It is per cycle for the banks and per transition slot for the arithmetic fixtures. Compare only like fixtures. A valid arithmetic row can still have additional unwanted crossings. The stricter rule checks those separately.
- The simulator reported that it ignored the inherited `etaqm` model parameter. The low-voltage devices are predictive. The comparisons share that limitation. A missing default simulator initialization file was also reported. The runs used explicit model loading and settings. The public tables omit process files, simulator extensions and raw waveforms.

The digital test verifies the interface. The loaded samples estimate component energy with existing capacitances and assumed input timing. Neither determines what a newly laid-out full core would consume. No electrical replacement cleared the stated criteria, so no new layout was justified. The existing complete designs and their modeled trade-offs remain the supported results.
