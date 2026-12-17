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

10. **Possibly discontinued models.** In December 2026, every model number in the table was checked against the manufacturer's product pages and spec sheets, and against distributor and retailer listings. Being on a qualified products list was not treated as evidence that a model is still sold, because the lists keep qualifications going back to 2017. A model number carries a **possibly discontinued** footnote when any source showed a sign that it is no longer sold: a page marked discontinued, a manufacturer page that no longer exists, a distributor naming a replacement, or absence from the manufacturer's current documents. Each one needs checking by hand. Each footnote states the evidence, gives the source, and says how the source was seen:
   - **page opened and read:** the page or document was opened and read directly.
   - **seen only as a search-result summary:** the site refused automated access, so only a search engine's summary of the page was seen. Ferguson, SupplyHouse, Home Depot and Lowe's all refused automated access.
   - **inferred from a sibling model:** no page was found for the model itself, and the evidence comes from the closest model that was checked, which the footnote names.

   Model numbers without a footnote were either found to be current or their status could not be determined. Points to keep in mind when checking by hand:
   - **Manufacturer pages lag behind distributors.** Rheem's own site still has live pages for most Professional Prestige RH375 models, which the distributor Pace Supply marks discontinued. A model shown as current only because of a manufacturer page deserves a second look.
   - **Wildcard model numbers.** Rows such as HPTS-50 2\*\* and HPTU-50N \*\*\* cover several series. Only the newest series (210 for HPTS, 130 for HPTU) is current, and the older ones are marked "Series Discontinued". These rows carry no footnote, because one of the series they cover is current.
   - **Conflicting evidence.** The Ruud PROUH T0 RU120-M plug-in models have replacements linked at Pace Supply but still appear in Ruud's May 2026 spec sheet. The Lochinvar AHP060 and AHP350 appear on both a "Series Discontinued" page and the current Veritus page.
   - **Status not determined.** No manufacturer or retailer page was found for:
     - the Canadian Rheem ECEPH, ECE H and CXE models, the Ruud PROUH T2 CD400 models and the Richmond 10CE models, which appear only in ENERGY STAR and utility listings
     - the A. O. Smith and State carbon dioxide units (CAHP and CSHP), which ENERGY STAR lists with a market date of April 1, 2026
     - the LG APHWC501D and APHWC801D, the Harvest Thermal PD2B pods, and the "CHC with Lochinvar" systems

## Errors in the preset source

These entries in `src/HPWHpresets.cc` were read as corrected below. Fixing the source is a separate change.

- **AOSmithHPTU66:** Model pattern `HPTU-66(?:N:DR:CTA) 1..` uses colons where bars are meant; read as N, DR or CTA.
- **AOSmithHPTU66:** Description names HPTU-60N for the 66 gal preset.
- **AOSmithHPTU80:** Model pattern `HPTU-80(?:N:CTA) 1..` uses colons where bars are meant; read as N or CTA.
- **AOSmithHPTU80:** `rating10CFR430.nominal_tank_volume` is 50 for the 80 gal preset; 80 is used.
- **AOSmithHPTU50:** Certified reference number pattern `2064287(?:69|86|87)` shares 206428786 with AOSmithHPTU66.
- **AOSmithHPTS66:** Certified reference number 208531171 is also recorded for AOSmithHPTS80.
- **BradfordWhiteAeroThermRE2H50:** Model pattern `RE2H50S.-.....` allows one warranty digit, so it excludes RE2H50S10-1NCTT; read as RE2H50S, any number of digits, then a hyphen and five characters.
- **BradfordWhiteAeroThermRE2H65:** Model pattern `RE2H65T..-.....` requires two warranty digits, so it excludes RE2H65T6; read as RE2H65T, any number of digits, then a hyphen and five characters.
- **BradfordWhiteAeroThermRE2H80:** Model pattern `RE2H80T.-.....` allows one warranty digit, so it excludes RE2H80T10-1NCTT; read as RE2H80T, any number of digits, then a hyphen and five characters.

## Points to check

- **Generations whose dates could not settle eligibility.** These generations have no date that places them on the market by the preset date plus 12 months, and not every unit has an exact later date, so they were left unassigned:
  - Rheem2020Prem40: XE..T10H(S)45U0, earliest date 2022-12-05 (8 listed units)
  - Rheem2020Prem50: XE..T10H(S)45U0, earliest date 2022-12-05 (8 listed units)
  - Rheem2020Prem65: XE..T10H(S)45U0, earliest date 2022-12-05 (8 listed units)
  - Rheem2020Prem80: XE..T10H(S)45U0, earliest date 2022-12-05 (8 listed units)
  - SancoGS3_45HPA_US_SP: SanCO2 swing-tank system, earliest date unknown (1 listed unit)
- **ENERGY STAR market dates appear to belong to the certified model, not to each model number.** The Rheem PROPH RH400-15 has the same ENERGY STAR ratings, dimensions and market date (April 30, 2020) as the RH375-15, although the RH400 line is the 2024 top-connection redesign. Units with identical ENERGY STAR records were treated as one unit, which brings the RH400-15, the Performance Platinum XE..T10H22 models, and Ruud and Richmond equivalents under Rheem2020Prem.
- **Lochinvar AHP060 has described two machines.** An earlier Lochinvar spec sheet (988335AHP060-01) describes an R134a unit with a different cabinet and airflow from today's R513A Veritus AHP060. The Lochinvar_AHP presets were added in November 2026, but which unit their data describes should be confirmed.
- **Rebrands without evidence.** These kept no preset because no source ties them to the preset's own unit:
  - the demand-response (DR) and connected (CTA) variants of HPTU sold as American, Reliance and State, which have no ENERGY STAR record
  - the A. O. Smith Canada and State carbon dioxide units (CAHP2CO-6C, CSHP2CO-6 and the 3CO versions), which ENERGY STAR lists under the same name, EMERGE-xc, but for which no spec sheet was found to compare
  - the Bradford White RE2H...-CON models, which the recorded patterns exclude
  - the Aqua ThermAire CHT2021-36A, 36C and 48C, which differ from the recorded CHT2021-48A
- **SanCO2 systems.** No Sanco preset takes the Harvest Thermal or Small Planet Supply WaterDrop systems. Those listings do not name the SanCO2 model, the WaterDrop packages combine several heat pumps, and the Sanco presets' data predates the Harvest Thermal products.
- **Presets with identical equipment data.** These presets differ only in their labels: the same performance map, setpoint, heating logic and tank. Each is matched on its own evidence, because no source shows that the brands are the same manufacturer's:
  - AOSmithHPTU50 (A. O. Smith, described, 8 units): identical to RheemHBDR4550
  - AOSmithHPTU80 (A. O. Smith, described, 7 units): identical to RheemHBDR4580
  - RheemHBDR4550 (Rheem, placeholder, 0 units): identical to AOSmithHPTU50
  - RheemHBDR4580 (Rheem, placeholder, 0 units): identical to AOSmithHPTU80
- **Draw pattern disagreements.** ENERGY STAR's draw pattern differs from the preset's for:
  - Rheem2020Build40: listed Medium, preset Low (simulated)
  - Rheem2020Build50: listed Medium, preset Low (simulated)
  - Rheem2020Build65: listed High, preset Medium (simulated)
  - Rheem2020Prem50: listed Medium, preset Low (simulated)
  - RheemPlugInDedicated50: listed Medium, preset Low (simulated)

## Presets without units

Generic, test and scalable presets are excluded: restankNoUA, restankHugeUA, restankRealistic, basicIntegrated, AWHSTier3Generic40, AWHSTier3Generic50, AWHSTier3Generic65, AWHSTier3Generic80, AWHSTier4Generic40, AWHSTier4Generic50, AWHSTier4Generic65, AWHSTier4Generic80, BWC2020_65, Generic1, Generic2, Generic3, GenericUEF217, UEF2generic, StorageTank, TamScalable_SP, TamScalable_SP_2X, TamScalable_SP_Half, Scalable_MP.

