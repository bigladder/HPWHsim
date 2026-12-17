# Preset matching: decisions, results and remaining work

This file records why the matching rules are what they are, what they produced, and what still needs checking by hand. The rules themselves are stated in the methodology section of [`test/models_json/hpwh_qpl_matches.md`](../../../test/models_json/hpwh_qpl_matches.md). The commands to regenerate every output are in [`README.md`](README.md).

## Where things are

| File | Contents |
|---|---|
| `test/models_json/hpwh_qpl_matches.md` (and `.pdf`) | Methodology, errors found in the preset source, points to check, presets without units, and the table of units on the current lists with footnotes for possibly discontinued models |
| `scripts/python/metrics/metrics_config.yaml` | The 24 presets assigned units from the NEEA basic models file, and all 509 rows of that file as units, each with its assigned preset (or none), evidence tier and market status; `measure_metrics.py` writes these to `report.csv` with each preset's results |
| `scripts/python/qpl_matching/*.py` | The pipeline: `build_inventory.py`, `match_qpl.py`, `write_matches_md.py`, `make_metrics_yaml.py`, `md_to_html.py` |
| `scripts/python/qpl_matching/data/` | Inputs: extracted list text, the ENERGY STAR snapshot of December 16, 2026, commercial cross-references, and the possibly discontinued research |
| `out/` (written by `match_qpl.py`) | `matches.csv`, `ambiguous.csv`, `lineage_undetermined.csv`, `presets_without_units.csv`, `source_issues.csv`, `identical_data.csv` |

## Decisions and reasoning

1. **One preset per piece of equipment.** A preset is one performance map for one piece of equipment, so a unit (a residential brand, model number and volume, or a commercial brand, model and configuration) is assigned to at most one preset. The earlier matcher gave each preset its own model-number pattern, and overlapping patterns put 29 products under two presets. `match_qpl.py` stops with an error if any unit is assigned twice.
2. **The 18 described presets are the anchors.** The presets with a `description` assignment in `src/HPWHpresets.cc` pair a retail description with a recorded model number, and most with a certified reference number and ratings. They are the strongest evidence, so they form tier 1, and other presets are matched more cautiously.
3. **Ties are left unmatched.** If two presets remain equal after comparing tier and specificity, the unit gets no preset and is written to `ambiguous.csv`. This was the user's choice over picking a winner. The current run has no ties.
4. **Twelve months of date slack.** A preset may describe a unit that reached the market up to 12 months after the preset's date. This was the user's choice. It allows for data gathered from prototypes or early units before release.
5. **Only an exact market date rejects a unit.** An ENERGY STAR "date available on market" can rule a unit out. A NEEA qualified date cannot, because NEEA keeps the most recent qualification. That makes the qualified date an upper bound: it shows a unit was on the market by then, not that the unit arrived late.
6. **Tiers 1 to 3 use the claim date.** A preset matched by its recorded model number is checked against the date that model number was first committed, not the preset's first date. Many presets were created years before their model numbers were recorded in April 2025.
7. **Tier 2 uses identical ENERGY STAR records.** The plan expected ENERGY STAR to list additional model numbers for rebrands, but the dataset has no such field. A residential listing is therefore treated as the same unit only when its ENERGY STAR volume, first-hour rating, UEF, input power, recovery efficiency, heat pump type, tank height and tank diameter are all identical to a tier 1 or tier 3 unit. Commercial rebrands need manufacturer documents (`data/crossref_commercial.csv`).
8. **Placeholder presets match by lineage.** A placeholder preset, such as Rheem2020Prem50, records a model number that is not a real one. It takes only the generation of its named product line that was on the market by the preset date plus 12 months. A generation whose dates cannot settle this is left unassigned and listed for review.
9. **The draw pattern is reported, not used as a filter.** Four of the 13 described presets that record a first-hour rating simulate into a different draw pattern from their own rating. A filter on draw pattern would reject the anchors' own units.
10. **Configuration and options are part of the unit.** `_SP` presets take Single Pass and Swing Tank listings, and `_MP` presets take Multi Pass. An option preset, such as `_DR` or Nyle `_C`, takes a unit only when the listing names the option.
11. **Identical equipment data does not make presets aliases.** AOSmithHPTU50 and RheemHBDR4550, and AOSmithHPTU80 and RheemHBDR4580, differ only in their labels: the performance map, setpoint, heating logic and tank are the same, because `src/HPWHpresets.cc` builds each pair in one shared code block. A. O. Smith and Rheem are separate manufacturers, so the user decided that presets are treated as one only when a source shows their brands to be the same manufacturer's. No preset pair meets that test, so each preset is matched on its own evidence, and identical data is reported in `identical_data.csv` and under the document's points to check.
12. **BWC2020_65 is excluded.** The source labels it a preset using GE 2014 data, so it is treated like the generic presets.
13. **"Possibly discontinued", never "discontinued".** Retail and distributor pages lag behind manufacturers and conflict with each other, so every sign of discontinuation is reported as "possibly discontinued", with its evidence and source, for checking by hand.

