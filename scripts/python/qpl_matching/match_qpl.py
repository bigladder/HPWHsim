"""Assign each listed heat pump water heater unit to at most one HPWHsim preset.

Inputs: preset_inventory.csv (from build_inventory.py), the residential and commercial qualified products lists,
the NEEA basic models CSV, the ENERGY STAR water heater dataset and the commercial cross-reference results.
A unit is (brand, model, volume) for residential listings and (brand, model, configuration) for commercial ones.
Candidates come from four evidence tiers; each unit keeps the strongest tier, then the most specific preset, and
a remaining tie leaves the unit unmatched and lists it in ambiguous.csv.
"""

import csv
import re
import sys
from datetime import date, timedelta
from pathlib import Path

inventory_path, res_path, neea_path, com_path, estar_path, crossref_path, out_dir = sys.argv[1:8]
out_dir = Path(out_dir)
SLACK = timedelta(days=365)
LINEAGE_TIER = 4
MAX_LISTED_REJECTIONS = 4
DRAW_BINS = ((18, "Very Small"), (51, "Low"), (75, "Medium"))  # first-hour rating upper bounds, in gallons

inventory = {r["preset"]: r for r in csv.DictReader(open(inventory_path, encoding="utf-8"))}


def brand_key(brand):
    return re.sub(r"[^a-z]", "", brand.lower())


def to_date(text):
    return date.fromisoformat(text[:10]) if text else None


def us_date(text):
    m, d, y = text.split("/")
    return date(2000 + int(y), int(m), int(d))


# ---------------------------------------------------------------- units
units = {}


def unit(key, **fields):
    return units.setdefault(key, {"brand": key[1], "model": key[2], "lists": set(), "qualified": [], **fields})


for r in csv.DictReader(open(res_path, encoding="utf-8")):
    m = re.search(r"(\d+/\d+/\d+)\s+[\d.]+$", r["rest"])
    u = unit(("res", r["brand"], r["model"], r["volume"]), list="residential", volume=r["volume"], config="")
    u["lists"].add("current")
    u["rating"] = " ".join(r["rest"].split()[:2])
    if m:
        u["qualified"].append(us_date(m.group(1)))
for r in csv.DictReader(open(neea_path, encoding="utf-8")):
    u = unit(
        ("res", r["Brand"], r["Model Number"], r["Storage Volume"]),
        list="residential",
        volume=r["Storage Volume"],
        config="",
    )
    u["lists"].add("neea")
    u.setdefault("rating", f"{r['Indoor Rating_Tier']} {r['Indoor Rating_CCE']}")
    if r["Qualified_Date"]:
        u["qualified"].append(to_date(r["Qualified_Date"]))

COMPANIES = [
    "A. O. Smith",
    "A.O. Smith Canada",
    "A.O. Smith",
    "Carbon Zero Buildings",
    "CHC",
    "Colmac WaterHeat",
    "Galletti",
    "HTEC",
    "Laars Heating Systems Company",
    "Lochinvar, LLC",
    "Mitsubishi Electric Trane US",
    "Nyle Water Heating Systems, Inc.",
    "Rheem",
    "Small Planet Supply WaterDrop",
    "State",
    "Steffes",
    "Teal",
    "Watts Water Technologies - Lync by Watts",
]
CONFIGS = ["Multi Pass Return to Primary", "Single Pass Return to Primary", "Swing Tank", "Integrated Unit"]
FOOTNOTE_1 = re.compile(
    r"(AHPA?\d{3}|SHP\d{3}|CxA-\d\d|CxV-5|R454b|Medusa|XXXX|Heat2O|C\d+A|E360|Pyroclast"
    r"|HPHD-\S+|Aegis \d{3}|System)1$"
)
FOOTNOTE_7 = re.compile(r"(CAHP-120|CSHP-120|CHPA-120PD)7$")
for r in csv.DictReader(open(com_path, encoding="utf-8")):
    text = r["text"]
    config = next(c for c in CONFIGS if f" {c} " in f" {text} ")
    head, delivery = text.split(f" {config}", 1)
    brand = next(c for c in COMPANIES if head.startswith(c + " ") or head.startswith(c))
    ident = head[len(brand) :].strip()
    if brand in ("CHC", "Steffes", "Teal"):  # "<brand> [<product>] with <partner product>"
        ident = f"{brand} {ident}"
    ident = re.sub(r"- (\w)", r"-\1", ident).replace("VD0 00", "VD000").replace("Pre- Packaged", "Pre-Packaged")
    ident = re.sub(r"-119- 12$", "-119-12", ident)
    ident = FOOTNOTE_7.sub(r"\1", FOOTNOTE_1.sub(r"\1", ident))
    z = r["ratings"].split()
    zones = ", ".join(
        f"{name} tier {z[i]} ({z[i + 1]})" for name, i in (("hot", 0), ("mild", 2), ("cold", 4), ("very cold", 6))
    )
    u = unit(("com", brand, ident, config), list="commercial", volume="", config=f"{config}; {delivery.strip()}")
    u["lists"].add("current")
    u["rating"] = zones