| Preset | Evidence class | Preset date | Reason |
|---|---|---|---|
| AOSmithHPTS40 | model-numbered | 2024-10-25 | no listed unit fits the preset's brand and model |
| AOSmithPHPT60 | model-numbered | 2016-03-03 | no listed unit fits the preset's brand and model |
| AOSmithPHPT80 | model-numbered | 2016-03-03 | no listed unit fits the preset's brand and model |
| GE2012_50 | placeholder | 2016-03-03 | no generation of the named line has listed units on the market by the preset date plus 12 months (GeoSpring: first date unknown, no listed units) |
| GE2014STDMode_50 | placeholder | 2016-03-02 | no generation of the named line has listed units on the market by the preset date plus 12 months (GeoSpring: first date unknown, no listed units) |
| GE2014STDMode_80 | placeholder | 2016-04-12 | no generation of the named line has listed units on the market by the preset date plus 12 months (GeoSpring: first date unknown, no listed units) |
| GE2014_50 | placeholder | 2016-01-20 | no generation of the named line has listed units on the market by the preset date plus 12 months (GeoSpring: first date unknown, no listed units) |
| GE2014_80 | placeholder | 2016-04-12 | no generation of the named line has listed units on the market by the preset date plus 12 months (GeoSpring: first date unknown, no listed units) |
| GE2014_80DR | placeholder | 2017-03-31 | no listed unit names the preset's option (DR suffix) |
| RheemHB50 | placeholder | 2016-03-01 | no generation of the named line has listed units on the market by the preset date plus 12 months (HB series: first date unknown, no listed units) |
| RheemHBDR2250 | placeholder | 2017-11-30 | no generation of the named line has listed units on the market by the preset date plus 12 months (HB series: first date unknown, no listed units) |
| RheemHBDR2265 | placeholder | 2017-11-30 | no generation of the named line has listed units on the market by the preset date plus 12 months (HB series: first date unknown, no listed units) |
| RheemHBDR2280 | placeholder | 2017-11-30 | no generation of the named line has listed units on the market by the preset date plus 12 months (HB series: first date unknown, no listed units) |
| RheemHBDR4550 | placeholder | 2017-11-30 | no generation of the named line has listed units on the market by the preset date plus 12 months (HB series: first date unknown, no listed units) |
| RheemHBDR4565 | placeholder | 2017-11-30 | no generation of the named line has listed units on the market by the preset date plus 12 months (HB series: first date unknown, no listed units) |
| RheemHBDR4580 | placeholder | 2017-11-30 | no generation of the named line has listed units on the market by the preset date plus 12 months (HB series: first date unknown, no listed units) |
| RheemPlugInDedicated40 | placeholder | 2022-09-22 | no listed unit of this size in the eligible generation (XE..T10H15U0 / HD00U0: first date 2022-07-15, eligible; PROPH T0 RH120: first date 2022-07-15, eligible) |
| Stiebel220E | described | 2016-03-04 | no listed unit fits the preset's brand and model |
| Sanco43 | placeholder | 2016-02-10 | no generation of the named line has listed units on the market by the preset date plus 12 months (SanCO2 residential system: first date unknown, no listed units) |
| Sanco83 | placeholder | 2015-12-03 | no generation of the named line has listed units on the market by the preset date plus 12 months (SanCO2 residential system: first date unknown, no listed units) |
| SancoGS3_45HPA_US_SP | model-numbered | 2020-04-23 | no generation of the named line has listed units on the market by the preset date plus 12 months (SanCO2 swing-tank system: first date unknown, undetermined) |
| Sanco119 | placeholder | 2020-10-22 | no generation of the named line has listed units on the market by the preset date plus 12 months (SanCO2 residential system: first date unknown, no listed units) |
| NyleC25A_SP | model-numbered | 2020-04-23 | no listed unit fits the preset's brand and model |
| NyleC60A_SP | model-numbered | 2020-04-23 | no listed unit fits the preset's brand and model |
| NyleC125A_SP | model-numbered | 2020-04-23 | no listed unit fits the preset's brand and model |
| NyleC60A_C_SP | model-numbered | 2020-06-16 | no listed unit names the preset's option (-C suffix) |
| NyleC90A_C_SP | model-numbered | 2020-06-16 | no listed unit names the preset's option (-C suffix) |
| NyleC125A_C_SP | model-numbered | 2020-06-16 | no listed unit names the preset's option (-C suffix) |
| NyleC185A_C_SP | model-numbered | 2020-06-16 | no listed unit names the preset's option (-C suffix) |
| NyleC250A_C_SP | model-numbered | 2020-06-16 | no listed unit names the preset's option (-C suffix) |
| NyleC60A_MP | model-numbered | 2020-04-23 | no listed unit fits the preset's brand and model |
| NyleC125A_MP | model-numbered | 2020-04-23 | no listed unit fits the preset's brand and model |
| NyleC185A_MP | model-numbered | 2020-04-23 | no listed unit fits the preset's brand and model |
| NyleC250A_MP | model-numbered | 2020-04-23 | no listed unit fits the preset's brand and model |
| NyleC60A_C_MP | model-numbered | 2022-01-27 | no listed unit names the preset's option (-C suffix) |
| NyleC90A_C_MP | model-numbered | 2022-01-27 | no listed unit names the preset's option (-C suffix) |
| NyleC125A_C_MP | model-numbered | 2022-01-27 | no listed unit names the preset's option (-C suffix) |
| NyleC185A_C_MP | model-numbered | 2022-01-27 | no listed unit names the preset's option (-C suffix) |
| NyleC250A_C_MP | model-numbered | 2022-01-27 | no listed unit names the preset's option (-C suffix) |
| Nyle_e180_SP | model-numbered | 2026-06-29 | no listed unit fits the preset's brand and model |
| IceAirccHPWH275D | model-numbered | 2026-02-12 | no listed unit fits the preset's brand and model |
| IceAirccHPWH550D | model-numbered | 2026-02-12 | no listed unit fits the preset's brand and model |
| Nyle_e180_MP | model-numbered | 2026-12-08 | no listed unit fits the preset's brand and model |

## Table

Units on the current residential and commercial lists. Residential rows give the storage volume in gallons; commercial rows give the system configuration. Footnotes mark possibly discontinued models.