## Results (December 16, 2026)

- **Presets:** 131 in `models.json` on try-nyle-mp: 18 described, 64 model-numbered, 26 placeholder and 23 excluded. 65 presets take units: 17 described, 39 model-numbered and 9 placeholder.
- **Units:** 787 across the residential list, the commercial list and the NEEA basic models file. 251 are assigned: 33 at tier 1, 92 at tier 2, 71 at tier 3 and 55 at tier 4. None are ambiguous. 240 assigned units are on the current lists, and 117 are in the NEEA basic models file.
- **Metrics:** `measure_metrics.py` ran on the 24 presets in `metrics_config.yaml` with the Release build, and all 24 completed.

### What each anchor takes

| Anchor | Units | Tier 1 | Tier 2 | Brands | In NEEA file |
|---|---|---|---|---|---|
| AOSmithHPTU50 | 8 | 3 | 5 | A. O. Smith, American, Lochinvar, Reliance, State | 8 |
| AOSmithHPTU66 | 7 | 3 | 4 | same five | 7 |
| AOSmithHPTU80 | 7 | 2 | 5 | same five | 7 |
| AOSmithHPTS50, 66, 80 | 7 each | 1 | 6 | same five | 7 each |
| AOSmithCAHP120 | 3 | 1 | 2 | A. O. Smith, Lochinvar, State | 0 |
| RheemPlugInShared40, 50, 65, 80 | 8 each | 2 | 6 | Rheem, Richmond, Ruud | 0 |
| LG_APHWC50, 80 | 3 each | 3 | 0 | LG | 3 each |
| BradfordWhiteAeroThermRE2H50, 65, 80 | 2 each | 2 | 0 | Bradford White | 2 each |
| AquaThermAire | 1 | 1 | 0 | Aqua ThermAire | 0 |
| Stiebel220E | 0 | | | no listed unit fits its brand and model | 0 |

### Contested families