# ---------------------------------------------------------------- ENERGY STAR enrichment
estar = [r for r in csv.DictReader(open(estar_path, encoding="utf-8")) if r["fuel"] == "Electric"]
SIGNATURE = (
    "storage_volume_gallons",
    "first_hour_rating_gallons",
    "uniform_energy_factor_uef",
    "electric_input_kw",
    "tank_height_inches",
    "tank_diameter_inches",
    "recovery_efficiency",
    "heat_pump_type",
)
by_brand = {}
for r in estar:
    by_brand.setdefault(brand_key(r["brand_name"]), []).append(r)


def estar_rows(brand, model):
    """Return ENERGY STAR rows for a listed model; '*' in the listed model matches any one character."""
    pattern = re.compile(re.escape(re.sub(r"[ -]", "", model.upper())).replace(r"\*", "."))
    key = brand_key(brand)
    rows = []
    for k, rs in by_brand.items():
        if k.startswith(key) or key.startswith(k):
            rows += [r for r in rs if pattern.fullmatch(re.sub(r"[ -]", "", r["model_number"].upper()))]
    return rows


def signature(r):
    values = tuple(r.get(k, "") for k in SIGNATURE)
    return values if all(values) else None


DRAW = {"Very Small-Usage": "Very Small", "Low-Usage": "Low", "Medium-Usage": "Medium", "High-Usage": "High"}
for u in units.values():
    rows = estar_rows(u["brand"], u["model"]) if u["list"] == "residential" else []
    u["estar"] = rows
    u["signatures"] = {s for s in map(signature, rows) if s}
    u["draw"] = sorted({DRAW.get(r.get("draw_pattern"), "") for r in rows} - {""})
    es_dates = [to_date(r["date_available_on_market"]) for r in rows if r.get("date_available_on_market")]
    u["market_exact"] = False
    if es_dates:
        u["market_date"], u["market_source"] = min(es_dates), "ENERGY STAR date available on market"
        u["market_exact"] = True
    elif u["qualified"]:
        u["market_date"], u["market_source"] = min(u["qualified"]), "earliest NEEA qualified date (upper bound)"
    else:
        u["market_date"], u["market_source"] = None, "unknown"

