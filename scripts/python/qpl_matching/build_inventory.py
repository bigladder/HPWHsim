"""Write preset_inventory.csv: dates, identical equipment data, recorded product data and evidence class per preset."""

import csv
import hashlib
import json
import re
import subprocess
import sys

repo, ref, summary_path, out_path = sys.argv[1:5]


def git_show(path):
    return subprocess.run(
        ["git", "-C", repo, "show", f"{ref}:{path}"], capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout


names = json.loads(git_show("test/models_json/models.json"))
source = git_show("src/HPWHpresets.cc")

# Old names of presets renamed without a change of data.
RENAMED = {
    "Sanco43": "Sanden40",
    "Sanco83": "Sanden80",
    "Sanco119": "Sanden120",
    "SancoGS3_45HPA_US_SP": "Sanden_GS3_45HPA_US_SP",
    "GE2012_50": "GE2012",
    "GE2014_50": "GE2014",
    "GE2014STDMode_50": "GE2014STDMode",
}

# Preset name -> description text, from each `description = {...}` and the nearest preceding preset name.
descriptions = {}
for m in re.finditer(r"description = \{\s*((?:\"[^\"]*\"\s*)+)\}", source):
    preset = re.findall(r"MODELS::(\w+)", source[: m.start()])[-1]
    descriptions[preset] = "".join(re.findall(r"\"([^\"]*)\"", m.group(1)))

# Each preset's recorded model number; the first commit adding it dates the product claim.
claims = {}
for preset in names:
    doc = json.loads(git_show(f"test/models_json/{preset}.json"))
    system = doc.get("integrated_system") or doc.get("central_system") or {}
    model = system.get("description", {}).get("product_information", {}).get("model_number", "")
    if model:
        claims[preset] = model


def first_dates(texts):
    """Return the date of the first commit, in any branch, that adds a line containing each text."""
    pattern = re.compile("|".join(map(re.escape, sorted(texts, key=len, reverse=True))))
    found = {}
    log = subprocess.Popen(
        [
            "git",
            "-C",
            repo,
            "log",
            "--all",
            "--reverse",
            "--date=short",
            "--format=COMMIT%x09%ad",
            "-p",
            "-U0",
            "--no-renames",
            "--",
            ".",
            ":(exclude)*.csv",
            ":(exclude)*.txt",
            ":(exclude)*.yaml",
        ],
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    day = ""
    for line in log.stdout:
        if line.startswith("COMMIT\t"):
            day = line.split("\t")[1].strip()
        elif line.startswith("+") and not line.startswith("+++"):
            for m in pattern.finditer(line):
                found[m.group(0)] = min(found.get(m.group(0), day), day)
    log.wait()
    for text in texts:  # a shorter text inside a longer one shares the longer one's matches
        for other, day in list(found.items()):
            if text in other and (text not in found or day < found[text]):
                found[text] = day
    return found


first = first_dates(set(names) | set(claims.values()) | set(RENAMED.values()))
dates = {name: first.get(name, "") for name in names}
for name, old in RENAMED.items():
    dates[name] = min(d for d in (dates[name], first.get(old, "")) if d)
claim_dates = {claim: first.get(claim, "") for claim in set(claims.values())}
summary = {r["model"]: r for r in csv.DictReader(open(summary_path, encoding="utf-8"))}

LABELS = {"metadata", "description", "product_information", "rating_10_cfr_430", "id", "name"}


def strip(obj):
    """Return a copy of a preset document without labels, for comparing equipment data."""
    if isinstance(obj, dict):
        return {k: strip(v) for k, v in obj.items() if k not in LABELS}
    if isinstance(obj, list):
        return [strip(v) for v in obj]
    if isinstance(obj, float):
        return round(obj, 9)
    return obj


EXCLUDED = re.compile(
    r"^(restank|basicIntegrated|AWHS|Generic|UEF2generic|StorageTank|TamScalable|Scalable_MP"
    r"|BWC2020_65)"
)
PLACEHOLDER = re.compile(r"^(Rheem2020(Prem|Build)|RheemHB|RheemPlugInDedicated|GE20|Sanco(43|83|119)$)")

rows, groups = [], {}
for preset, number in names.items():
    doc = json.loads(git_show(f"test/models_json/{preset}.json"))
    system = doc.get("integrated_system") or doc.get("central_system") or {}
    desc = system.get("description", {})
    info, rating = desc.get("product_information", {}), desc.get("rating_10_cfr_430", {})
    digest = hashlib.sha1(json.dumps(strip(doc), sort_keys=True).encode()).hexdigest()[:10]
    groups.setdefault(digest, []).append(preset)
    if EXCLUDED.match(preset):
        kind = "excluded"
    elif preset in descriptions:
        kind = "described"
    elif PLACEHOLDER.match(preset):
        kind = "placeholder"
    else:
        kind = "model-numbered"
    rows.append(
        {
            "preset": preset,
            "number": number,
            "kind": kind,
            "date": dates.get(preset, ""),
            "renamed_from": RENAMED.get(preset, ""),
            "description": descriptions.get(preset, ""),
            "manufacturer": info.get("manufacturer", ""),
            "model_pattern": info.get("model_number", ""),
            "claim": claims.get(preset, ""),
            "claim_date": claim_dates.get(claims.get(preset), ""),
            "reference_number": rating.get("certified_reference_number", ""),
            "volume_gal": rating.get("nominal_tank_volume", ""),
            "first_hour_rating": rating.get("first_hour_rating", ""),
            "uef": rating.get("uniform_energy_factor", ""),
            "simulated_draw_profile": summary.get(preset, {}).get("draw_profile", ""),
            "simulated_uef": summary.get(preset, {}).get("UEF", ""),
            "digest": digest,
        }
    )

for r in rows:
    r["identical_data"] = " ".join(p for p in groups[r["digest"]] if p != r["preset"])
with open(out_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(
    len(rows),
    "presets;",
    sum(r["kind"] == "described" for r in rows),
    "described;",
    sum(bool(r["identical_data"]) for r in rows),
    "with equipment data identical to another preset",
)
