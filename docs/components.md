# What thirteen component studies found

The two useful changes apply to a **24-bit register bank**. A register bank is a small part of the chip that holds data between clock pulses. Keeping inactive registers quiet saved energy on some workloads. The best choice depended on how often the bank was updated.

| Confirmed change relative to the matched W11 bank | Full activity | Alternating halves | Idle |
| --- | ---: | ---: | ---: |
| R005 AB, shared clock phase and switched feedback | **13.01%** | −1.61% | −72.32% |
| R006 A, add separate clock enables | 10.92% | **14.88%** | 43.64% |
| R006 AB, also accept inverted data | 10.19% | 14.77% | **44.92%** |

Positive values mean less energy. Negative values mean more. These comparisons use each study’s own reference and wiring assumptions. The idle case measures the cost of waiting. It provides no result throughput. Do not sum percentages across rows.

## Why the two advances matter

R005 shared a complementary clock signal across nearby registers and disconnected a feedback path during writes. This helped when all 24 bits were active. It still spent clock energy when no writes occurred, and it lost ten previously successful short-return cases. It preserved all 48 long-return cases.

R006 took that storage design and enabled each half of the bank independently. Its second change accepted an already inverted data signal. Clock control alone achieved a slightly larger reduction on alternating writes. The combination saved more at idle. The clock commands had to arrive early, with the tested return commands at 190 ps or later. A shorter request or a different electrical load can invalidate the result. Comparisons with the original W11 bank include the drivers and tested wiring. W11 is the reference register and load configuration used in this fixture.

## Decisions across the series

| Study | Observation | Decision |
| --- | --- | --- |
| R001 | Suppressing clock pulses helped locally. Request generation and source drive consumed the saving. | Keep the free-running bank. |
| R002 | Moving clock-control work between drivers failed to clear the 3% threshold across both models. | Investigate the receiving registers. |
| R003 | Full activity used less energy, but clock edges took up to 387.4 ps against a 320 ps limit. | Reject the apparent saving. |
| R004 | Always-on feedback increased energy by 22.38% and lost four long captures. | Switch the feedback path during writes. |
| R005 | Shared clock phase and switched feedback saved 13.01% on full activity. | Retain only for that workload. |
| R006 | Independent clock enables saved energy when alternating between the two halves. | Retain the qualified combination and distinguish the simpler variant. |
| R007 | A 4.36% adder-path saving coincided with extra signal hazards in 18 cases. | Keep the reference path. |
| R008 | A shorter unwanted pulse cost 6.30% more energy. | Revisit the number of active stages. |
| R009 | A faster output saved only 2.28% and lost stress cases. | Retain R006. |
| R010 | Separate storage and output drivers resolved nominal stress failures but missed the 3% energy threshold. | Retain R005 and R006 in their tested roles. |
| R011 | Apparent savings of 4.38% required longer input stability. A paired check found 36 long-capture failures. | Reject the timing trade-off. |
| R012 | A precharged differential input and direct storage failed the loaded-energy and capture tests. | Retain the earlier bank. |
| R013 | The combined adder passed only 40 of 64 and 41 of 64 powered cases. The reference passed all 64 twice. | Reject the combination even though its successful subset used about 2% less energy. |

## Which changes could be combined

The [closing study](integration.md) starts with R006, adds R010 output isolation and tests a different way to supply complementary clocks. Its arithmetic comparison combines the carry idea from R007 with the sum circuit from R013. It also compares the earlier full-activity solution and the separately controlled halves on data from the two selected whole-core designs.

## Check the numbers

[bank-energy.csv](../data/bank-energy.csv) contains the 96 bank measurements from R005 and R006. Each phase covers two electrical models, three activity patterns and four versions. The primary integration used Gear with a 12 ps step. Confirmation used trapezoidal integration with a 6 ps step. Read energies in femtojoules per fixture cycle.

For each design, add the two corner totals and divide by the sum of the corresponding reference totals. Subtract the ratio from one and multiply by 100. For R005 AB at full activity, the reference totals were 13.61523 and 14.08138 fJ. The modified bank used 11.75099 and 12.34157 fJ. This gives a reduction of 13.0126%. Run `python3 verify.py` to check all 36 paired savings.

[component-summary.csv](../data/component-summary.csv) contains 494 aggregate comparisons across the thirteen studies. A and B denote study-specific changes, AB their direct combination. The labels are local to the study and circuit being tested. `matched` counts cases in which both control and candidate worked, and `lost` counts working reference cases lost by the candidate. Read these before comparing energy. The labels R001 through R013 here belong to the component series, separate from the older full-core trial numbers.

These 0.32 V transistor simulations establish behavior on the specified fixtures. The released tables support checking the arithmetic. Device cards, simulator plug-ins and raw waveforms are outside the package. Neither the 13.01% nor the 14.77% can be applied directly to an entire circuit.