# ---------------------------------------------------------------- preset specifications
SP = r"^(Single Pass|Swing Tank)"
MP = r"^Multi Pass"
SOURCE_ISSUES = [
    (
        "AOSmithHPTU66",
        "Model pattern `HPTU-66(?:N:DR:CTA) 1..` uses colons where bars are meant; read as N, DR or CTA.",
    ),
    ("AOSmithHPTU66", "Description names HPTU-60N for the 66 gal preset."),
    ("AOSmithHPTU80", "Model pattern `HPTU-80(?:N:CTA) 1..` uses colons where bars are meant; read as N or CTA."),
    ("AOSmithHPTU80", "`rating10CFR430.nominal_tank_volume` is 50 for the 80 gal preset; 80 is used."),
    ("AOSmithHPTU50", "Certified reference number pattern `2064287(?:69|86|87)` shares 206428786 with AOSmithHPTU66."),
    ("AOSmithHPTS66", "Certified reference number 208531171 is also recorded for AOSmithHPTS80."),
    (
        "BradfordWhiteAeroThermRE2H50",
        "Model pattern `RE2H50S.-.....` allows one warranty digit, so it excludes "
        "RE2H50S10-1NCTT; read as RE2H50S, any number of digits, then a hyphen and five characters.",
    ),
    (
        "BradfordWhiteAeroThermRE2H65",
        "Model pattern `RE2H65T..-.....` requires two warranty digits, so it excludes "
        "RE2H65T6; read as RE2H65T, any number of digits, then a hyphen and five characters.",
    ),
    (
        "BradfordWhiteAeroThermRE2H80",
        "Model pattern `RE2H80T.-.....` allows one warranty digit, so it excludes "
        "RE2H80T10-1NCTT; read as RE2H80T, any number of digits, then a hyphen and five characters.",
    ),
]

# preset -> brand regex, model regex (on the listed model, '*' allowed where the listing uses wildcards),
# volume, configuration regex, and evidence note.  Primary-brand matches are tier 1 (described) or tier 3.
W = r"[\w*]"
SPECS = {}


def spec(preset, brand, model, volume=None, config=None, note=""):
    SPECS[preset] = {"brand": brand, "model": model, "volume": volume, "config": config, "note": note}


for v, suffix, words in (
    ("50", "(N|DR|CTA)", "N, DR or CTA"),
    ("66", "(N|DR|CTA)", "N, DR or CTA"),
    ("80", "(N|CTA)", "N or CTA"),
):
    spec(
        f"AOSmithHPTU{v}",
        r"^A\. O\. Smith$",
        rf"^HPTU-{v}{suffix} [1*]{W}{W}$",
        v,
        note=f"recorded model pattern HPTU-{v} with suffix {words}, series 1..",
    )
spec("AOSmithHPTU80_DR", r"^A\. O\. Smith$", rf"^HPTU-80DR [1*]{W}{W}$", "80", note="recorded HPTU-80DR 1..")
for v in ("40", "50", "66", "80"):
    spec(f"AOSmithHPTS{v}", r"^A\. O\. Smith$", rf"^HPTS-{v} [2*]{W}{W}$", v, note=f"recorded HPTS-{v} 2..")
spec("AOSmithCAHP120", r"^A\. O\. Smith$", r"^CAHP-120$", None, note="recorded CAHP-120")
for v in ("40", "50", "65", "80"):
    spec(f"RheemPlugInShared{v}", r"^Rheem$", rf"^XE{v}T10HMS?00U0$", v, note=f"recorded XE{v}T10HMS?00U0")
spec("Stiebel220E", r"^Stiebel", r"^(Accelera )?220 ?E$", "58", note="recorded 220 E, 58 gal")
spec("AquaThermAire", r"^(Aqua ThermAire|Villara)$", r"^CHT2021-48A$", None, note="recorded CHT2021-48A")
for v, letter in (("50", "S"), ("65", "T"), ("80", "T")):
    spec(
        f"BradfordWhiteAeroThermRE2H{v}",
        r"^Bradford White$",
        rf"^RE2H{v}{letter}[\d*]+-{W}{{5}}$",
        v,
        note=f"recorded RE2H{v}{letter}.-..... (warranty digits corrected)",
    )
    spec(
        f"BradfordWhiteAeroThermRE2HP{v}",
        r"^Bradford White$",
        rf"^RE2HP{v}[\d*]{{1,2}}-1NCTT$",
        v,
        note=f"recorded RE2HP{v}..-1NCTT",
    )
spec("LG_APHWC50", r"^LG$", rf"^APHWC501{W}$", "58", note="recorded APHWC501.")
spec("LG_APHWC80", r"^LG$", rf"^APHWC801{W}$", "80", note="recorded APHWC801.")
spec("AOSmithPHPT60", r"^A\. O\. Smith$", r"^PHPT-60", "60", note="recorded PHPT-60")
spec("AOSmithPHPT80", r"^A\. O\. Smith$", r"^PHPT-80", "80", note="recorded PHPT-80")
for co2 in ("2", "3"):
    spec(f"AOSmith_CAHP{co2}CO6_SP", r"^A\. ?O\. Smith$", rf"^CAHP{co2}CO-6$", None, SP, "model number in name")
