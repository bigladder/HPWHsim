# HPWHsim presets matched to the NEEA qualified products lists

This document assigns listed heat pump water heaters to the presets in `models.json`. A preset is one performance map for one piece of equipment, so each listed unit is assigned to at most one preset. Many units have no preset. The units come from two lists published by the Northwest Energy Efficiency Alliance (NEEA) under the Advanced Water Heating Specification, version 8.1, and from NEEA's basic models file used for the rating study:

- **Residential list:** BPA Residential HPWH Qualified Products List, updated 8/17/26 (<https://www.bpa.gov/-/media/Aep/energy-efficiency/document-library/hpwh-qualified-products-list-print.pdf>).
- **Commercial list:** Commercial/Multifamily HPWH Systems Qualified Products List, updated 09/22/2026 (`commercial-HPWH-qualified-products-list.pdf`).
- **NEEA basic models:** `dt_NEEA_basic_models.csv` from the SOW-003 rating study, which also includes model numbers qualified under earlier versions of the specification.

## Methodology

1. **Extracting the lists.** The text of each PDF was extracted with `pdftotext -raw`. The residential list became 635 rows of brand, model number, storage volume, tier, efficiency, configuration and qualified date. Rows that appeared twice in the PDF were removed. The commercial list's entries wrap across several lines, so each entry was reassembled into a single row, giving 147 system rows. Each commercial row has a company, an identifier, a configuration, a market delivery method, and a tier and system coefficient of performance (COP) for each of the four climate zones: hot, mild, cold and very cold. The commercial list gives no dates.
2. **Cleaning commercial identifiers.** Many commercial identifiers end in a footnote number that is not part of the model number. For example, `AHP0601` is `AHP060` with footnote 1, and `CAHP-1207` is `CAHP-120` with footnote 7. These markers were removed. Model numbers split across lines in the PDF were joined, so `RMHPHDA068VD0 00` became `RMHPHDA068VD000`.
3. **Units.** A residential unit is a brand, model number and storage volume. A commercial unit is a brand, identifier and system configuration, so a heat pump listed as both a swing-tank system and a multi-pass system is two units. Each residential unit was looked up in the ENERGY STAR certified water heater dataset (<https://data.energystar.gov/resource/pbpq-swnu.json>, downloaded December 16, 2026). An asterisk in a listed model number matches any one character, and spaces and hyphens are ignored. ENERGY STAR gives each match its market date, draw pattern, ratings and tank dimensions.
4. **Market dates.** A unit's market date is the earliest ENERGY STAR "date available on market" among its matches. Without one, it is the earliest NEEA qualified date. That date is only an upper bound, because NEEA keeps the most recent qualification. An upper bound can show that a unit was on the market by some date, but not that it arrived later.
5. **Preset inventory.** For each preset, `build_inventory.py` records:
   - **Preset date:** the first commit, in any branch, that adds a line naming the preset. Presets renamed in June 2025 use the first date of their old name: Sanden40, Sanden80, Sanden120, Sanden_GS3_45HPA_US_SP, GE2012, GE2014 and GE2014STDMode.
   - **Claim date:** the first commit that adds the model number recorded in the preset's `product_information`.
   - **Identical equipment data:** presets whose data is identical once labels are removed. RheemHBDR4550 is identical to AOSmithHPTU50, and RheemHBDR4580 to AOSmithHPTU80, including the performance map, setpoint, heating logic and tank. These are reported, but each preset is matched on its own evidence. Presets would be treated as one only if a source showed their brands to be the same manufacturer's, and none does.
   - **Evidence class:**
     - **described:** the 18 presets with a `description` assignment in `src/HPWHpresets.cc`, which also record a model number, and most a certified reference number and ratings.
     - **model-numbered:** a real model number, recorded in the source or contained in the preset name, but no description.
     - **placeholder:** a model number that is not a real one, such as `2020Prem50`, `HBDR4550`, `2014-50` or `PlugInDedicated50`.
     - **excluded:** test tanks, generic and tier presets, scalable presets, StorageTank, and BWC2020_65, which the source labels "PRESET USING GE2014 DATA".
6. **Evidence tiers.** Each preset proposes units, and each proposal carries a tier:
   - **Tier 1:** a described preset's brand and model number, read from the recorded pattern. Corrections to the recorded patterns are listed under "Errors in the preset source".
   - **Tier 2:** another listing of a tier 1 or tier 3 unit. The evidence is one of these:
     - identical ENERGY STAR ratings and dimensions (volume, first-hour rating, uniform energy factor, input power, recovery efficiency, tank height and tank diameter)
     - a commercial listing that names the unit it is built around, such as "Steffes Origin with Nyle C90A"
     - manufacturer documents showing the same unit under another brand. Chains of these are followed, so A. O. Smith AHPA, which Lochinvar documents as its AHP, also brings in State SHPA, which A. O. Smith's documents show to be its AHPA.
   - **Tier 3:** a model-numbered preset's brand and model number.
   - **Tier 4:** a placeholder preset's product line. Each line is divided into generations. Only the newest generation known to be on the market by the preset date plus 12 months is used. Other listings with identical ENERGY STAR ratings and dimensions to a tier 4 unit also take tier 4.
7. **Filters.** Every proposal must pass these:
   - **Volume:** the residential storage volume equals the preset's.
   - **Configuration:** presets ending in `_SP` take single-pass and swing-tank systems; presets ending in `_MP` take multi-pass systems.
   - **Option:** a preset for an option, such as demand response (`_DR`) or the Nyle cold-weather package (`_C`), takes only listings that name the option. The base preset takes the others.
   - **Date:** a unit whose ENERGY STAR market date is more than 12 months after the preset's claim date (tiers 1 to 3) or preset date (tier 4) is rejected. Upper-bound dates do not reject.
8. **Resolution.** Each unit keeps its strongest tier. Within that tier, the preset that fixes more attributes (volume, configuration, option) wins. A remaining tie would leave the unit unassigned and listed as ambiguous; none occurred. The matcher stops with an error if any unit is assigned twice.
9. **Draw pattern check.** Where ENERGY STAR gives a draw pattern, the table's evidence notes any disagreement with the preset's draw pattern. The preset's draw pattern comes from its recorded first-hour rating, or from simulation where none is recorded. Disagreement is reported rather than used to reject, because 4 of the 13 described presets with a recorded first-hour rating simulate into a different draw pattern from their own rating.