| Preset | Tier | Brand | Model numbers | Volume / configuration | Evidence |
|---|---|---|---|---|---|
| AOSmithCAHP120 | 1 | A. O. Smith | CAHP-120 | Integrated Unit | recorded CAHP-120 |
| AOSmithCAHP120 | 2 | Lochinvar, LLC | CHPA-120PD | Integrated Unit | manufacturer documents show Lochinvar CHPA-120PD (CHPA120PD) is the same unit as A. O. Smith CAHP-120: The Lochinvar brochure (CHPA-02) lists 119 gal, COP 4.3, R134a, 6,000 W elements, 194 gal first-hour delivery, 620 lb shipping weight, 28" diameter, and an Efficiency/Hybrid/Electric recovery table (41,669/82,615/40,946 BTU/h; 169...46 GPH etc.) identical to the A. O. Smith spec sheet, with dimensions matching to rounding (69-1/2" vs 69-11/16" height); ENERGY STAR lists both as 'CHP Series' certified 2019-02-21. <https://assets.lochinvar.com/damroot/Original/10017/LOC_CHPA_BR.pdf ; https://assets.hotwater.com/damroot/Original/10003/AOSZE55000.pdf ; https://data.energystar.gov/resource/xmq6-bm79.json> |
| AOSmithCAHP120 | 2 | State | CSHP-120 | Integrated Unit | manufacturer documents show State CSHP-120 (CSHP-120-DHPT) is the same unit as A. O. Smith CAHP-120: The A. O. Smith spec sheet (AOSZE55000) and State spec sheet (SCZSS00119) contain the same numbers throughout (119 gal, COP 4.3, two 6 kW elements, 194 gal first-hour delivery, 3.3 lb R134a, 12.21 kW heat pump output, identical recovery tables and dimensions, 498/620 lb weights), differing only in brand phone and document numbers; ENERGY STAR lists both as 'CHP Series' certified 2019-02-21. <https://assets.hotwater.com/damroot/Original/10003/AOSZE55000.pdf ; https://assets.statewaterheaters.com/damroot/Original/10003/SCZSS00119.pdf ; https://data.energystar.gov/resource/xmq6-bm79.json> |
| AOSmithHPTS50 | 2 | A. O. Smith | HPS10-50H45DV 2\*\*<br>HPSN10-50H45DV 2\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-50 2\*\* |
| AOSmithHPTS50 | 1 | A. O. Smith | HPTS-50 2\*\* | 50 | recorded HPTS-50 2.. |
| AOSmithHPTS50 | 2 | American | HPS10250H045DV 2\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-50 2\*\* |
| AOSmithHPTS50 | 2 | Lochinvar | HPSA050KD 2\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-50 2\*\* |
| AOSmithHPTS50 | 2 | Reliance | 10-50-DHPTS 2\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-50 2\*\* |
| AOSmithHPTS50 | 2 | State | HPSX-50 DHPT 2\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-50 2\*\* |
| AOSmithHPTS66 | 2 | A. O. Smith | HPS10-66H45DV 2\*\*<br>HPSN10-66H45DV 2\*\*[^pd4] | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-66 2\*\* |
| AOSmithHPTS66 | 1 | A. O. Smith | HPTS-66 2\*\* | 66 | recorded HPTS-66 2.. |
| AOSmithHPTS66 | 2 | American | HPS10266H045DV 2\*\* | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-66 2\*\* |
| AOSmithHPTS66 | 2 | Lochinvar | HPSA065KD 2\*\* | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-66 2\*\* |
| AOSmithHPTS66 | 2 | Reliance | 10-66-DHPTS 2\*\* | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-66 2\*\* |
| AOSmithHPTS66 | 2 | State | HPSX-66-DHPT 2\*\* | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-66 2\*\* |
| AOSmithHPTS80 | 2 | A. O. Smith | HPS10-80H45DV 2\*\*<br>HPSN10-80H45DV 2\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-80 2\*\* |
| AOSmithHPTS80 | 1 | A. O. Smith | HPTS-80 2\*\* | 80 | recorded HPTS-80 2.. |
| AOSmithHPTS80 | 2 | American | HPS10280H045DV 2\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-80 2\*\* |
| AOSmithHPTS80 | 2 | Lochinvar | HPSA080KD 2\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-80 2\*\* |
| AOSmithHPTS80 | 2 | Reliance | 10-80-DHPTS 2\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-80 2\*\* |
| AOSmithHPTS80 | 2 | State | HPSX-80-DHPT 2\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTS-80 2\*\* |
| AOSmithHPTU50 | 2 | A. O. Smith | HP1050H45DV \*\*\*[^pd1] | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-50N \*\*\* |
| AOSmithHPTU50 | 1 | A. O. Smith | HPTU-50CTA 130<br>HPTU-50DR 130[^pd5]<br>HPTU-50N \*\*\* | 50 | recorded model pattern HPTU-50 with suffix N, DR or CTA, series 1.. |
| AOSmithHPTU50 | 2 | American | HPHE10250H045DVN \*\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-50N \*\*\* |
| AOSmithHPTU50 | 2 | Lochinvar | HPA052KD \*\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-50N \*\*\* |
| AOSmithHPTU50 | 2 | Reliance | 10-50-DHPHTNE \*\*\*[^pd12] | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-50N \*\*\* |
| AOSmithHPTU50 | 2 | State | HPX-50-DHPTNE \*\*\* | 50 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-50N \*\*\* |
| AOSmithHPTU66 | 1 | A. O. Smith | HPTU-66CTA 130<br>HPTU-66DR 130[^pd6]<br>HPTU-66N \*\*\* | 66 | recorded model pattern HPTU-66 with suffix N, DR or CTA, series 1.. |
| AOSmithHPTU66 | 2 | American | HPHE10266H045DVN \*\*\* | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-66N \*\*\* |
| AOSmithHPTU66 | 2 | Lochinvar | HPA068KD \*\*\* | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-66N \*\*\* |
| AOSmithHPTU66 | 2 | Reliance | 10-66-DHPHTNE \*\*\*[^pd14] | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-66N \*\*\* |
| AOSmithHPTU66 | 2 | State | HPX-66-DHPTNE \*\*\* | 66 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-66N \*\*\* |
| AOSmithHPTU80 | 2 | A. O. Smith | HP1080H45DV \*\*\*[^pd3] | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-80N \*\*\* |
| AOSmithHPTU80 | 1 | A. O. Smith | HPTU-80CTA 130<br>HPTU-80N \*\*\* | 80 | recorded model pattern HPTU-80 with suffix N or CTA, series 1.. |
| AOSmithHPTU80 | 2 | American | HPHE10280H045DVN \*\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-80N \*\*\* |
| AOSmithHPTU80 | 2 | Lochinvar | HPA082KD \*\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-80N \*\*\* |
| AOSmithHPTU80 | 2 | Reliance | 10-80-DHPHTNE \*\*\*[^pd16] | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-80N \*\*\* |
| AOSmithHPTU80 | 2 | State | HPX-80-DHPTNE \*\*\* | 80 | identical ENERGY STAR ratings and dimensions to A. O. Smith HPTU-80N \*\*\* |
| AOSmithHPTU80_DR | 3 | A. O. Smith | HPTU-80DR 130[^pd7] | 80 | recorded HPTU-80DR 1.. |
| AquaThermAire | 1 | Aqua ThermAire | CHT2021-48A[^pd19] | 54 | recorded CHT2021-48A |
| Rheem2020Build40 | 4 | Friedrich | PRO H40 T2 FD310UM | 40 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H40 T2 RH310BM; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build40 | 4 | Rheem | ECE H40 T2 RH310BM[^pd33]<br>PRO H40 T2 RH310UM | 40 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H40 T2 RH310BM; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build40 | 4 | Rheem | PRO H40 T2 RH310BM[^pd65] | 40 | lineage: Rheem builder line: Professional Classic RH310BM / RH350BM; generation PRO H RH310BM (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build40 | 4 | Ruud | PRO H40 T2 RU310UM | 40 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H40 T2 RH310BM; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build50 | 4 | Friedrich | PRO H50 T2 FD310UM | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H50 T2 RH310BM; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build50 | 4 | Rheem | ECE H50 T2 RH310BM[^pd34]<br>PRO H50 T2 RH310UM | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H50 T2 RH310BM; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build50 | 4 | Rheem | PRO H50 T2 RH310BM[^pd66] | 50 | lineage: Rheem builder line: Professional Classic RH310BM / RH350BM; generation PRO H RH310BM (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build50 | 4 | Ruud | PRO H50 T2 RU310BM[^pd85]<br>PRO H50 T2 RU310UM | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H50 T2 RH310BM; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Build65 | 4 | Friedrich | PRO H65 T2 FD310UM | 65 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H65 T2 RH310BM; draw pattern: listed High, preset Medium (simulated) |
| Rheem2020Build65 | 4 | Rheem | CPRO H65 T2 RH310BM[^pd35]<br>PRO H65 T2 RH310UM | 65 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H65 T2 RH310BM; draw pattern: listed High, preset Medium (simulated) |
| Rheem2020Build65 | 4 | Rheem | PRO H65 T2 RH310BM[^pd67] | 65 | lineage: Rheem builder line: Professional Classic RH310BM / RH350BM; generation PRO H RH310BM (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months; draw pattern: listed High, preset Medium (simulated) |
| Rheem2020Build65 | 4 | Ruud | PRO H65 T2 RU310BM[^pd86]<br>PRO H65 T2 RU310UM | 65 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H65 T2 RH310BM; draw pattern: listed High, preset Medium (simulated) |
| Rheem2020Build80 | 4 | Friedrich | PRO H80 T2 FD310UM | 80 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H80 T2 RH310BM |
| Rheem2020Build80 | 4 | Rheem | ECE H80 T2 RH310BM[^pd36]<br>PRO H80 T2 RH310UM | 80 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H80 T2 RH310BM |
| Rheem2020Build80 | 4 | Rheem | PRO H80 T2 RH310BM[^pd67] | 80 | lineage: Rheem builder line: Professional Classic RH310BM / RH350BM; generation PRO H RH310BM (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months |
| Rheem2020Build80 | 4 | Ruud | PRO H80 T2 RU310BM[^pd87]<br>PRO H80 T2 RU310UM | 80 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PRO H80 T2 RH310BM |
| Rheem2020Prem40 | 4 | Rheem | CPROPH40 T2 RH400-15<br>ECEPH40 T2 RH400-15<br>PROPH40 T2 RH400-15<br>XE40T10H22U0<br>XE40T10H22U1 | 40 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH40 T2 RH375-15 |
| Rheem2020Prem40 | 4 | Rheem | PROPH40 T2 RH375-15[^pd68] | 40 | lineage: Rheem premium lines: Performance Platinum XE..H45 and Professional Prestige PROPH; generation PROPH RH375 (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months |
| Rheem2020Prem40 | 4 | Richmond | 10CE40-HP5U15<br>10E40-HP5U15 | 40 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH40 T2 RH375-15 |
| Rheem2020Prem40 | 4 | Ruud | PROUH40 T2 CD400-15<br>PROUH40 T2 RU375-15[^pd89]<br>PROUH40 T2 RU400-15 | 40 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH40 T2 RH375-15 |
| Rheem2020Prem50 | 4 | Rheem | PROPH50 T2 RH375-15[^pd72] | 50 | lineage: Rheem premium lines: Performance Platinum XE..H45 and Professional Prestige PROPH; generation PROPH RH375 (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Prem50 | 4 | Rheem | PROPH50 T2 RH375-SO[^pd74] | 50 | lineage: Rheem premium lines: Performance Platinum XE..H45 and Professional Prestige PROPH; generation PROPH RH375 (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months |
| Rheem2020Prem50 | 4 | Rheem | XE50T10H22U0 | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH50 T2 RH375-15; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Prem50 | 4 | Richmond | 10E50-HP515[^pd108] | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH50 T2 RH375-15; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Prem50 | 4 | Ruud | PROUH50 T2 RU375-15[^pd94] | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH50 T2 RH375-15; draw pattern: listed Medium, preset Low (simulated) |
| Rheem2020Prem65 | 4 | Rheem | CPROPH65 T2 RH375-15[^pd43]<br>XE65T10H22U0 | 65 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH65 T2 RH375-15 |
| Rheem2020Prem65 | 4 | Rheem | PROPH65 T2 RH375-15[^pd75] | 65 | lineage: Rheem premium lines: Performance Platinum XE..H45 and Professional Prestige PROPH; generation PROPH RH375 (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months |
| Rheem2020Prem65 | 4 | Richmond | 10E65-HP515[^pd111] | 65 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH65 T2 RH375-15 |
| Rheem2020Prem65 | 4 | Ruud | PROUH65 T2 RU375-15[^pd98] | 65 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH65 T2 RH375-15 |
| Rheem2020Prem80 | 4 | Rheem | CPROPH80 T2 RH375-15[^pd46]<br>XE80T10H22U0 | 80 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH80 T2 RH375-15 |
| Rheem2020Prem80 | 4 | Rheem | PROPH80 T2 RH375-15[^pd78]<br>PROPH80 T2 RH375-SO[^pd80] | 80 | lineage: Rheem premium lines: Performance Platinum XE..H45 and Professional Prestige PROPH; generation PROPH RH375 (first date 2020-04-30) is the newest on the market by the preset date 2020-06-08 plus 12 months |
| Rheem2020Prem80 | 4 | Richmond | 10E80-HP515[^pd114] | 80 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH80 T2 RH375-15 |
| Rheem2020Prem80 | 4 | Ruud | PROUH80 T2 RU375-15[^pd102] | 80 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH80 T2 RH375-15 |
| RheemPlugInDedicated50 | 4 | Rheem | PROPH50 T0 RH120[^pd71] | 50 | lineage: Rheem 120 V dedicated-circuit plug-in lines without a mixing valve; generation PROPH T0 RH120 (first date 2022-07-15) is the newest on the market by the preset date 2022-09-22 plus 12 months; draw pattern: listed Medium, preset Low (simulated) |
| RheemPlugInDedicated50 | 4 | Rheem | XE50T10H15U0<br>XE50T10HD00U0 | 50 | lineage: Rheem 120 V dedicated-circuit plug-in lines without a mixing valve; generation XE..T10H15U0 / HD00U0 (first date 2022-07-15) is the newest on the market by the preset date 2022-09-22 plus 12 months; draw pattern: listed Medium, preset Low (simulated) |
| RheemPlugInDedicated50 | 4 | Richmond | 10E50-HP120 | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH50 T0 RH120, Rheem XE50T10H15U0, Rheem XE50T10HD00U0; draw pattern: listed Medium, preset Low (simulated) |
| RheemPlugInDedicated50 | 4 | Ruud | PROUH50 T0 RU120[^pd92] | 50 | lineage, through identical ENERGY STAR ratings and dimensions to Rheem PROPH50 T0 RH120, Rheem XE50T10H15U0, Rheem XE50T10HD00U0; draw pattern: listed Medium, preset Low (simulated) |
| RheemPlugInShared40 | 2 | Rheem | PROPH40 T0 RH120-M<br>PROPH40 T0 RH120-MSO | 40 | identical ENERGY STAR ratings and dimensions to Rheem XE40T10HM00U0, Rheem XE40T10HMS00U0 |
| RheemPlugInShared40 | 1 | Rheem | XE40T10HM00U0<br>XE40T10HMS00U0 | 40 | recorded XE40T10HMS?00U0 |
| RheemPlugInShared40 | 2 | Richmond | 10E40-HP120M<br>10E40-HP120MS | 40 | identical ENERGY STAR ratings and dimensions to Rheem XE40T10HM00U0, Rheem XE40T10HMS00U0 |
| RheemPlugInShared40 | 2 | Ruud | PROUH40 T0 RU120-M[^pd88]<br>PROUH40 T0 RU120-MSO | 40 | identical ENERGY STAR ratings and dimensions to Rheem XE40T10HM00U0, Rheem XE40T10HMS00U0 |
| RheemPlugInShared50 | 2 | Rheem | PROPH50 T0 RH120-M<br>PROPH50 T0 RH120-MSO | 50 | identical ENERGY STAR ratings and dimensions to Rheem XE50T10HM00U0, Rheem XE50T10HMS00U0 |
| RheemPlugInShared50 | 1 | Rheem | XE50T10HM00U0<br>XE50T10HMS00U0 | 50 | recorded XE50T10HMS?00U0 |
| RheemPlugInShared50 | 2 | Richmond | 10E50-HP120M<br>10E50-HP120MS | 50 | identical ENERGY STAR ratings and dimensions to Rheem XE50T10HM00U0, Rheem XE50T10HMS00U0 |
| RheemPlugInShared50 | 2 | Ruud | PROUH50 T0 RU120-M[^pd93]<br>PROUH50 T0 RU120-MSO | 50 | identical ENERGY STAR ratings and dimensions to Rheem XE50T10HM00U0, Rheem XE50T10HMS00U0 |
| RheemPlugInShared65 | 2 | Rheem | PROPH65 T0 RH120-M<br>PROPH65 T0 RH120-MSO | 65 | identical ENERGY STAR ratings and dimensions to Rheem XE65T10HM00U0, Rheem XE65T10HMS00U0 |
| RheemPlugInShared65 | 1 | Rheem | XE65T10HM00U0<br>XE65T10HMS00U0 | 65 | recorded XE65T10HMS?00U0 |
| RheemPlugInShared65 | 2 | Richmond | 10E65-HP120M<br>10E65-HP120MS | 65 | identical ENERGY STAR ratings and dimensions to Rheem XE65T10HM00U0, Rheem XE65T10HMS00U0 |
| RheemPlugInShared65 | 2 | Ruud | PROUH65 T0 RU120-M[^pd97]<br>PROUH65 T0 RU120-MSO | 65 | identical ENERGY STAR ratings and dimensions to Rheem XE65T10HM00U0, Rheem XE65T10HMS00U0 |
| RheemPlugInShared80 | 2 | Rheem | PROPH80 T0 RH120-M<br>PROPH80 T0 RH120-MSO | 80 | identical ENERGY STAR ratings and dimensions to Rheem XE80T10HM00U0, Rheem XE80T10HMS00U0 |
| RheemPlugInShared80 | 1 | Rheem | XE80T10HM00U0<br>XE80T10HMS00U0 | 80 | recorded XE80T10HMS?00U0 |
| RheemPlugInShared80 | 2 | Richmond | 10E80-HP120M<br>10E80-HP120MS | 80 | identical ENERGY STAR ratings and dimensions to Rheem XE80T10HM00U0, Rheem XE80T10HMS00U0 |
| RheemPlugInShared80 | 2 | Ruud | PROUH80 T0 RU120-M[^pd101]<br>PROUH80 T0 RU120-MSO | 80 | identical ENERGY STAR ratings and dimensions to Rheem XE80T10HM00U0, Rheem XE80T10HMS00U0 |
| LG_APHWC50 | 1 | LG | APHWC501D<br>APHWC501L | 58 | recorded APHWC501. |
| LG_APHWC80 | 1 | LG | APHWC801D<br>APHWC801L | 80 | recorded APHWC801. |
| BradfordWhiteAeroThermRE2HP50 | 3 | Bradford White | RE2HP5010-1NCTT | 50 | recorded RE2HP50..-1NCTT |
| BradfordWhiteAeroThermRE2HP65 | 3 | Bradford White | RE2HP6510-1NCTT | 65 | recorded RE2HP65..-1NCTT |
| BradfordWhiteAeroThermRE2HP80 | 3 | Bradford White | RE2HP8010-1NCTT | 80 | recorded RE2HP80..-1NCTT |
| Mitsubishi_QAHV_N136TAU_HPB_SP | 3 | Mitsubishi Electric Trane US | Heat2O | Swing Tank | Heat2O is Mitsubishi's product name for the QAHV-N136TAU-HPB |
| Mitsubishi_QAHV_N136TAU_HPB_SP | 2 | Teal | Teal with HEAT20 Heat2O | Swing Tank | the listing names the unit it is built around |
| ColmacCxV_5_SP | 3 | Colmac WaterHeat | CxV-5[^pd20]<br>CxV-5 with Pre-Packaged Modular Tank System[^pd20] | Single Pass Return to Primary<br>Swing Tank | model number in name |
| ColmacCxA_10_SP | 3 | Colmac WaterHeat | CxA-10<br>CxA-10 with Pre-Packaged Modular Tank System | Single Pass Return to Primary<br>Swing Tank | model number in name |
| ColmacCxA_15_SP | 3 | Colmac WaterHeat | CxA-15<br>CxA-15 with Pre-Packaged Modular Tank System | Single Pass Return to Primary<br>Swing Tank | model number in name |
| ColmacCxA_20_SP | 3 | Colmac WaterHeat | CxA-20<br>CxA-20 with Pre-Packaged Modular Tank System | Single Pass Return to Primary<br>Swing Tank | model number in name |
| ColmacCxA_25_SP | 3 | Colmac WaterHeat | CxA-25<br>CxA-25 with Pre-Packaged Modular Tank System | Single Pass Return to Primary<br>Swing Tank | model number in name |
| ColmacCxA_30_SP | 3 | Colmac WaterHeat | CxA-30<br>CxA-30 with Pre-Packaged Modular Tank System | Single Pass Return to Primary<br>Swing Tank | model number in name |
| ColmacCxV_5_MP | 3 | Colmac WaterHeat | CxV-5[^pd20]<br>CxV-5 with Pre-Packaged Modular Tank System[^pd20] | Multi Pass Return to Primary | model number in name |
| ColmacCxA_10_MP | 3 | Colmac WaterHeat | CxA-10<br>CxA-10 with Pre-Packaged Modular Tank System | Multi Pass Return to Primary | model number in name |
| ColmacCxA_15_MP | 3 | Colmac WaterHeat | CxA-15<br>CxA-15 with Pre-Packaged Modular Tank System | Multi Pass Return to Primary | model number in name |
| ColmacCxA_20_MP | 3 | Colmac WaterHeat | CxA-20<br>CxA-20 with Pre-Packaged Modular Tank System | Multi Pass Return to Primary | model number in name |
| ColmacCxA_25_MP | 3 | Colmac WaterHeat | CxA-25<br>CxA-25 with Pre-Packaged Modular Tank System | Multi Pass Return to Primary | model number in name |
| ColmacCxA_30_MP | 3 | Colmac WaterHeat | CxA-30<br>CxA-30 with Pre-Packaged Modular Tank System | Multi Pass Return to Primary | model number in name |
| NyleC90A_SP | 3 | Nyle Water Heating Systems, Inc. | C90A | Swing Tank | model number in name |
| NyleC90A_SP | 2 | Steffes | Steffes Origin with Nyle C90A[^pd23] | Swing Tank | the listing names the unit it is built around |
| NyleC185A_SP | 3 | Nyle Water Heating Systems, Inc. | C185A | Swing Tank | model number in name |
| NyleC185A_SP | 2 | Steffes | Steffes Origin with Nyle C185A[^pd23] | Swing Tank | the listing names the unit it is built around |
| NyleC250A_SP | 3 | Nyle Water Heating Systems, Inc. | C250A | Swing Tank | model number in name |
| NyleC250A_SP | 2 | Steffes | Steffes Origin with Nyle C250A[^pd23] | Swing Tank | the listing names the unit it is built around |
| NyleC90A_MP | 3 | Nyle Water Heating Systems, Inc. | C90A | Multi Pass Return to Primary | model number in name |
| Nyle_e360_SP | 3 | Nyle Water Heating Systems, Inc. | E360 | Swing Tank | model number in name |
| Nyle_e360_SP | 2 | Steffes | Steffes Origin with Nyle E360[^pd23] | Swing Tank | the listing names the unit it is built around |
| RheemHPHD60 | 3 | Rheem | HPHD-60HNU-201, HPHD-60VNU-201 | Multi Pass Return to Primary | model number in name |
| RheemHPHD135 | 3 | Rheem | HPHD-135HNU-483, HPHD-135VNU-483[^pd64] | Multi Pass Return to Primary | model number in name |
| AOSmith_CAHP2CO6_SP | 3 | A.O. Smith | CAHP2CO-6 | Swing Tank | model number in name |
| AOSmith_CAHP3CO6_SP | 3 | A.O. Smith | CAHP3CO-6 | Swing Tank | model number in name |
| Laars_ECHV0325_SP | 3 | Laars Heating Systems Company | ECHV0325-A-X-A-1-XXXX | Swing Tank | model number in name |
| Watts_Aegis_500A_HPL_90_70_HIT | 3 | Watts Water Technologies - Lync by Watts | Aegis 500 | Swing Tank | model number in name |
| Rheem_RMHPHDA068VD_SP | 3 | Rheem | RMHPHDA068VD000 | Single Pass Return to Primary | model number in name |
| Rheem_RMHPHDA068VD_MP | 3 | Rheem | RMHPHDA068VD000 | Multi Pass Return to Primary | model number in name |
| Rheem_RMHPHDA120VD_SP | 3 | Rheem | RMHPHDA120VD000 | Single Pass Return to Primary | model number in name |
| Rheem_RMHPHDA120VD_MP | 3 | Rheem | RMHPHDA120VD000 | Multi Pass Return to Primary | model number in name |
| Lochinvar_AHP060_SP | 2 | A. O. Smith | AHPA060 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show A. O. Smith AHPA060 (AHPA-60) is the same unit as Lochinvar AHP060: The Lochinvar Veritus product summary and the A. O. Smith Emerge-x spec sheet (ACZSS00123, product summary page) list identical values for size 060: 66,688 BTU/h output, COP 4.61, 11.5 lb R513A, 2,335 CFM, identical 480V electrical ratings (FLA, RLA, MCA, MOCP), and 71-3/4" x 30-5/8" x 38-1/2" dimensions; ENERGY STAR lists both with the same on-market date (2023-12-13) and certification date (2024-09-23). <https://assets.lochinvar.com/damroot/Original/10013/VAHP%20-%20Veritus%20Product%20Summary.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf> |
| Lochinvar_AHP060_SP | 2 | CHC | CHC with Lochinvar AHP060 | Swing Tank | the listing names the unit it is built around |
| Lochinvar_AHP060_SP | 3 | Lochinvar, LLC | AHP060[^pd21] | Single Pass Return to Primary<br>Swing Tank | model number in name |
| Lochinvar_AHP060_SP | 2 | State | SHP060 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show State SHPA060 (SHPA-60) is the same unit as A. O. Smith AHPA060: The A. O. Smith sizing chart (ACZSS00124) and State sizing chart (SCZSS00124) for 060 contain the same 3,052 numeric values (heating capacity, heating COP, cooling capacity, cooling COP, CFM across entering air and water temperatures) differing only in brand phone numbers; caveat: the State spec sheet (SCZSS00123) summary table lists COP 4.61, 12 lb R513A and 1,544 CFM versus A. O. Smith's COP 4.61, 11.5 lb and 2,335 CFM. <https://assets.hotwater.com/damroot/Original/10008/ACZSS00124.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SCZSS00124.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SSCZSS00123.pdf> |
| Lochinvar_AHP140_SP | 2 | A. O. Smith | AHPA140 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show A. O. Smith AHPA140 (AHPA-140) is the same unit as Lochinvar AHP140: The Lochinvar Veritus product summary and the A. O. Smith Emerge-x spec sheet (ACZSS00123, product summary page) list identical values for size 140: 136,381 BTU/h output, COP 4.27, 15 lb R513A, 5,102 CFM, identical 480V electrical ratings (FLA, RLA, MCA, MOCP), and 71-3/4" x 41-5/8" x 38-1/2" dimensions; ENERGY STAR lists both with the same on-market date (2023-12-13) and certification date (2024-09-23). <https://assets.lochinvar.com/damroot/Original/10013/VAHP%20-%20Veritus%20Product%20Summary.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf> |
| Lochinvar_AHP140_SP | 2 | CHC | CHC with Lochinvar AHP140 | Swing Tank | the listing names the unit it is built around |
| Lochinvar_AHP140_SP | 3 | Lochinvar, LLC | AHP140 | Single Pass Return to Primary<br>Swing Tank | model number in name |
| Lochinvar_AHP140_SP | 2 | State | SHP140 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show State SHPA140 (SHPA-140) is the same unit as A. O. Smith AHPA140: The A. O. Smith sizing chart (ACZSS00124) and State sizing chart (SCZSS00124) for 140 contain the same 3,052 numeric values (heating capacity, heating COP, cooling capacity, cooling COP, CFM across entering air and water temperatures) differing only in brand phone numbers; caveat: the State spec sheet (SCZSS00123) summary table lists COP 4.27, 14 lb R513A and 5,102 CFM versus A. O. Smith's COP 4.27, 15 lb and 5,102 CFM. <https://assets.hotwater.com/damroot/Original/10008/ACZSS00124.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SCZSS00124.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SSCZSS00123.pdf> |
| Lochinvar_AHP200_SP | 2 | A. O. Smith | AHPA200 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show A. O. Smith AHPA200 (AHPA-200) is the same unit as Lochinvar AHP200: The Lochinvar Veritus product summary and the A. O. Smith Emerge-x spec sheet (ACZSS00123, product summary page) list identical values for size 200: 203,069 BTU/h output, COP 4.38, 27 lb R513A, 7,437 CFM, identical 480V electrical ratings (FLA, RLA, MCA, MOCP), and 71-3/4" x 72-1/4" x 38-1/2" dimensions; ENERGY STAR lists both with the same on-market date (2023-12-13) and certification date (2024-09-23). <https://assets.lochinvar.com/damroot/Original/10013/VAHP%20-%20Veritus%20Product%20Summary.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf> |
| Lochinvar_AHP200_SP | 2 | CHC | CHC with Lochinvar AHP200 | Swing Tank | the listing names the unit it is built around |
| Lochinvar_AHP200_SP | 3 | Lochinvar, LLC | AHP200 | Single Pass Return to Primary<br>Swing Tank | model number in name |
| Lochinvar_AHP200_SP | 2 | State | SHP200 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show State SHPA200 (SHPA-200) is the same unit as A. O. Smith AHPA200: The A. O. Smith sizing chart (ACZSS00124) and State sizing chart (SCZSS00124) for 200 contain the same 3,052 numeric values (heating capacity, heating COP, cooling capacity, cooling COP, CFM across entering air and water temperatures) differing only in brand phone numbers; caveat: the State spec sheet (SCZSS00123) summary table lists COP 4.44, 26 lb R513A and 6,646 CFM versus A. O. Smith's COP 4.38, 27 lb and 7,437 CFM. <https://assets.hotwater.com/damroot/Original/10008/ACZSS00124.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SCZSS00124.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SSCZSS00123.pdf> |
| Lochinvar_AHP280_SP | 2 | A. O. Smith | AHPA280 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show A. O. Smith AHPA280 (AHPA-280) is the same unit as Lochinvar AHP280: The Lochinvar Veritus product summary and the A. O. Smith Emerge-x spec sheet (ACZSS00123, product summary page) list identical values for size 280: 272,762 BTU/h output, COP 4.27, 30 lb R513A, 10,205 CFM, identical 480V electrical ratings (FLA, RLA, MCA, MOCP), and 71-3/4" x 83-1/4" x 38-1/2" dimensions; ENERGY STAR lists both with the same on-market date (2023-12-13) and certification date (2024-09-23). <https://assets.lochinvar.com/damroot/Original/10013/VAHP%20-%20Veritus%20Product%20Summary.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf> |
| Lochinvar_AHP280_SP | 2 | CHC | CHC with Lochinvar AHP280 | Swing Tank | the listing names the unit it is built around |
| Lochinvar_AHP280_SP | 3 | Lochinvar, LLC | AHP280 | Single Pass Return to Primary<br>Swing Tank | model number in name |
| Lochinvar_AHP280_SP | 2 | State | SHP280 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show State SHPA280 (SHPA-280) is the same unit as A. O. Smith AHPA280: The A. O. Smith sizing chart (ACZSS00124) and State sizing chart (SCZSS00124) for 280 contain the same 3,052 numeric values (heating capacity, heating COP, cooling capacity, cooling COP, CFM across entering air and water temperatures) differing only in brand phone numbers; caveat: the State spec sheet (SCZSS00123) summary table lists COP 4.27, 28 lb R513A and 10,204 CFM versus A. O. Smith's COP 4.27, 30 lb and 10,205 CFM. <https://assets.hotwater.com/damroot/Original/10008/ACZSS00124.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SCZSS00124.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SSCZSS00123.pdf> |
| Lochinvar_AHP350_SP | 2 | A. O. Smith | AHPA350 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show A. O. Smith AHPA350 (AHPA-350) is the same unit as Lochinvar AHP350: The Lochinvar Veritus product summary and the A. O. Smith Emerge-x spec sheet (ACZSS00123, product summary page) list identical values for size 350: 339,450 BTU/h output, COP 4.34, 42 lb R513A, 12,539 CFM, identical 480V electrical ratings (FLA, RLA, MCA, MOCP), and 71-3/4" x 113-7/8" x 38-1/2" dimensions; ENERGY STAR lists both with the same on-market date (2023-12-13) and certification date (2024-09-23). <https://assets.lochinvar.com/damroot/Original/10013/VAHP%20-%20Veritus%20Product%20Summary.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf> |
| Lochinvar_AHP350_SP | 2 | CHC | CHC with Lochinvar AHP350 | Swing Tank | the listing names the unit it is built around |
| Lochinvar_AHP350_SP | 3 | Lochinvar, LLC | AHP350[^pd22] | Single Pass Return to Primary<br>Swing Tank | model number in name |
| Lochinvar_AHP350_SP | 2 | State | SHP350 | Single Pass Return to Primary<br>Swing Tank | manufacturer documents show State SHPA350 (SHPA-350) is the same unit as A. O. Smith AHPA350: The A. O. Smith sizing chart (ACZSS00124) and State sizing chart (SCZSS00124) for 350 contain the same 3,052 numeric values (heating capacity, heating COP, cooling capacity, cooling COP, CFM across entering air and water temperatures) differing only in brand phone numbers; caveat: the State spec sheet (SCZSS00123) summary table lists COP 4.38, 40 lb R513A and 11,748 CFM versus A. O. Smith's COP 4.34, 42 lb and 12,539 CFM. <https://assets.hotwater.com/damroot/Original/10008/ACZSS00124.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SCZSS00124.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SSCZSS00123.pdf> |
| Lochinvar_AHP060_MP | 2 | A. O. Smith | AHPA060 | Multi Pass Return to Primary | manufacturer documents show A. O. Smith AHPA060 (AHPA-60) is the same unit as Lochinvar AHP060: The Lochinvar Veritus product summary and the A. O. Smith Emerge-x spec sheet (ACZSS00123, product summary page) list identical values for size 060: 66,688 BTU/h output, COP 4.61, 11.5 lb R513A, 2,335 CFM, identical 480V electrical ratings (FLA, RLA, MCA, MOCP), and 71-3/4" x 30-5/8" x 38-1/2" dimensions; ENERGY STAR lists both with the same on-market date (2023-12-13) and certification date (2024-09-23). <https://assets.lochinvar.com/damroot/Original/10013/VAHP%20-%20Veritus%20Product%20Summary.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf> |
| Lochinvar_AHP060_MP | 3 | Lochinvar, LLC | AHP060[^pd21] | Multi Pass Return to Primary | model number in name |
| Lochinvar_AHP060_MP | 2 | State | SHP060 | Multi Pass Return to Primary | manufacturer documents show State SHPA060 (SHPA-60) is the same unit as A. O. Smith AHPA060: The A. O. Smith sizing chart (ACZSS00124) and State sizing chart (SCZSS00124) for 060 contain the same 3,052 numeric values (heating capacity, heating COP, cooling capacity, cooling COP, CFM across entering air and water temperatures) differing only in brand phone numbers; caveat: the State spec sheet (SCZSS00123) summary table lists COP 4.61, 12 lb R513A and 1,544 CFM versus A. O. Smith's COP 4.61, 11.5 lb and 2,335 CFM. <https://assets.hotwater.com/damroot/Original/10008/ACZSS00124.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SCZSS00124.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SSCZSS00123.pdf> |
| Lochinvar_AHP140_MP | 2 | A. O. Smith | AHPA140 | Multi Pass Return to Primary | manufacturer documents show A. O. Smith AHPA140 (AHPA-140) is the same unit as Lochinvar AHP140: The Lochinvar Veritus product summary and the A. O. Smith Emerge-x spec sheet (ACZSS00123, product summary page) list identical values for size 140: 136,381 BTU/h output, COP 4.27, 15 lb R513A, 5,102 CFM, identical 480V electrical ratings (FLA, RLA, MCA, MOCP), and 71-3/4" x 41-5/8" x 38-1/2" dimensions; ENERGY STAR lists both with the same on-market date (2023-12-13) and certification date (2024-09-23). <https://assets.lochinvar.com/damroot/Original/10013/VAHP%20-%20Veritus%20Product%20Summary.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf> |
| Lochinvar_AHP140_MP | 3 | Lochinvar, LLC | AHP140 | Multi Pass Return to Primary | model number in name |
| Lochinvar_AHP140_MP | 2 | State | SHP140 | Multi Pass Return to Primary | manufacturer documents show State SHPA140 (SHPA-140) is the same unit as A. O. Smith AHPA140: The A. O. Smith sizing chart (ACZSS00124) and State sizing chart (SCZSS00124) for 140 contain the same 3,052 numeric values (heating capacity, heating COP, cooling capacity, cooling COP, CFM across entering air and water temperatures) differing only in brand phone numbers; caveat: the State spec sheet (SCZSS00123) summary table lists COP 4.27, 14 lb R513A and 5,102 CFM versus A. O. Smith's COP 4.27, 15 lb and 5,102 CFM. <https://assets.hotwater.com/damroot/Original/10008/ACZSS00124.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SCZSS00124.pdf ; https://assets.hotwater.com/damroot/Original/10008/ACZSS00123.pdf ; https://assets.statewaterheaters.com/damroot/Original/10008/SSCZSS00123.pdf> |

[^pd4]: **Possibly discontinued.** A. O. Smith at Lowe's page for HPSN10-66H45DV returns "Page Not Found" and the model is absent from the hybrid heat pump category page, which lists HPSN10-50H45DV and HPSN10-80H45DV only. (page opened and read) <https://aosmithatlowes.com/products/water-heaters/electric-water-heaters/hpsn10-66h45dv/>

[^pd1]: **Possibly discontinued.** Model is not listed on the A. O. Smith at Lowe's hybrid heat pump category page (which lists only HPA10, HPS10, HPSN10 and HPV10 models); the brand-site page for HP10-50H45DV still exists but advertises a "$300 federal tax credit in 2021"; possible successors are HPS10-50H45DV and HPA10-50H45DV. (page opened and read) <https://aosmithatlowes.com/products/water-heaters/electric-water-heaters/hp10-50h45dv/>

[^pd5]: **Possibly discontinued.** No DR model appears among the 42 current and discontinued products on the hotwater.com hybrid heat pump category page, and the SKU page products/HPTU-50DR-SG130.html returns 404. (page opened and read) <https://www.hotwater.com/residential/water-heaters/hybrid-electric-heat-pump/>

[^pd12]: **Possibly discontinued.** Not listed among the 17 current and discontinued products on the reliancewaterheaters.com hybrid heat pump category page and the SKU page products/10-50-DHPHTNE-SG130.html returns 404; site search for DHPHTNE returns only the 10-66-DHPHTNE 120 page marked "Series Discontinued". (page opened and read) <https://www.reliancewaterheaters.com/water-heaters/residential-water-heaters/hybrid-electric-heat-pump/>

[^pd6]: **Possibly discontinued.** No DR model appears among the 42 current and discontinued products on the hotwater.com hybrid heat pump category page, and the SKU page products/HPTU-66DR-SG130.html returns 404. (page opened and read) <https://www.hotwater.com/residential/water-heaters/hybrid-electric-heat-pump/>

[^pd14]: **Possibly discontinued.** Manufacturer support page is titled "Series Discontinued: 10-66-DHPHTNE" (series 120); no current DHPHTNE product appears on reliancewaterheaters.com. (page opened and read) <https://www.reliancewaterheaters.com/support/heat-pump-hybrid-electric-heat-pump/10-66-dhphtne-120/100304837.html>

[^pd3]: **Possibly discontinued.** Model is not listed on the A. O. Smith at Lowe's hybrid heat pump category page (which lists only HPA10, HPS10, HPSN10 and HPV10 models); the brand-site page for HP10-80H45DV still exists but advertises a "$300 federal tax credit in 2021"; possible successors are HPS10-80H45DV and HPA10-80H45DV. (page opened and read) <https://aosmithatlowes.com/products/water-heaters/electric-water-heaters/hp10-80h45dv/>

[^pd16]: **Possibly discontinued.** Not listed among the 17 current and discontinued products on the reliancewaterheaters.com hybrid heat pump category page and the SKU page products/10-80-DHPHTNE-SG130.html returns 404; site search for DHPHTNE returns only the 10-66-DHPHTNE 120 page marked "Series Discontinued". (page opened and read) <https://www.reliancewaterheaters.com/water-heaters/residential-water-heaters/hybrid-electric-heat-pump/>

[^pd7]: **Possibly discontinued.** No DR model appears among the 42 current and discontinued products on the hotwater.com hybrid heat pump category page, and the SKU page products/HPTU-80DR-SG130.html returns 404. (page opened and read) <https://www.hotwater.com/residential/water-heaters/hybrid-electric-heat-pump/>

[^pd19]: **Possibly discontinued.** Villara (AquaThermAire parent company) products page lists VillaTherm and Emeric heat pumps but no AquaThermAire or CHT2021 product, and aquathermaire.com returned an empty page; no manufacturer page for CHT2021 was found. (page opened and read) <https://villara.com/products/>

[^pd33]: **Possibly discontinued.** No Rheem or retailer page found for this Canadian SKU and it is not on rheem.ca; same-size US sibling PRO H40 T2 RH310BM evidence: Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROUH40 T2 RH350BM as its replacement. (inferred from a sibling model) <https://www.pacesupply.com/Product/RHEN40HPBM5>

[^pd65]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROUH40 T2 RH350BM as its replacement. (page opened and read) <https://www.pacesupply.com/Product/RHEN40HPBM5>

[^pd34]: **Possibly discontinued.** No Rheem or retailer page found for this Canadian SKU and it is not on rheem.ca; same-size US sibling PRO H50 T2 RH310BM evidence: Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROUH50 T2 RH350BM as its replacement. (inferred from a sibling model) <https://www.pacesupply.com/Product/RHEN50HPBM5>

[^pd66]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROUH50 T2 RH350BM as its replacement. (page opened and read) <https://www.pacesupply.com/Product/RHEN50HPBM5>

[^pd85]: **Possibly discontinued.** Pace Supply listing description reads "DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS" (availability flag DI) and links replacement PROUH50 T2 RU350BM. (page opened and read) <https://www.pacesupply.com/Product/RUD50HPBM5>

[^pd35]: **Possibly discontinued.** No Rheem or retailer page found for this Canadian SKU and it is not on rheem.ca; same-size US sibling PRO H65 T2 RH310BM evidence: Rheem's HP-310BM builder spec sheet (form HP-310BM Rev. 6, 01/25) now lists only PROUH40/50/65/80 T2 RH350BM models and no RH310BM models; not found at Pace Supply or on rheem.com. (inferred from a sibling model) <https://media.rheem.com/blobazrheem/wp-content/uploads/sites/36/2025/02/HP-310BM-Hybrid-Builder-Spec-Sheet-revised.pdf>

[^pd67]: **Possibly discontinued.** Rheem's HP-310BM builder spec sheet (form HP-310BM Rev. 6, 01/25) now lists only PROUH40/50/65/80 T2 RH350BM models and no RH310BM models; not found at Pace Supply or on rheem.com. (page opened and read) <https://media.rheem.com/blobazrheem/wp-content/uploads/sites/36/2025/02/HP-310BM-Hybrid-Builder-Spec-Sheet-revised.pdf>

[^pd86]: **Possibly discontinued.** Pace Supply listing description reads "DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS" (availability flag DI) and links replacement PROUH65 T2 RU350BM. (page opened and read) <https://www.pacesupply.com/Product/RUD65HPBM5>

[^pd36]: **Possibly discontinued.** No Rheem or retailer page found for this Canadian SKU and it is not on rheem.ca; same-size US sibling PRO H80 T2 RH310BM evidence: Rheem's HP-310BM builder spec sheet (form HP-310BM Rev. 6, 01/25) now lists only PROUH40/50/65/80 T2 RH350BM models and no RH310BM models; not found at Pace Supply or on rheem.com. (inferred from a sibling model) <https://media.rheem.com/blobazrheem/wp-content/uploads/sites/36/2025/02/HP-310BM-Hybrid-Builder-Spec-Sheet-revised.pdf>

[^pd87]: **Possibly discontinued.** Pace Supply listing description reads "DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS" (availability flag DI) and links replacement PROUH80 T2 RU350BM. (page opened and read) <https://www.pacesupply.com/Product/RUD80HPBM5>

[^pd68]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROPH40 T2 RH400-15 as its replacement; Rheem's own page for this SKU is still live. (page opened and read) <https://www.pacesupply.com/Product/RHEN40HP515A>

[^pd89]: **Possibly discontinued.** Pace Supply listing description reads "DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS" (availability flag DI) and links replacement PROUH40 T2 RU400-15. (page opened and read) <https://www.pacesupply.com/Product/RUD40HP515A>

[^pd72]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROPH50 T2 RH400-15 as its replacement; Rheem's own page for this SKU is still live. (page opened and read) <https://www.pacesupply.com/Product/RHEN50HP515A>

[^pd74]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROPH50 T2 RH400-SO as its replacement; Rheem's own page for this SKU is still live. (page opened and read) <https://www.pacesupply.com/Product/RHEN50HP5LG>

[^pd108]: **Possibly discontinued.** Model is absent from all current Richmond hybrid documents (Nov 2025 spec sheets, Feb and Mar 2026 brochures), which list the newer 10E50-HP5U15 in its place. (page opened and read) <https://www.richmondwaterheaters.com/heatpumpwaterheaters/>

[^pd94]: **Possibly discontinued.** Pace Supply listing description reads "DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS" (availability flag DI) and links replacement PROUH50 T2 RU400-15. (page opened and read) <https://www.pacesupply.com/Product/RUD50HP515A>

[^pd43]: **Possibly discontinued.** Not listed on rheem.ca heat pump water heater pages, which list the CPROPH RH400 versions; same-size US sibling PROPH65 T2 RH375-15 is marked discontinued at Pace Supply with replacement PROPH65 T2 RH400-15. (inferred from a sibling model) <https://www.pacesupply.com/Product/RHEN65HP515A>

[^pd75]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROPH65 T2 RH400-15 as its replacement; Rheem's own page for this SKU is still live. (page opened and read) <https://www.pacesupply.com/Product/RHEN65HP515A>

[^pd111]: **Possibly discontinued.** Model is absent from all current Richmond hybrid documents (Nov 2025 spec sheets, Feb and Mar 2026 brochures), which list the newer 10E65-HP5U15 in its place. (page opened and read) <https://www.richmondwaterheaters.com/heatpumpwaterheaters/>

[^pd98]: **Possibly discontinued.** Pace Supply listing description reads "DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS" (availability flag DI) and links replacement PROUH65 T2 RU400-15. (page opened and read) <https://www.pacesupply.com/Product/RUD65HP515A>

[^pd46]: **Possibly discontinued.** Not listed on rheem.ca heat pump water heater pages, which list the CPROPH RH400 versions; same-size US sibling PROPH80 T2 RH375-15 is marked discontinued at Pace Supply with replacement PROPH80 T2 RH400-15. (inferred from a sibling model) <https://www.pacesupply.com/Product/RHEN80HP515A>

[^pd78]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROPH80 T2 RH400-15 as its replacement; Rheem's own page for this SKU is still live. (page opened and read) <https://www.pacesupply.com/Product/RHEN80HP515A>

[^pd80]: **Possibly discontinued.** Pace Supply listing is marked 'DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS' and names PROPH80 T2 RH400-SO as its replacement; the Rheem product page for this SKU returns 404. (page opened and read) <https://www.pacesupply.com/Product/RHEN80HP5LG>

[^pd114]: **Possibly discontinued.** Model is absent from all current Richmond hybrid documents (Nov 2025 spec sheets, Feb and Mar 2026 brochures), which list the newer 10E80-HP5U15 in its place. (page opened and read) <https://www.richmondwaterheaters.com/heatpumpwaterheaters/>

[^pd102]: **Possibly discontinued.** Pace Supply listing description reads "DISCONTINUED ITEM *ALL SALES FINAL* NO RETURNS" (availability flag DI) and links replacement PROUH80 T2 RU400-15. (page opened and read) <https://www.pacesupply.com/Product/RUD80HP515A>

[^pd71]: **Possibly discontinued.** Pace Supply listing names PROPH50 T0 RH120-M as the replacement product (no discontinued text); Rheem's own page for this SKU is still live. (page opened and read) <https://www.pacesupply.com/Product/RHEN50HP120>

[^pd92]: **Possibly discontinued.** Pace Supply listing (not flagged discontinued) links PROUH50 T0 RU120-M as a replacement, although the Ruud ProTerra plug-in plumber brochure Rev 6 (2026) still lists this model. (page opened and read) <https://www.pacesupply.com/Product/RUD50HP120>

[^pd88]: **Possibly discontinued.** Pace Supply listing (not flagged discontinued) links Rheem PROPH40 T0 RH120-M as a replacement, although the Ruud plug-in with HydroBoost spec sheet dated May 2026 still lists this model. (page opened and read) <https://www.pacesupply.com/Product/RUD40HP120M>

[^pd93]: **Possibly discontinued.** Pace Supply listing (not flagged discontinued) links Rheem PROPH50 T0 RH120-M as a replacement, although the Ruud plug-in with HydroBoost spec sheet dated May 2026 still lists this model. (page opened and read) <https://www.pacesupply.com/Product/RUD50HP120M>

[^pd97]: **Possibly discontinued.** Pace Supply listing (not flagged discontinued) links Rheem PROPH65 T0 RH120-M as a replacement, although the Ruud plug-in with HydroBoost spec sheet dated May 2026 still lists this model. (page opened and read) <https://www.pacesupply.com/Product/RUD65HP120M>

[^pd101]: **Possibly discontinued.** Pace Supply listing (not flagged discontinued) links Rheem PROPH80 T0 RH120-M as a replacement, although the Ruud plug-in with HydroBoost spec sheet dated May 2026 still lists this model. (page opened and read) <https://www.pacesupply.com/Product/RUD80HP120M>

[^pd20]: **Possibly discontinued.** Colmac CxV Series page lists only CxV-7, CxV-15 and CxV-30 ("available with 7, 15, or 30 horsepower compressor configurations") and does not list CxV-5; CxV-7 is the likely successor. (page opened and read) <https://colmacwaterheat.com/all-products-3/hot-water-heat-pumps-4/cxv-series-3/>

[^pd23]: **Possibly discontinued.** The Steffes homepage lists only electric thermal storage heaters and does not mention Origin, and originbysteffes.com could not be opened (expired security certificate); a search snippet of that site says Origin can be paired with multiple heat pump manufacturers, and the Nyle heat pump itself is current on heatwater.com. (page opened and read) <https://originbysteffes.com/our-product/>

[^pd64]: **Possibly discontinued.** Rheem product pages for HPHD-135HNU-483 and HPHD-135VNU-483 (previously indexed by search engines) now return 404 while the HPHD-60 pages remain live; Pace Supply still lists both with no discontinued note. (page opened and read) <https://www.rheem.com/product/rheem-rheem-air-to-water-heat-pump-135k-btu-horizontal-exhaust-hphd-135hnu-483/>

[^pd21]: **Possibly discontinued.** Lochinvar's Air Source Heat Pump Water Heaters page is marked "Series Discontinued" and lists an archived AHP060 spec sheet, although the separate Veritus product page still lists AHP060 with no discontinued label; check which series the qualified product belongs to. (page opened and read) <https://lochinvar.com/products/commercial-heat-pump-water-heaters/air-source-heat-pump-water-heaters>

[^pd22]: **Possibly discontinued.** Lochinvar support page for "AHP350 100" is titled "Series Discontinued: Air Source Heat Pump Water Heaters" with no successor named, although the separate Veritus product page still lists AHP350 with no discontinued label; check which series the qualified product belongs to. (page opened and read) <https://www.lochinvar.com/en_CA/support/air-source-heat-pump-water-heaters-air-source-heat-pump-water-heaters/ahp350-100/100369646.html>