for size in ("10", "15", "20", "25", "30"):
    for sfx, cfg in (("SP", SP), ("MP", MP)):
        spec(f"ColmacCxA_{size}_{sfx}", r"^Colmac", rf"^CxA-{size}( |$)", None, cfg, "model number in name")
for sfx, cfg in (("SP", SP), ("MP", MP)):
    spec(f"ColmacCxV_5_{sfx}", r"^Colmac", r"^CxV-5( |$)", None, cfg, "model number in name")
for size in ("060", "140", "200", "280", "350"):
    for sfx, cfg in (("SP", SP), ("MP", MP)):
        spec(f"Lochinvar_AHP{size}_{sfx}", r"^Lochinvar", rf"^AHP{size}$", None, cfg, "model number in name")
spec("Laars_ECHV0325_SP", r"^Laars", r"^ECHV0325", None, SP, "model number in name")
spec(
    "Mitsubishi_QAHV_N136TAU_HPB_SP",
    r"^Mitsubishi",
    r"^Heat2O$",
    None,
    SP,
    "Heat2O is Mitsubishi's product name for the QAHV-N136TAU-HPB",
)
for size in ("25", "60", "90", "125", "185", "250"):
    for variant in ("", "_C"):
        for sfx, cfg in (("SP", SP), ("MP", MP)):
            spec(
                f"NyleC{size}A{variant}_{sfx}",
                r"^Nyle",
                rf"^C{size}A{'-C' if variant else ''}$",
                None,
                cfg,
                "model number in name" + ("; cold-weather package option" if variant else ""),
            )
spec("Nyle_e360_SP", r"^Nyle", r"^E360$", None, SP, "model number in name")
spec("Nyle_e180_SP", r"^Nyle", r"^E180$", None, SP, "model number in name")
spec("Nyle_e180_MP", r"^Nyle", r"^E180$", None, MP, "model number in name")
spec("RheemHPHD60", r"^Rheem$", r"^HPHD-60", None, None, "model number in name")
spec("RheemHPHD135", r"^Rheem$", r"^HPHD-135", None, None, "model number in name")
for size in ("068", "120"):
    for sfx, cfg in (("SP", SP), ("MP", MP)):
        spec(f"Rheem_RMHPHDA{size}VD_{sfx}", r"^Rheem$", rf"^RMHPHDA{size}VD", None, cfg, "model number in name")
spec("Watts_Aegis_500A_HPL_90_70_HIT", r"^Watts", r"^Aegis 500$", None, SP, "model number in name")
spec("IceAirccHPWH275D", r"^Ice ?Air", r"HPWH275D", None, None, "model number in name")
spec("IceAirccHPWH550D", r"^Ice ?Air", r"HPWH550D", None, None, "model number in name")

# Commercial listings that name the unit they are built around: (brand regex, model regex) -> preset family.
NAMED = [
    (r"^CHC$", r"Lochinvar AHP(\d{3})$", "Lochinvar_AHP{0}_"),
    (r"^Steffes$", r"Nyle C(\d+)A$", "NyleC{0}A_"),
    (r"^Steffes$", r"Nyle E(360)$", "Nyle_e{0}_"),
    (r"^Teal$", r"Heat2(O)$", "Mitsubishi_QAHV_N136TAU_HPB_"),
]

