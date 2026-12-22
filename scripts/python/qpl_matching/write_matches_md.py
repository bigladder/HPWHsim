"""Write hpwh_qpl_matches.md from the matcher's outputs, the methodology text and the possibly-discontinued research."""

import csv
import sys
from pathlib import Path

match_dir, header_path, step_path, recheck_dir, out_path = map(Path, sys.argv[1:6])


def read(name):
    return list(csv.DictReader(open(match_dir / name, encoding="utf-8")))


SEEN = {
    "fetched": "page opened and read",
    "snippet": "seen only as a search-result summary",
    "pattern": "inferred from a sibling model",
}
STATUS, FOOTNOTES, order = {}, {}, []
for path in sorted(recheck_dir.glob("*_out.csv")):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["status"] == "possibly discontinued":
            seen = SEEN.get(r["evidence_type"], r["evidence_type"])
            text = f"**Possibly discontinued.** {r['evidence'].strip()} ({seen})"
            if r["source_url"].strip():
                text += f" <{r['source_url'].strip()}>"
            STATUS[(r["brand"], r["model"])] = text
            FOOTNOTES.setdefault(text, f"pd{len(FOOTNOTES) + 1}")


def mark(brand, model):
    """Return a footnote reference for a model flagged as possibly discontinued, or an empty string."""
    text = STATUS.get((brand, model))
    if text is None:
        return ""
    key = FOOTNOTES[text]
    if key not in order:
        order.append(key)
    return f"[^{key}]"


def cell(text):
    return text.replace("*", "\\*")


out = [header_path.read_text(encoding="utf-8").rstrip(), "", step_path.read_text(encoding="utf-8").rstrip(), ""]

out += [
    "## Errors in the preset source",
    "",
    "These entries in `src/HPWHpresets.cc` were read as corrected below. Fixing the source is a separate change.",
    "",
]
out += [f"- **{r['preset']}:** {r['issue']}" for r in read("source_issues.csv")]

matches = read("matches.csv")
undetermined = read("lineage_undetermined.csv")
draw = {}
for r in matches:
    if r["draw_pattern_check"] not in ("", "agrees"):
        draw.setdefault(r["preset"], set()).add(r["draw_pattern_check"])
out += [
    "",
    "## Points to check",
    "",
    "- **Generations whose dates could not settle eligibility.** These generations have no date that places "
    "them on the market by the preset date plus 12 months, and not every unit has an exact later date, so "
    "they were left unassigned:",
]
out += [
    f"  - {r['preset']}: {cell(r['generation'])}, earliest date {r['first_date_upper_bound'] or 'unknown'} "
    f"({r['listed_units']} listed unit{'' if r['listed_units'] == '1' else 's'})"
    for r in undetermined
]
out += [
    "- **ENERGY STAR market dates appear to belong to the certified model, not to each model number.** The Rheem "
    "PROPH RH400-15 has the same ENERGY STAR ratings, dimensions and market date (April 30, 2020) as the RH375-15, "
    "although the RH400 line is the 2024 top-connection redesign. Units with identical ENERGY STAR records were "
    "treated as one unit, which brings the RH400-15, the Performance Platinum XE..T10H22 models, and Ruud and "
    "Richmond equivalents under Rheem2020Prem.",
    "- **Lochinvar AHP060 has described two machines.** An earlier Lochinvar spec sheet (988335AHP060-01) describes "
    "an R134a unit with a different cabinet and airflow from today's R513A Veritus AHP060. The Lochinvar_AHP presets "
    "were added in November 2026, but which unit their data describes should be confirmed.",
    "- **Rebrands without evidence.** These kept no preset because no source ties them to the preset's own unit:",
    "  - the demand-response (DR) and connected (CTA) variants of HPTU sold as American, Reliance and State, which "
    "have no ENERGY STAR record",
    "  - the A. O. Smith Canada and State carbon dioxide units (CAHP2CO-6C, CSHP2CO-6 and the 3CO versions), which "
    "ENERGY STAR lists under the same name, EMERGE-xc, but for which no spec sheet was found to compare",
    "  - the Bradford White RE2H...-CON models, which the recorded patterns exclude",
    "  - the Aqua ThermAire CHT2021-36A, 36C and 48C, which differ from the recorded CHT2021-48A",
    "- **SanCO2 systems.** No Sanco preset takes the Harvest Thermal or Small Planet Supply WaterDrop systems. Those "
    "listings do not name the SanCO2 model, the WaterDrop packages combine several heat pumps, and the Sanco "
    "presets' data predates the Harvest Thermal products.",
]
identical = read("identical_data.csv")
if identical:
    out.append(
        "- **Presets with identical equipment data.** These presets differ only in their labels: the same "
        "performance map, setpoint, heating logic and tank. Each is matched on its own evidence, because no source "
        "shows that the brands are the same manufacturer's:"
    )
    out += [
        f"  - {r['preset']} ({r['manufacturer']}, {r['evidence_class']}, {r['units']} "
        f"unit{'' if r['units'] == '1' else 's'}): identical to {r['identical_to']}"
        for r in identical
    ]
if draw:
    out.append("- **Draw pattern disagreements.** ENERGY STAR's draw pattern differs from the preset's for:")
    out += [f"  - {p}: {'; '.join(sorted(v))}" for p, v in sorted(draw.items())]

without = read("presets_without_units.csv")
excluded = [r["preset"] for r in without if r["evidence_class"] == "excluded"]
out += [
    "",
    "## Presets without units",
    "",
    f"Generic, test and scalable presets are excluded: {', '.join(excluded)}.",
    "",
    "| Preset | Evidence class | Preset date | Reason |",
    "|---|---|---|---|",
]
out += [
    f"| {r['preset']} | {r['evidence_class']} | {r['preset_date']} | {cell(r['reason'])} |"
    for r in without
    if r["evidence_class"] != "excluded"
]

out += [
    "",
    "## Table",
    "",
    "Units on the current residential and commercial lists. Residential rows give the storage volume in gallons; "
    "commercial rows give the system configuration. Footnotes mark possibly discontinued models.",
    "",
    "| Preset | Tier | Brand | Model numbers | Volume / configuration | Evidence |",
    "|---|---|---|---|---|---|",
]
groups = {}
for r in matches:
    if r["on_current_list"] != "True":
        continue
    preset = r["preset"]
    evidence = r["evidence"]
    if r["draw_pattern_check"] not in ("", "agrees"):
        evidence += f"; draw pattern: {r['draw_pattern_check']}"
    g = groups.setdefault((preset, r["tier"], r["brand"], evidence), {"models": [], "detail": []})
    item = cell(r["model"]) + mark(r["brand"], r["model"])
    if item not in g["models"]:
        g["models"].append(item)
    detail = r["volume_gal"] if r["list"] == "residential" else r["configuration"].split(";")[0]
    if detail not in g["detail"]:
        g["detail"].append(detail)
for (preset, tier, brand, evidence), g in groups.items():
    out.append(
        f"| {preset} | {tier} | {brand} | {'<br>'.join(g['models'])} | {'<br>'.join(g['detail'])} | {cell(evidence)} |"
    )

texts = {key: text for text, key in FOOTNOTES.items()}
out.append("")
out += [f"[^{key}]: {texts[key]}\n" for key in order]
out_path.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
print(len(groups), "table rows;", len(order), "footnotes")
