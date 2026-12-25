"""Recalculate the report from the published CSV files. No third-party packages."""
import csv
import re
from math import isclose
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parent


def check(value, reason):
    if not value:
        raise ValueError(reason)


def read(name, size):
    with (BASE / "data" / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    check(len(rows) == size, "Row count in " + name)
    check(all(None not in row and None not in row.values() for row in rows), "Malformed CSV in " + name)
    return rows


def same(x, y):
    check(isclose(float(x), float(y), rel_tol=2e-6, abs_tol=1e-8), f"{x} differs from {y}")


def saving(a, b):
    return 100 * (1 - b / a)


def energy(row, watts, period_ps, target):
    # Microwatts times picoseconds gives attojoules. Divide by 1e9 for nJ.
    same(float(row[watts]) * 195 * period_ps / 1e9, row[target])


def routed_results():
    initial = read("initial", 9)
    for row in initial:
        check(row["run"] == "global" and row["clock_gating"] == "1", "Initial conditions")
        energy(row, "total_uW", 37037, "energy_nJ")
    first = {row["design"]: float(row["energy_nJ"]) for row in initial}
    print(f"Initial B1 to shared     {saving(first['B1'], first['shared']):.2f}% lower")
    routed = read("routed", 12)
    for row in routed:
        energy(row, "total_uW", 37037, "nJ")
        same(sum(float(row[key]) for key in ("internal_uW", "switch_uW", "leakage_uW")), row["total_uW"])
    pair = [x for x in routed if x["platform"] == "Nangate45" and x["trace"] == "rcxmids1n16"]
    check(len(pair) == 2, "Expected a matched pair")
    for row in pair:
        conditions = ["typical", "1.1", "25", "1", "16", "mid", "extracted", "1", "0", "0"]
        fields = "corner V degC start messages delay wires passes_checks route_markers electrical_flags"
        check([row[k] for k in fields.split()] == conditions, "Unmatched conditions")
        check(min(float(row[k]) for k in ("setup_ps", "hold_ps")) >= 0, "Timing")
    rows = {row["design"]: row for row in pair}
    old = float(rows["base-1-std-orig-plain"]["nJ"])
    new = float(rows["quiet+pre-4-both-lean-trim1"]["nJ"])
    same(old, 11.0387346)
    same(new, 5.0829891)
    print(f"Routed 45 nm             {old:.7f} -> {new:.7f} nJ")
    print(f"                         {saving(old, new):.3f}% lower, {old/new:.4f}x results/J")
    rejected = read("rejected", 6)
    check(all(r["first_failure"] in ("first result", "input handshake") for r in rejected),
          "Missing functional failure")
    wrapper = read("wrapper", 9)
    for row in wrapper:
        energy(row, "core_and_wrapper_uW", 100000, "energy_nJ")
    cases = {r["case"]: float(r["energy_nJ"]) for r in wrapper}
    print(f"130 nm with wrapper      {saving(cases['ref'], cases['serial8']):.2f}% lower")


def final_results():
    screen = read("screen", 900)
    check([int(x["revision"]) for x in screen] == list(range(101, 1001)), "Trial numbering")
    check(all((x["screen"] == "pass") == (int(x["screen_passed"]) == 6) for x in screen),
          "Screen classification")
    passed = sum(x["screen"] == "pass" for x in screen)
    check(passed == 617, "Screen count")
    print(f"Short screen             {passed} of {len(screen)} passed six checks")
    rows = read("validation", 28)
    corners = ("TT50", "SS100")
    ids = (14, 89, 93, 100, 961, 973, 1000)
    expected = {(n, c, p) for n in ids for c in corners for p in ("blind", "independent")}
    check({(int(q["revision"]), q["corner"], q["pattern"]) for q in rows} == expected, "Missing pair")
    for x in rows:
        check(x["period_ps"] == "8350" and x["measured"] == "16" and x["delay"] == "mid"
              and int(x["window_ps"]) == 16 * 195 * 8350, "Observation window")
        same(sum(float(x[k]) for k in ("internal_pJ", "net_pJ", "static_pJ")), x["core_pJ"])
    print("Finalists                TT50 pJ   SS100 pJ   checks    min ps")
    means = {}
    for n in ids:
        chosen = [x for x in rows if int(x["revision"]) == n]
        checks = {(int(x["grid_passed"]), float(x["grid_minimum_ps"])) for x in chosen}
        check(len(checks) == 1, "Inconsistent qualification")
        count, margin = checks.pop()
        check((count == 18 and margin >= 10) if n != 1000 else (count == 15 and margin < 0),
              f"Timing outcome for {n}")
        means[n] = [mean(float(x["core_pJ"]) for x in chosen if x["corner"] == c) for c in corners]
        print(f"R{n:<5}                 {means[n][0]:9.4f}  {means[n][1]:9.4f}    {count}/18  {margin:8.4f}")
    print("R961 vs R89              " + " / ".join(
        f"{saving(x, y):.3f}% lower" for x, y in zip(means[89], means[961])))


def history():
    early = read("earlier-trials", 86)
    check([int(x["revision"]) for x in early] == list(range(15, 101)), "Earlier design trials")
    check(all(0 <= int(x["stress_passed"]) <= int(x["stress_cases"]) in (4, 18)
              and 14 <= int(x["parent"]) < int(x["revision"]) for x in early), "Parent or timing data")
    selected = [int(x["revision"]) for x in early if x["stress_cases"] == "18"]
    check(selected == [24, 33, 89, 93, 100], "Larger grid selection")
    studies = read("exploratory", 1474)
    check({int(x["study"]) for x in studies} == set(range(1, 51)), "Exploratory studies")
    pairs = 0
    for row in studies:
        count = int(row["matched"])
        check(count + int(row["lost"]) == int(row["reference_pass"])
              and count + int(row["regained"]) == int(row["design_pass"]), "Case matching")
        if not count:
            check(not row["combined_pct"], "Energy comparison without valid cases")
            continue
        pct = saving(float(row["reference_mean_fJ"]), float(row["mean_fJ"]))
        check(abs(pct - float(row["combined_pct"])) < 0.000002, "Matched energy difference")
        pairs += 1
    check(pairs == 1470, "Earlier component pairs")
    final = next(x for x in studies if x["study"] == "50" and x["phase"] == "detail"
                 and x["design"] == "g6fork" and x["reference"] == "f6fork")
    check(int(final["matched"]) == 15, "Expected three models and five schedules")
    print(f"Exploratory study 50     {float(final['combined_pct']):.4f}% lower in the equal mix")


def components():
    rows = read("component-summary", 494)
    bank = read("bank-energy", 96)
    check({r["study"] for r in rows} == {f"R{i:03}" for i in range(1, 14)}, "Study IDs")
    totals = {}
    for r in bank:
        key = (r["study"], r["phase"], r["activity"], r["role"], r["corner"])
        check(key not in totals, "Repeated bank case")
        check(r["wrong"] == "0" and r["edge_errors"] == "0", "Bank capture or clock error")
        same(sum(float(r[k]) for k in ("core_fJ", "source_fJ", "receiver_fJ", "overhead_fJ")),
             r["total_fJ"])
        totals[key] = float(r["total_fJ"])

    savings = {}
    for row in rows:
        if row["study"] not in ("R005", "R006") or row["domain"] != "bank":
            continue
        prefix = (row["study"], row["phase"], row["activity"])
        def total(role):
            return sum(totals[prefix + (role, c)] for c in ("TT50", "SS100"))
        pct = saving(total("ref"), total(row["role"]))
        same(pct, row["saving_pct"])
        savings[prefix + (row["role"],)] = pct
    check(len(savings) == 36, "Bank comparisons")
    print("24-bit bank              full       half       idle   (% saved)")
    for study, role in (("R005", "AB"), ("R006", "A"), ("R006", "AB")):
        values = [savings[study, "confirm", activity, role] for activity in ("all", "half", "idle")]
        print(f"{study} {role:2}             " + "".join(f"{x:11.4f}" for x in values))
    cases = {r["phase"]: (int(r["passed"]), int(r["cases"]), int(r["lost"]))
             for r in rows if (r["study"], r["domain"], r["role"]) == ("R013", "path", "AB")}
    check(cases == {"primary": (40, 64, 24), "confirm": (41, 64, 23)}, "R013 path coverage")
    print("R013 combined path       40/64 and 41/64 passed")


def leaf_budget():
    from collections import defaultdict
    from itertools import product
    power = read("leaf-power", 600)
    validation = read("validation", 28)
    print("Existing 24-bit clock groups (registers plus dedicated drivers)")
    for label in ("R961", "R973"):
        source = (BASE / "netlists" / (label + ".v")).read_text()
        cells = {i: (c, dict(re.findall(r"\.(\w+)\(([^()]+)\)", ports)))
                 for c, i, ports in re.findall(r"^ (\w+) (\S+) \((.*?)\);", source, re.M | re.S)}
        check(len(cells) == 5890, "Cell count")
        groups = defaultdict(set)
        for ident, (typ, pins) in cells.items():
            if typ.endswith("_W11"):
                groups[pins["CLK"]].add(ident)
        check(sum(map(len, groups.values())) == 524, "W11 count")
        eligible = {key: val for key, val in groups.items() if len(val) == 24}
        check(len(eligible) == 3, "Intact banks")
        expected = set()
        for wire, registers in eligible.items():
            hits = {n for n, (_, ports) in cells.items() if wire in ports.values()}
            drivers = hits - registers
            check(len(drivers) == 1, "Shared clock loads")
            driver = drivers.pop()
            check(cells[driver][1]["Y"] == wire, "Clock driver mismatch")
            expected.update((wire, n, "register") for n in registers)
            expected.add((wire, driver, "driver"))
        values = defaultdict(list)
        for model, batch in product(("TT50", "SS100"), ("independent", "blind")):
            selected = [x for x in power if (x["trial"], x["model"], x["inputs"]) == (label, model, batch)]
            check(len(selected) == len(expected) and
                  {(x["leaf"], x["instance"], x["role"]) for x in selected} == expected,
                  "Power records do not match the public netlist")
            row = next(x for x in validation
                       if (x["revision"], x["corner"], x["pattern"]) == (label[1:], model, batch))
            subtotal = sum(float(x["reported_W"]) for x in selected) * 195 * float(row["period_ps"])
            values[model].append((subtotal, float(row["core_pJ"])))
        for model, pairs in values.items():
            local, whole = map(mean, zip(*pairs))
            print(f"{label} {model:<6}   {local:.4f} pJ of {whole:.4f} pJ ({100*local/whole:.3f}%)")


def waveform_status(r):
    from math import isfinite
    fields = "core_fJ source_fJ receiver_fJ overhead_fJ total_fJ latest_ps max_slew_ps".split()
    check(all(isfinite(float(r[k])) for k in fields), "Non-finite result")
    same(sum(float(r[k]) for k in fields[:4]), r["total_fJ"])
    check(float(r["total_fJ"]) > 0, "Nonpositive total energy")
    check(0 <= int(r["wrong"]) <= int(r["checks"]), "Invalid sampled level count")
    check(0 <= float(r["max_slew_ps"]), "Invalid edge time")
    for k in ("edge_errors", "extra_crossings", "incomplete"):
        check(int(r[k]) >= 0, "Negative anomaly count")
    clean = r.get("domain") not in ("cell", "path")
    ok = (float(r["max_slew_ps"]) <= 320 and int(r["wrong"]) == 0 and int(r["edge_errors"]) == 0
          and (not clean or int(r["extra_crossings"]) == int(r["incomplete"]) == 0))
    check(r["valid"] == str(int(ok)), "Invalid pass flag")
    return ok


def integration():
    from collections import Counter, defaultdict
    fine = read("refinement", 72)
    checks3 = set()
    for r in fine:
        waveform_status(r)
        check(r["step_ps"] == "3" and r["method"] in ("gear", "trap"), "Refined integration step")
        check(r["role"] in ("ref", "A", "B", "AB"), "Refinement role")
        checks3.add((r["case"], r["seed"], r["role"], r["method"]))
    check(len(checks3) == 72 and {(x[0], x[1]) for x in checks3} ==
          {("combined033", "-"), ("combined043", "-"), ("combined071", "-"),
           ("combined034", "-"), ("combined044", "-"), ("combined053", "-"), ("combined054", "-"),
           ("cell-044", "7127"), ("cell-044", "7951")}, "Refinement cases")
    v = [float(x["max_slew_ps"]) for x in fine if x["domain"] == "cell" and x["role"] == "ref"]
    check(318 < min(v) and max(v) < 320, "Reference refinement")
    print(f"3 ps cell rechecks       reference slew {min(v):.4f} to {max(v):.4f} ps")
    narrow = read("convergence", 48)
    index = set()
    for r in narrow:
        waveform_status(r)
        check(int(r["spacing_ps"]) == 140 and r["step_ps"] in ("1.5", "0.75"), "Fine pulse step")
        check(r["case"] in ("combined033", "combined043", "combined053") and
              r["role"] in ("ref", "A", "B", "AB") and r["method"] in ("gear", "trap"), "Pulse profiles")
        index.add(tuple(r[k] for k in ("case", "method", "step_ps", "role")))
    check(len(index) == 48, "Missing short-return refinement")
    for step in ("1.5", "0.75"):
        both = [r for r in narrow if r["role"] == "AB" and r["step_ps"] == step]
        print(f"{step} ps step at 140 ps    {sum(int(r['valid']) for r in both)}/6 passed for the combination")
    trials = read("integration", 2392)
    counts = Counter((x["phase"], x["domain"]) for x in trials)
    expected = {("explore", "pilot"): 240, ("explore", "alternative"): 392,
                ("explore", "combined"): 480, ("primary", "stress"): 96, ("return", "combined"): 480}
    for phase in ("primary", "confirm"):
        for domain, size in (("bank", 24), ("cell", 72), ("path", 256)):
            expected[phase, domain] = size
    check(counts == expected, "Incomplete integration study")
    pairs = defaultdict(dict)
    for r in trials:
        phase, bank, name, role = (r[x] for x in ("phase", "domain", "test", "role"))
        check(r["id"] == name + "-" + role and role in ("ref", "A", "B", "AB"), "Bad trial ID")
        first = phase in ("primary", "explore")
        check(r["method"] == ("gear" if first else "trap") and
              int(r["step_ps"]) == (8 if bank == "stress" else 12 if first else 6), "Integration step")
        r["ok"] = waveform_status(r)
        group = pairs[phase, bank, name]
        check(role not in group, "Repeating case")
        group[role] = r
    for (phase, domain, name), group in pairs.items():
        roles = {"pilot": {"ref", "A"}, "alternative": {"ref", "B"}}.get(domain, {"ref", "A", "B", "AB"})
        check(set(group) == roles, "Unpaired cases")
        for key in "corner load activity slew_in_ps order spacing_ps pins method step_ps".split():
            check(len({r[key] for r in group.values()}) == 1, "Unmatched cases")
    def select(phase, domain, activity=None):
        return [g for (p, d, test), g in pairs.items() if (p, d) == (phase, domain) and
                (activity is None or g["ref"]["activity"] == activity)]
    def total_gain(groups, role):
        s = [g for g in groups if g["ref"]["ok"] and g[role]["ok"]]
        check(bool(s), "No working pairs")
        return saving(sum(float(g["ref"]["total_fJ"]) for g in s), sum(float(g[role]["total_fJ"]) for g in s))
    def lost(groups, role):
        return sum(g["ref"]["ok"] and not g[role]["ok"] for g in groups)
    for phase in ("explore", "return"):
        grid = select(phase, "combined")
        long = [g for g in grid if int(g["ref"]["spacing_ps"]) >= 190]
        count = sum(g["ref"]["ok"] for g in long)
        print(f"Return sweep {phase:7}     AB lost {lost(grid, 'AB')} control cases, "
              f"{lost(long, 'AB')} of {count} at 190 ps or later")
    stress = select("primary", "stress")
    print("Receiver stress          " + ", ".join(
        f"{k} {sum(g[k]['ok'] for g in stress)}/24" for k in ("ref", "A", "B", "AB")))
    scores, delta, late = [], {}, []
    for phase in ("primary", "confirm"):
        for activity in ("half", "all", "idle"):
            groups = select(phase, "bank", activity)
            check({g["ref"]["corner"] for g in groups} == {"TT50", "SS100"}, "Missing model")
            check(all(x["ok"] for g in groups for x in g.values()), "Bank failure")
            gains = [total_gain(groups, k) for k in ("A", "B", "AB")]
            print(f"{phase:7} bank {activity:4}       A {gains[0]:7.4f}% B {gains[1]:7.4f}% AB {gains[2]:7.4f}%")
            if activity == "half":
                scores.append(gains[-1])
                for g in groups:
                    delta[phase, g["ref"]["corner"]] = total_gain([g], "AB")
                    late.append(float(g["AB"]["latest_ps"]) - float(g["ref"]["latest_ps"]))
        for domain in ("cell", "path"):
            groups = select(phase, domain)
            for role in ("A", "B", "AB"):
                matches = [g for g in groups if g[role]["ok"] and g["ref"]["ok"]]
                extra = sum(any(int(g[role][k]) > int(g["ref"][k]) for k in ("extra_crossings", "incomplete"))
                            for g in matches)
                gain = f"{total_gain(matches, role):.4f}%" if matches else "unavailable"
                print(f"{phase} {domain} {role:2}          {len(matches)}/{len(groups)} matched, "
                      f"{gain} saved on matches, {extra} with more hazards")
    maxgap = max(abs(delta["primary", c] - delta["confirm", c]) for c in ("TT50", "SS100"))
    print(f"Bank numerical gap       {maxgap:.4f} percentage points, largest arrival change {max(late):.2f} ps")
    check(min(scores) < 3, "Unexpected primary result")
    print("The paired bank result falls below the 3% requirement.")


def loaded():
    from collections import defaultdict
    from itertools import product
    activity = read("activity", 6)
    stats = {(int(r["leaf"].split("_")[2]), int(r["messages"])): r for r in activity}
    check(set(stats) == set(product((3, 4, 6), (16, 163))), "Activity groups")
    for messages in (16, 163):
        tally = 0
        for leaf in (3, 4, 6):
            rec = stats[leaf, messages]
            check(int(rec["edges"]) == messages*192, "Edge count")
            tally += int(rec["unchanged_halves"])
        print(f"Activity for {messages:3} inputs  unchanged halves {tally}/{192*6*messages}")
    bins = read("activity-bins", 582)
    high = min(int(rec["high_bits"]) for rec in activity if rec["messages"] == "16")
    for name, messages in product({r["leaf"] for r in activity}, (16, 163)):
        row = {int(z["changes"]): int(z["windows"]) for z in bins
               if z["leaf"] == name and int(z["messages"]) == messages}
        check(set(row) == set(range(97)) and min(row.values()) >= 0 and sum(row.values()) == messages*45,
              "Window bins")
    intense = sum(int(z["windows"]) for z in bins if int(z["changes"]) >= high and z["messages"] == "163")
    check(high == 68 and intense == 64, "High-activity tail")
    print(f"At least {high} changes     {intense} of {163*45*3} four-edge windows in the longer check")
    data = read("loaded-windows", 324)
    roles = ("W11", "R005", "R006A", "R006AB", "R010A", "fork", "both", "wordfork", "wordboth")
    trials = defaultdict(dict)
    for row in data:
        chip = int(row["leaf"])
        level, corner, method, role = (row[k] for k in ("activity", "corner", "method", "role"))
        stats0 = stats[chip, 16]
        check(row["bit_changes"] == stats0[level + "_bits"] and row["offset"] == stats0[level + "_offset"],
              "Replay selection")
        check(row["step_ps"] == {"gear": "12", "trap": "6"}[method], "Wrong solver")
        adapter = role in ("R006AB", "R010A", "fork", "both", "wordboth")
        value = float(row["adapter_supply_fJ"])
        check((0 < value <= float(row["source_fJ"])) if adapter else abs(value) < 1e-10, "Adapter")
        row["ok"] = waveform_status(row)
        group = trials[chip, level, corner, method]
        check(role not in group, "Repeated loaded case")
        group[role] = row
    models = ("TT50", "SS100")
    methods = ("gear", "trap")
    windows = list(product((3, 4, 6), ("low", "median", "high")))
    check(set(trials) == {(i, a, c, m) for i, a in windows for c, m in product(models, methods)}, "Windows")
    check(all(set(g) == set(roles) for g in trials.values()), "Replays missing")
    print("Savings on loaded windows, by model and integration method")
    print("Variant        TT50-G    TT50-T   SS100-G   SS100-T    match   worst %   gap pp")
    for role in roles[1:]:
        rates, single = [], {}
        for c, m in product(models, methods):
            ref = candidate = 0
            for i, level in windows:
                g = trials[i, level, c, m]
                if not (g[role]["ok"] and g["W11"]["ok"]):
                    continue
                a = float(g["W11"]["total_fJ"])
                b = float(g[role]["total_fJ"])
                ref += a
                candidate += b
                single[i, level, c, m] = saving(a, b)
            rates.append(saving(ref, candidate) if ref else float("nan"))
        gap = max((abs(single[i, a, c, "gear"] - single[i, a, c, "trap"])
                   for i, a in windows for c in models if all((i, a, c, m) in single for m in methods)),
                  default=float("nan"))
        worst = min(single.values(), default=float("nan"))
        print(f"{role:10} " + "".join(f"{x:10.3f}" for x in rates)
              + f"    {len(single):2}/36 {worst:9.3f} {gap:8.3f}")
        check(len(single) < 36 or min(rates) < 3 or worst < 0 or gap > 0.5, "Unexpected transfer candidate")


if __name__ == "__main__":
    routed_results()
    final_results()
    history()
    components()
    leaf_budget()
    integration()
    loaded()
    print("Table checks passed. This verifies the arithmetic on the archived observations.")