# Tier 4 lineage for presets without a real model number: product lines named by the preset, each a list of
# generations (name, brand regex, model regex).  Only the newest generation on the market by the preset date plus
# the slack is eligible.
LINEAGE = {}
for v in ("40", "50", "65", "80"):
    LINEAGE[f"Rheem2020Prem{v}"] = (
        v,
        [
            [
                ("XE..T10H(S)45U0", r"^Rheem$", r"^XE\d\dT10HS?45U0$"),
                ("XE..T10H(S)45U1", r"^Rheem$", r"^XE\d\dT10HS?45U1$"),
            ],
            [("PROPH RH375", r"^Rheem$", r"^PROPH\d\d T2 RH375"), ("PROPH RH400", r"^Rheem$", r"^PROPH\d\d T2 RH400")],
        ],
        "Rheem premium lines: Performance Platinum XE..H45 and Professional Prestige PROPH",
    )
    LINEAGE[f"Rheem2020Build{v}"] = (
        v,
        [
            [
                ("PRO H RH310BM", r"^Rheem$", r"^PRO H\d\d T2 RH310BM"),
                ("PROUH RH350BM", r"^Rheem$", r"^PROUH\d\d T2 RH350BM"),
            ],
        ],
        "Rheem builder line: Professional Classic RH310BM / RH350BM",
    )
for v in ("40", "50"):
    LINEAGE[f"RheemPlugInDedicated{v}"] = (
        v,
        [
            [("XE..T10H15U0 / HD00U0", r"^Rheem$", r"^XE\d\dT10H(15|D00)U0$")],
            [("PROPH T0 RH120", r"^Rheem$", r"^PROPH\d\d T0 RH120$")],
        ],
        "Rheem 120 V dedicated-circuit plug-in lines without a mixing valve",
    )
for p in (
    "RheemHB50",
    "RheemHBDR2250",
    "RheemHBDR2265",
    "RheemHBDR2280",
    "RheemHBDR4550",
    "RheemHBDR4565",
    "RheemHBDR4580",
):
    LINEAGE[p] = (re.search(r"(\d\d)$", p).group(1), [[("HB series", r"^Rheem$", r"^HB")]], "Rheem 2013 HB series")
for p in ("GE2012_50", "GE2014_50", "GE2014_80", "GE2014STDMode_50", "GE2014STDMode_80", "GE2014_80DR"):
    LINEAGE[p] = (re.search(r"_(\d\d)", p).group(1), [[("GeoSpring", r"^GE", r"^GEH\d\d")]], "GE GeoSpring")
for v in ("43", "83", "119"):
    LINEAGE[f"Sanco{v}"] = (
        v,
        [[("SanCO2 residential system", r"^(Sanden|SANCO2|SanCO2)", r".")]],
        "SanCO2 residential split system with this tank size",
    )
LINEAGE["SancoGS3_45HPA_US_SP"] = (
    None,
    [[("SanCO2 swing-tank system", r"^Small Planet Supply", r"^Small Planet Supply SanCO2$")]],
    "SanCO2 GS3 heat pump in a swing-tank system",
)
OPTION = {"AOSmithHPTU80_DR": "DR", "GE2014_80DR": "DR"}
OPTION.update({p: "-C" for p in SPECS if re.match(r"NyleC\d+A_C_", p)})
BASE_OPTION = {"AOSmithHPTU80": "DR", "GE2014_80": "DR"}

# ---------------------------------------------------------------- commercial cross-references
crossref = []
if Path(crossref_path).exists():
    crossref = [r for r in csv.DictReader(open(crossref_path, encoding="utf-8")) if r["same_unit"] == "yes"]

# ---------------------------------------------------------------- candidates
skipped = {}  # preset -> candidate units rejected by the option or date filter, with the reason


def preset_date(preset, claim=False):
    inv = inventory[preset]
    return to_date((claim and inv["claim_date"]) or inv["date"])


def volume_ok(u, volume):
    return volume is None or u["list"] == "commercial" or u["volume"] == volume


def config_ok(u, config):
    return config is None or u["list"] == "residential" or bool(re.search(config, u["config"]))


def option_ok(preset, u):
    if preset in OPTION:
        return OPTION[preset] in u["model"]
    return BASE_OPTION.get(preset, "\0") not in u["model"]


candidates = {}  # unit key -> list of (tier, -specificity, preset, evidence)


def add(key, tier, preset, evidence):
    s = SPECS.get(preset, {})
    specificity = sum(s.get(k) is not None for k in ("volume", "config")) + (preset in OPTION)
    if preset in LINEAGE:
        specificity += LINEAGE[preset][0] is not None
    candidates.setdefault(key, []).append((tier, -specificity, preset, evidence))