| Family | Result | Reason |
|---|---|---|
| Rheem Professional Prestige RH375-15 and identical listings (RH400-15, XE..T10H22, Ruud RU375-15 and CD400-15, Richmond HP515 and HP5U15, Canadian CPROPH and ECEPH) | Rheem2020Prem, tier 4 | The RH375-15 generation was on the market by mid-2021, and the others have identical ENERGY STAR records |
| Rheem XE..T10H45U0 | Unassigned, listed for review | Its earliest date, 2022-12-05, is an upper bound that cannot settle eligibility |
| Rheem XE..U1 and RH375-30 | No preset | Exact ENERGY STAR dates fall after the preset date plus 12 months |
| Rheem PRO H RH310BM and identical listings (RH310UM, Ruud RU310, Friedrich FD310UM) | Rheem2020Build, tier 4 | Generation on the market by mid-2021 |
| Rheem HB series | No preset for any RheemHB or RheemHBDR preset | No HB unit is listed |
| Bradford White RE2H and RE2HP | Their own presets, 2 units each | Recorded patterns, with warranty-digit errors corrected; the -CON models fit no pattern |
| Nyle `_C` presets | No units | No listing names the cold-weather package |
| Sanco43, 83, 119 | No units | No listing names the SanCO2 model |
| SancoGS3_45HPA_US_SP | Unassigned, listed for review | Generation date unknown |
| Harvest Thermal, WaterDrop | No preset | Listings do not name the SanCO2 model, and WaterDrop packages combine several heat pumps |
| Lochinvar AHP, A. O. Smith AHPA, State SHPA | Lochinvar_AHP presets, tier 1 and 2 | Manufacturer documents show one unit |
| CAHP-120, State CSHP-120, Lochinvar CHPA-120PD | AOSmithCAHP120 | Manufacturer documents show one unit |

## Remaining manual work

- [ ] **Possibly discontinued models.** Check the 149 model numbers marked "possibly discontinued" in the document's footnotes (`data/recheck/*_out.csv`).
- [ ] **Undetermined generations.** Decide whether Rheem XE..T10H45U0 belongs to Rheem2020Prem40, 50, 65 and 80, and whether the Small Planet Supply SanCO2 swing tank belongs to SancoGS3_45HPA_US_SP (`out/lineage_undetermined.csv`).
- [ ] **ENERGY STAR market dates.** They appear to belong to the certified basic model, not to each model number: the RH400-15 carries the RH375-15's April 30, 2020 date. Confirm whether the RH400-15 and the other identical listings should stay with Rheem2020Prem.
- [ ] **Lochinvar AHP060.** The model number has described an earlier R134a unit and today's R513A Veritus unit. Confirm which one the Lochinvar_AHP presets' data describes.
- [ ] **Rebrands without evidence.** Find spec sheets or other sources for the HPTU demand-response and connected variants sold as American, Reliance and State; the A. O. Smith Canada and State carbon dioxide units; the Bradford White RE2H..-CON models; and the Aqua ThermAire CHT2021-36A, 36C and 48C. Whether Lochinvar and State commercial units are the same, without going through A. O. Smith, is also unknown.
- [ ] **Draw pattern disagreements.** Review the 26 assigned units whose ENERGY STAR draw pattern differs from the preset's.
- [ ] **Errors in the preset source.** Decide whether to fix the 9 entries in `src/HPWHpresets.cc` listed in the document (HPTU colon patterns, the HPTU80 volume, shared reference numbers, Bradford White warranty-digit patterns). The matcher corrects them only as it reads them.
- [ ] **Identical equipment data.** Decide what RheemHBDR4550 and RheemHBDR4580 should represent, since their data is a copy of the A. O. Smith presets.
- [ ] **Presets without units.** Review the 66 presets without units and their reasons (`out/presets_without_units.csv`).

## Naming future presets

A preset name should be short and stable for people to use. The evidence that ties brands and model numbers to the equipment belongs in the preset's JSON.

### What identifies the same equipment sold under different names

