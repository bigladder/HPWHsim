# Matching HPWHsim presets to qualified products

These scripts assign each heat pump water heater on the NEEA qualified products lists, and in the SOW-003 basic models file, to at most one HPWHsim preset. They write `test/models_json/hpwh_qpl_matches.md` (and its PDF) and `scripts/python/metrics/metrics_config.yaml`. The rules are described in the methodology section of `hpwh_qpl_matches.md`. The reasons for them, a summary of the results and the remaining manual work are in [`NOTES.md`](NOTES.md).

## Inputs

- `data/qpl_residential.csv`, `data/qpl_commercial_records.csv`: text extracted with `pdftotext -raw` from the residential list (updated 8/17/26) and the commercial list (updated 09/22/2026).
- `data/energystar_water_heaters_2026-12-16.csv`: the 13 fields `match_qpl.py` reads from <https://data.energystar.gov/resource/pbpq-swnu.json?$limit=5000>, downloaded December 16, 2026. To refresh it, download that address and run `python trim_energystar.py <download>.json data/energystar_water_heaters_<date>.csv`.
- `data/crossref_commercial.csv`: manufacturer documents comparing commercial units sold under several brands.
- `data/recheck/*_out.csv`: December 2026 research on whether each listed model is still sold.
- `text/header.md`, `text/possibly_discontinued_step.md`: the document's introduction and methodology.
- `C:/Projects/SOW-003_HPWH_rating_study/dt_NEEA_basic_models.csv`.
- The `try-nyle-mp` branch, for `models.json`, the preset JSON files and `src/HPWHpresets.cc`.
- `build/test/metrics_all/summary.csv`: simulated draw profiles from `measure_metrics.py` run on every residential equipment preset.

## Commands

Run from this directory, writing intermediate files to `out/`:

```
python build_inventory.py ../../.. try-nyle-mp ../../../build/test/metrics_all/summary.csv out/preset_inventory.csv
python match_qpl.py out/preset_inventory.csv data/qpl_residential.csv C:/Projects/SOW-003_HPWH_rating_study/dt_NEEA_basic_models.csv data/qpl_commercial_records.csv data/energystar_water_heaters_2026-12-16.csv data/crossref_commercial.csv out
python write_matches_md.py out text/header.md text/possibly_discontinued_step.md data/recheck ../../../test/models_json/hpwh_qpl_matches.md
python make_metrics_yaml.py out out/preset_inventory.csv C:/Projects/SOW-003_HPWH_rating_study/dt_NEEA_basic_models.csv data/recheck ../metrics/metrics_config.yaml
python md_to_html.py ../../../test/models_json/hpwh_qpl_matches.md out/matches.html
```

Print `out/matches.html` to PDF in landscape (for example, `msedge --headless --no-pdf-header-footer --print-to-pdf=...`).

`match_qpl.py` also writes `ambiguous.csv`, `lineage_undetermined.csv`, `presets_without_units.csv` and `source_issues.csv` to `out/`.