def check(preset, u, volume, config, claim, why):
    """Return whether a unit passes the volume, configuration, option and date filters for a preset."""
    if not volume_ok(u, volume) or not config_ok(u, config):
        return False
    reasons = []
    if not option_ok(preset, u):
        reasons.append("listing does not name the preset's option" if preset in OPTION else "listing names an option")
    limit = preset_date(preset, claim)
    if u["market_exact"] and limit and u["market_date"] > limit + SLACK:
        reasons.append(f"ENERGY STAR market date {u['market_date']} is more than 12 months after {limit}")
    if reasons:
        skipped.setdefault(preset, []).append(f"{u['brand']} {u['model']}: {'; '.join(reasons)} ({why})")
        return False
    return True


# Tiers 1 and 3: the preset's own brand and model pattern.
primary = {}
for preset, s in SPECS.items():
    inv = inventory.get(preset)
    if not inv or inv["kind"] == "excluded":
        continue
    tier = 1 if inv["kind"] == "described" else 3
    for key, u in units.items():
        if re.search(s["brand"], u["brand"]) and re.search(s["model"], u["model"]):
            if check(preset, u, s["volume"], s["config"], True, "own model pattern"):
                add(key, tier, preset, s["note"])
                primary.setdefault(preset, []).append(key)

# Tier 2: other listings of the same unit.
for preset, keys in primary.items():
    s = SPECS[preset]
    sigs = set().union(*(units[k]["signatures"] for k in keys))
    names = ", ".join(sorted({f"{units[k]['brand']} {units[k]['model']}" for k in keys if units[k]["signatures"]}))
    for key, u in units.items():
        if key in keys or not (u["signatures"] & sigs):
            continue
        if check(preset, u, s["volume"], s["config"], True, "identical ENERGY STAR ratings"):
            add(key, 2, preset, f"identical ENERGY STAR ratings and dimensions to {names}")
for key, u in units.items():
    for b_re, m_re, family in NAMED:
        m = re.search(m_re, u["model"]) if re.search(b_re, u["brand"]) else None
        if not m:
            continue
        for preset, s in SPECS.items():
            if (
                preset.startswith(family.format(m.group(1)))
                and preset in inventory
                and config_ok(u, s["config"])
                and option_ok(preset, u)
            ):
                add(key, 2, preset, "the listing names the unit it is built around")


def model_key(model):
    """Return a model number reduced to letters and digits, reading the list's State SHP as State's SHPA."""
    key = re.sub(r"[^A-Z0-9]", "", model.split(" (")[0].upper())
    return re.sub(r"^SHP(?=\d)", "SHPA", key)


def unit_of(brand, model):
    return [
        k
        for k, u in units.items()
        if u["list"] == "commercial"
        and model_key(u["model"]) == model_key(model)
        and brand_key(u["brand"])[:5] == brand_key(brand)[:5]
    ]


changed = True
while changed:  # follow chains of documented equivalences, such as Lochinvar = A. O. Smith = State
    changed = False
    for x in crossref:
        for base, other in (
            ((x["base_brand"], x["base_model"]), (x["other_brand"], x["other_model"])),
            ((x["other_brand"], x["other_model"]), (x["base_brand"], x["base_model"])),
        ):
            for bkey in unit_of(*base):
                for tier, _, preset, _ in list(candidates.get(bkey, [])):
                    if tier == LINEAGE_TIER:
                        continue
                    for okey in unit_of(*other):
                        u = units[okey]
                        if not config_ok(u, SPECS[preset]["config"]) or any(
                            c[2] == preset for c in candidates.get(okey, [])
                        ):
                            continue
                        if units[bkey]["config"].split(";")[0] != u["config"].split(";")[0]:
                            continue
                        add(
                            okey,
                            2,
                            preset,
                            f"manufacturer documents show {other[0]} {other[1]} is the same unit as "
                            f"{base[0]} {base[1]}: {x['evidence']} <{x['source_url']}>",
                        )
                        changed = True