| Element | How it helped in this matching | Where it failed or needs care |
|---|---|---|
| **Original equipment manufacturer** (the company that builds the unit, whatever brand is on it) | This is the strongest grouping. A. O. Smith builds the American, Lochinvar, Reliance and State units. Rheem builds Ruud, Richmond and Friedrich. Lochinvar AHP, A. O. Smith AHPA and State SHPA are one machine. | The listings never say who built a unit. Proving it took spec sheets or identical ENERGY STAR records. |
| **Product platform and generation** | It separated Rheem's XE..U0 from XE..U1, RH375 from RH400, and HB from the 2020 lines. | Marketing names span generations: "Performance Platinum" covers U0 and U1. Model numbers get reused, too: the AHP060 has been two different machines. |
| **Market or certification date** | It decided which generation a placeholder preset describes. | ENERGY STAR dates seem to belong to the certified model, not to each model number. NEEA dates are only upper bounds. |
| **ENERGY STAR ratings and dimensions** (volume, first-hour rating, UEF, input power, recovery efficiency, tank height and diameter, heat pump type) | Identical values identified almost every residential rebrand (tier 2). | A redesign can keep the old certification: the RH400-15 shares the RH375-15's record. Commercial units have no comparable record. |
| **Certified reference number** | It ties a preset to one certification listing. | Each brand certifies separately, so one machine has several reference numbers. The source also has copying errors: HPTU50 and HPTU66 share a number. |
| **Refrigerant and compressor** | They told the two AHP060 machines apart (R134a versus R513A), and they separate the carbon dioxide units from the others. | They are rarely in listings, so they have to come from spec sheets. |
| **Electrical supply and element power** | 120 V plug-in versus 208/240 V, and 4.5 kW elements, separate otherwise similar tanks. | These are usually consistent within a platform. |
| **Mixing valve, and shared versus dedicated circuit** | They separate RheemPlugInShared from RheemPlugInDedicated. | These were inferred from model suffixes. |
| **Nominal volume** | Required for every residential match. | It is not enough alone, and the HPTU80 records a volume of 50 by mistake. |
| **System configuration** (single pass, multi pass, swing tank) | It ended the `_SP` versus `_MP` collisions for commercial units. | It applies to central systems only. |
| **Options that change performance** (cold-weather package) versus options that do not (demand-response or connectivity suffixes such as DR and CTA) | Only performance options deserve a separate preset. HPTU50 covers N, DR and CTA. | The listings rarely name performance options, which is why the Nyle `_C` presets took nothing. |

### Naming options

1. **Manufacturer, platform, size, generation.** Examples: `AOSmith_Voltex_HPTU_50_2016`, `Rheem_ProTerra_PlugInShared_50_2021`, `Lochinvar_AHP060_R513A_SP`. Readable and stable, and the year or refrigerant separates reused model numbers. It needs a rule for naming the platform, because marketing names drift.
2. **Manufacturer and certified basic model.** Example: `AOSmith_HPTU-50_206428769`. Traceable to an official record. It ties the name to one brand's listing, though other brands' listings of the same machine carry different numbers, and it breaks if the unit is recertified.
3. **Performance signature, with no brand.** Example: `HPWH_50gal_UEF3.45_FHR66_240V_2016`. Neutral, and it makes identical equipment obvious. It is long, the name changes if a unit is re-rated, and two manufacturers could in principle collide.
4. **An opaque identifier, with identity in the JSON** (recommended in combination with option 1). Use an option 1 name for people. Store the identity in structured `product_information` fields:
   - the actual manufacturer, platform and generation
   - refrigerant and electrical supply
   - volume and tank dimensions
   - configuration and performance options
   - a list of (brand, model pattern, certified reference number, source) entries for every listing the preset covers, each with its source

   The current schema allows only one manufacturer and one model number, so this needs a schema change. With these fields, matching becomes a lookup rather than inference, and aliases are explicit and carry a source.

### Habits to avoid

- **Placeholder model numbers** such as `2020Prem50` or `HBDR4550`. They forced the lineage-by-date rule (tier 4) and left generations undetermined.
- **Naming a preset after one brand** when the manufacturer builds for several brands. That made the A. O. Smith family look like separate equipment until the ENERGY STAR records were compared.
- **Copying a code block with only new labels.** That created RheemHBDR4550 and RheemHBDR4580, which have the same data as the A. O. Smith presets under a different manufacturer's name.
- **Putting interface-only options in the name.** Demand-response and connectivity variants are listings under one preset, not separate presets, unless their performance differs.
