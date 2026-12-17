"""Write metrics_config.yaml with one commented entry per preset assigned units from the NEEA basic models CSV."""

import csv
import sys
import textwrap
from pathlib import Path

match_dir, inventory_path, recheck_dir, out_yaml = map(Path, sys.argv[1:5])
inventory = {r["preset"]: r for r in csv.DictReader(open(inventory_path, encoding="utf-8"))}

SEEN = {
    "fetched": "page opened and read",
    "snippet": "seen only as a search-result summary",
    "pattern": "inferred from a sibling model",
}
STATUS = {}
for path in sorted(recheck_dir.glob("*_out.csv")):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if r["status"] == "possibly discontinued":
            text = f"{r['evidence'].strip()} ({SEEN.get(r['evidence_type'], r['evidence_type'])})"
            STATUS[(r["brand"], r["model"])] = text + (
                f" <{r['source_url'].strip()}>" if r["source_url"].strip() else ""
            )


def wrap(text, indent):
    return textwrap.wrap(text, 116 - len(indent), initial_indent=indent, subsequent_indent=indent)


entries = {}
for r in csv.DictReader(open(match_dir / "matches.csv", encoding="utf-8")):
    if r["in_neea_csv"] == "True":
        entries.setdefault(r["preset"], []).append(r)

out = [
    "# Configuration for measure_metrics.py.",
    "#",
    "# Relative paths are resolved from the location of this file.",
    "#   build_dir     CMake build directory containing the hpwh executable",
    "#   output_dir    directory for results, created if needed",
    "#   tests         (optional) any of UEF, E50, E95, CCE; all by default",
    '#   draw_profile  (optional) "Very Small", "Low", "Medium", "High", or auto (default) for the first-hour rating',
    "#   models        list of JSON model files; each file stem names the results",
    "#",
    "# The models are the HPWHsim presets assigned units from",
    "# Projects/SOW-003_HPWH_rating_study/dt_NEEA_basic_models.csv by the rules in",
    "# test/models_json/hpwh_qpl_matches.md.",
    "# Each unit (brand, model number, volume) is assigned to at most one preset. Evidence classes of presets:",
    "#   described       the source gives a description and model number (and often a certified reference number)",
    "#   model-numbered  the source or preset name gives a real model number",
    "#   placeholder     the recorded model number is not a real one; units come from the product line by date",
    "# Tiers of each unit's evidence:",
    "#   1  fits a described preset's recorded model number",
    "#   2  another listing of a tier 1 or 3 unit, shown by identical ENERGY STAR ratings and dimensions or by",
    "#      manufacturer documents",
    "#   3  fits a model-numbered preset's model number",
    "#   4  the generation of the preset's product line on the market by the preset date plus 12 months, or a listing",
    "#      with ENERGY STAR ratings and dimensions identical to such a unit",
    "# [possibly discontinued] marks a unit with some sign, found in December 2026, that it is no longer sold;",
    "# each needs checking by hand. The lines below each tag give the evidence, how it was seen, and its source.",
    "",
    "build_dir: ../../../build",
    "output_dir: ../../../build/test/metrics",
    "tests: [UEF, E50, E95, CCE]",
    "draw_profile: auto",
    "",
    "models:",
]
for preset in [p for p in inventory if p in entries]:
    inv, rows = inventory[preset], entries[preset]
    header = f"{preset} ({inv['kind']}; preset date {inv['date']}"
    header += f"; equipment data identical to {inv['identical_data']})" if inv["identical_data"] else ")"
    out.append(f"  # {header}")
    if inv["description"]:
        out += wrap(inv["description"], "  #   ")
    out.append(f"  #   Units ({len(rows)}):")
    for r in rows:
        status = STATUS.get((r["brand"], r["model"]))
        out.append(
            f"  #     {r['brand']} {r['model']}  [tier {r['tier']}]" + ("  [possibly discontinued]" if status else "")
        )
        evidence = r["evidence"]
        if r["draw_pattern_check"] not in ("", "agrees"):
            evidence += f"; draw pattern: {r['draw_pattern_check']}"
        out += wrap(evidence, "  #         ")
        if status:
            out += wrap("Possibly discontinued: " + status, "  #         ")
    out.append(f"  - ../../../test/models_json/{preset}.json")
    out.append("")
out_yaml.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
print(len(entries), "presets written")