# Tier 4: lineage for placeholder presets.  A generation is eligible when any member is known to have been on the
# market by the limit (an exact or upper-bound date no later than it), ineligible when every member has an exact
# date after it, and undetermined otherwise.
generation_log, undetermined = {}, []
for preset, (volume, lines, line_note) in LINEAGE.items():
    if preset not in inventory or inventory[preset]["kind"] == "excluded":
        continue
    limit = preset_date(preset) + SLACK
    chosen = []
    for line in lines:
        dated = []
        for name, b_re, m_re in line:
            members = [k for k, u in units.items() if re.search(b_re, u["brand"]) and re.search(m_re, u["model"])]
            dates = [units[k]["market_date"] for k in members if units[k]["market_date"]]
            first = min(dates) if dates else None
            if not members:
                status = "no listed units"
            elif first and first <= limit:
                status = "eligible"
            elif members and all(units[k]["market_exact"] for k in members):
                status = "after the limit"
            else:
                status = "undetermined"
            dated.append((first, name, members, status))
            generation_log.setdefault(preset, []).append(f"{name}: first date {first or 'unknown'}, {status}")
        eligible = [d for d in dated if d[3] == "eligible"]
        newest = max(eligible, key=lambda d: d[0]) if eligible else None
        if newest:
            chosen.append(newest)
        for d in dated:
            if d[3] == "undetermined" and d[2] and (newest is None or newest[0] < (d[0] or date.max)):
                undetermined.append((preset, d[1], d[0], len(d[2])))
    for first, name, members, _ in chosen:
        for key in members:
            u = units[key]
            if check(preset, u, volume, None, False, f"lineage generation {name}"):
                add(
                    key,
                    4,
                    preset,
                    f"lineage: {line_note}; generation {name} (first date {first}) is the newest "
                    f"on the market by the preset date {preset_date(preset)} plus 12 months",
                )

# Tier 4 also covers other listings with ENERGY STAR ratings and dimensions identical to a lineage unit.
for preset in LINEAGE:
    keys = [k for k, cs in candidates.items() if any(c[0] == LINEAGE_TIER and c[2] == preset for c in cs)]
    sigs = set().union(set(), *(units[k]["signatures"] for k in keys))
    names = ", ".join(sorted({f"{units[k]['brand']} {units[k]['model']}" for k in keys if units[k]["signatures"]}))
    for key, u in units.items():
        if key in keys or not (u["signatures"] & sigs):
            continue
        if check(preset, u, LINEAGE[preset][0], None, False, "identical ENERGY STAR ratings to a lineage unit"):
            add(key, 4, preset, f"lineage, through identical ENERGY STAR ratings and dimensions to {names}")

# ---------------------------------------------------------------- resolution
assigned, ambiguous = {}, []
for key, cands in candidates.items():
    best = {}
    for tier, spec_rank, preset, evidence in cands:
        if preset not in best or (tier, spec_rank) < best[preset][:2]:
            best[preset] = (tier, spec_rank, evidence)
    top = min(v[:2] for v in best.values())
    winners = [g for g, v in best.items() if v[:2] == top]
    if len(winners) == 1:
        assigned[key] = (winners[0], top[0], best[winners[0]][2])
    else:
        ambiguous.append((key, sorted(winners), top[0]))
assert len(assigned) == len(set(assigned)), "a unit was assigned more than once"

# ---------------------------------------------------------------- outputs
out_dir.mkdir(parents=True, exist_ok=True)
FIELDS = [
    "preset",
    "identical_data",
    "tier",
    "evidence_class",
    "evidence",
    "list",
    "on_current_list",
    "in_neea_csv",
    "brand",
    "model",
    "volume_gal",
    "configuration",
    "rating",
    "market_date",
    "market_source",
    "preset_date",
    "claim_date",
    "draw_pattern_check",
]


