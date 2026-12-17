"""Write metrics_config.yaml: the presets assigned units, and every row of the NEEA basic models CSV as a unit."""

import csv
import json
import sys
import textwrap
from pathlib import Path

match_dir, inventory_path, neea_path, recheck_dir, out_yaml = map(Path, sys.argv[1:6])
inventory = {r["preset"]: r for r in csv.DictReader(open(inventory_path, encoding="utf-8"))}

SEEN = {
    "fetched": "page opened and read",
    "snippet": "seen only as a search-result summary",
    "pattern": "inferred from a sibling model",
}
STATUS, MARKET = {}, {}
for path in sorted(recheck_dir.glob("*_out.csv")):
    for r in csv.DictReader(open(path, encoding="utf-8")):
        MARKET[(r["brand"], r["model"])] = r["status"]
        if r["status"] == "possibly discontinued":
            text = f"{r['evidence'].strip()} ({SEEN.get(r['evidence_type'], r['evidence_type'])})"
            STATUS[(r["brand"], r["model"])] = text + (
                f" <{r['source_url'].strip()}>" if r["source_url"].strip() else ""
            )


def wrap(text, indent):
    return textwrap.wrap(text, 116 - len(indent), initial_indent=indent, subsequent_indent=indent)


def scalar(value):
    """Return a YAML scalar: a number as written, an empty value as null, and other text quoted."""
    if value in ("", None):
        return "null"
    try:
        float(value)
    except ValueError:
        return json.dumps(value, ensure_ascii=False)
    return value


entries, assigned = {}, {}
for r in csv.DictReader(open(match_dir / "matches.csv", encoding="utf-8")):
    if r["in_neea_csv"] == "True":
        entries.setdefault(r["preset"], []).append(r)
        assigned[(r["brand"], r["model"], r["volume_gal"])] = r

out = [
    "# Configuration for measure_metrics.py.",
    "#",
    "# Relative paths are resolved from the location of this file.",
    "#   build_dir     CMake build directory containing the hpwh executable",
    "#   output_dir    directory for results, created if needed",
    "#   tests         (optional) any of UEF, E50, E95, CCE; all by default",
    '#   draw_profile  (optional) "Very Small", "Low", "Medium", "High", or auto (default) for the first-hour rating',
    "#   models        list of JSON model files; each file stem names the results",
    '#   units         (optional) one mapping per piece of equipment; "model" names the file stem it is tested with,',
    "#                 or is null, and every field is copied to report.csv with that model's results",
    "#",
    "# The units are the rows of Projects/SOW-003_HPWH_rating_study/dt_NEEA_basic_models.csv, in order, and the",
    "# models are the HPWHsim presets assigned to them by the rules in test/models_json/hpwh_qpl_matches.md.",
    "# Unit fields:",
    "#   row                 row number in the CSV, counting the first data row as 1",
    "#   brand, model_number, storage_volume_gal, neea_tier, neea_cce, qualified_date   from the CSV",
    "#   model               the assigned preset, or null",
    "#   evidence_tier       the tier of the evidence for the assignment (below), or null",
    "#   market_status       current, possibly discontinued, or unknown from research in December 2026,",
    "#                       or not checked",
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
    "# A possibly discontinued unit has some sign, found in December 2026, that it is no longer sold, and needs",
    "# checking by hand. The comments above each assigned unit give its evidence and, where it applies, the",
    "# discontinuation evidence, how it was seen, and its source.",
    "",
    "build_dir: ../../../build",
    "output_dir: ../../../build/test/metrics",
    "tests: [UEF, E50, E95, CCE]",
    "draw_profile: auto",
    "",
    "models:",
]
for preset in [p for p in inventory if p in entries]:
    inv = inventory[preset]
    n_units = len(entries[preset])
    header = f"{preset} ({inv['kind']}; preset date {inv['date']}; {n_units} unit{'' if n_units == 1 else 's'}"
    header += f"; equipment data identical to {inv['identical_data']})" if inv["identical_data"] else ")"
    out.append(f"  # {header}")
    if inv["description"]:
        out += wrap(inv["description"], "  #   ")
    out.append(f"  - ../../../test/models_json/{preset}.json")
out += ["", "units:"]
n_rows = 0
for n_rows, r in enumerate(csv.DictReader(open(neea_path, encoding="utf-8")), start=1):
    brand, model = r["Brand"], r["Model Number"]
    match = assigned.get((brand, model, r["Storage Volume"]))
    status = STATUS.get((brand, model))
    if match:
        evidence = match["evidence"]
        if match["draw_pattern_check"] not in ("", "agrees"):
            evidence += f"; draw pattern: {match['draw_pattern_check']}"
        out += wrap(evidence, "  # ")
        if status:
            out += wrap("Possibly discontinued: " + status, "  # ")
    fields = {
        "row": n_rows,
        "brand": brand,
        "model_number": model,
        "storage_volume_gal": r["Storage Volume"],
        "neea_tier": r["Indoor Rating_Tier"],
        "neea_cce": r["Indoor Rating_CCE"],
        "qualified_date": r["Qualified_Date"][:10],
        "model": match["preset"] if match else "",
        "evidence_tier": match["tier"] if match else "",
        "market_status": MARKET.get((brand, model), "not checked"),
    }
    out.append("  - {" + ", ".join(f"{k}: {scalar(str(v))}" for k, v in fields.items()) + "}")
out_yaml.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
print(len(entries), "presets and", n_rows, "units written;", len(assigned), "units assigned")