def draw_check(preset, u):
    """Compare a unit's ENERGY STAR draw pattern with the preset's recorded or simulated first-hour rating bin."""
    inv = inventory[preset]
    if inv["first_hour_rating"]:
        fhr = float(inv["first_hour_rating"])
        bin_ = next((name for limit, name in DRAW_BINS if fhr < limit), "High")
        source = "recorded first-hour rating"
    else:
        bin_, source = inv["simulated_draw_profile"], "simulated"
    if not u["draw"] or not bin_:
        return ""
    return "agrees" if bin_ in u["draw"] else f"listed {'/'.join(u['draw'])}, preset {bin_} ({source})"


rows = []
for key, (preset, tier, evidence) in assigned.items():
    u, inv = units[key], inventory[preset]
    rows.append(
        {
            "preset": preset,
            "identical_data": inv["identical_data"],
            "tier": tier,
            "evidence_class": inv["kind"],
            "evidence": evidence,
            "list": u["list"],
            "on_current_list": "current" in u["lists"],
            "in_neea_csv": "neea" in u["lists"],
            "brand": u["brand"],
            "model": u["model"],
            "volume_gal": u["volume"],
            "configuration": u["config"],
            "rating": u.get("rating", ""),
            "market_date": u["market_date"] or "",
            "market_source": u["market_source"],
            "preset_date": inv["date"],
            "claim_date": inv["claim_date"],
            "draw_pattern_check": draw_check(preset, u),
        }
    )
order = list(inventory)
rows.sort(key=lambda r: (order.index(r["preset"]), r["brand"], r["model"], r["configuration"]))
with open(out_dir / "matches.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, FIELDS)
    w.writeheader()
    w.writerows(rows)

with open(out_dir / "ambiguous.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["brand", "model", "volume_gal", "configuration", "tier", "candidate_presets"])
    for key, winners, tier in ambiguous:
        u = units[key]
        w.writerow([u["brand"], u["model"], u["volume"], u["config"], tier, " ".join(winners)])

matched_presets = {r["preset"] for r in rows}
candidate_presets = {c[2] for cs in candidates.values() for c in cs}
unit_counts = {}
for r in rows:
    unit_counts[r["preset"]] = unit_counts.get(r["preset"], 0) + 1
with open(out_dir / "identical_data.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["preset", "manufacturer", "evidence_class", "preset_date", "units", "identical_to"])
    for p, inv in inventory.items():
        if inv["identical_data"]:
            w.writerow([p, inv["manufacturer"], inv["kind"], inv["date"], unit_counts.get(p, 0), inv["identical_data"]])
with open(out_dir / "presets_without_units.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["preset", "evidence_class", "preset_date", "reason"])
    for p, inv in inventory.items():
        if p in matched_presets:
            continue
        if inv["kind"] == "excluded":
            reason = "generic, test or scalable preset"
        elif p in OPTION and p not in candidate_presets:
            reason = f"no listed unit names the preset's option ({OPTION[p]} suffix)"
        elif p in candidate_presets:
            reason = "every candidate unit went to a stronger or more specific preset, or is ambiguous"
        elif p in skipped:
            shown = skipped[p][:MAX_LISTED_REJECTIONS]
            reason = "candidates rejected: " + " | ".join(shown) + (" | ..." if len(skipped[p]) > len(shown) else "")
        elif p in generation_log:
            log = "; ".join(generation_log[p])
            if "eligible" in [e.rsplit(", ", 1)[1] for e in generation_log[p]]:
                reason = f"no listed unit of this size in the eligible generation ({log})"
            else:
                reason = (
                    f"no generation of the named line has listed units on the market by the preset date plus "
                    f"12 months ({log})"
                )
        else:
            reason = "no listed unit fits the preset's brand and model"
        w.writerow([p, inv["kind"], inv["date"], reason])

with open(out_dir / "lineage_undetermined.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["preset", "generation", "first_date_upper_bound", "listed_units"])
    w.writerows(undetermined)

with open(out_dir / "source_issues.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["preset", "issue"])
    w.writerows(SOURCE_ISSUES)

counts = {t: sum(r["tier"] == t for r in rows) for t in (1, 2, 3, 4)}
print(
    f"{len(units)} units; {len(rows)} assigned {counts}; {len(ambiguous)} ambiguous; "
    f"{len(matched_presets)} presets with units"
)
