# /// script
# dependencies = ["pyyaml"]
# ///
#
# uv run measure_metrics.py metrics_config.yaml
#
# Calls `hpwh measure' for each model and test in a YAML configuration file.
# Results are written to <output_dir>/<model>/<test>, and the ratings are collected in <output_dir>/summary.csv.
# Ratings are rounded to 4 decimal places. When units are configured, <output_dir>/report.csv repeats each
# unit's fields with the ratings of its model.
#
# Configuration entries (relative paths are resolved from the location of the configuration file):
#   build_dir     CMake build directory containing the hpwh executable
#   output_dir    directory for results, created if needed
#   tests         (optional) any of "UEF", "E50", "E95", "CCE"; all by default
#   draw_profile  (optional) "Very Small", "Low", "Medium", "High", or "auto" (default) to use the first-hour rating
#   models        list of JSON model files; each file stem names the results
#   units         (optional) list of mappings, one per piece of equipment; "model" names the file stem of the
#                 model it is tested with, or is null, and every other field is copied to report.csv

import csv
import json
import math
import subprocess
import sys
from pathlib import Path

import yaml

TESTS = ["UEF", "E50", "E95", "CCE"]
DRAW_PROFILES = ["auto", "Very Small", "Low", "Medium", "High"]
TIMEOUT_S = 600
DECIMAL_PLACES = 4


def check_choice(value, choices, description):
    """Raise an error if a configuration value is not one of the choices."""
    if value not in choices:
        raise ValueError(f"Invalid {description} '{value}'; expected one of {', '.join(choices)}.")


def load_config(config_filepath):
    """Read and validate a configuration file, filling in defaults and resolving paths."""
    config_dir = config_filepath.resolve().parent
    config = yaml.safe_load(config_filepath.read_text(encoding="utf-8"))

    for key in ["build_dir", "output_dir", "models"]:
        if key not in config:
            raise ValueError(f"Missing configuration entry '{key}'.")
    config["build_dir"] = config_dir / config["build_dir"]
    config["output_dir"] = config_dir / config["output_dir"]

    config["models"] = [config_dir / filepath for filepath in config["models"]]

    config.setdefault("tests", TESTS)
    for test in config["tests"]:
        check_choice(test, TESTS, "test")

    config.setdefault("draw_profile", "auto")
    check_choice(config["draw_profile"], DRAW_PROFILES, "draw_profile")

    names = [model.stem for model in config["models"]]
    if len(set(names)) != len(names):
        raise ValueError("Model file names must be unique.")

    config.setdefault("units", [])
    for unit in config["units"]:
        if unit.get("model") not in [None, *names]:
            raise ValueError(f"Unit model '{unit['model']}' is not a configured model file stem.")

    return config


def find_app(build_dir):
    """Return the most recently built hpwh executable in a build directory."""
    app_dir = build_dir / "src" / "hpwh"
    candidates = [
        app_dir / config_dir / filename
        for config_dir in ["", "Release", "RelWithDebInfo", "MinSizeRel", "Debug"]
        for filename in ["hpwh", "hpwh.exe"]
    ]
    apps = [path for path in candidates if path.is_file()]
    if not apps:
        raise FileNotFoundError(f"No hpwh executable found in {app_dir}.")
    return max(apps, key=lambda path: path.stat().st_mtime).resolve()


def measure(app, model, test, draw_profile, output_dir):
    """Run one test on one model and return the rating and draw-profile designation."""
    output_dir.mkdir(parents=True, exist_ok=True)
    results_filepath = output_dir / "results.json"
    results_filepath.unlink(missing_ok=True)

    command = [str(app), "measure", "-s", "JSON", "-f", str(model), "-c", test, "-d", str(output_dir), "-r", "results"]
    if draw_profile != "auto":
        command += ["-p", draw_profile]

    result = subprocess.run(command, capture_output=True, text=True, check=False, timeout=TIMEOUT_S)
    if result.returncode != 0 or not results_filepath.is_file():
        message = (result.stdout + result.stderr).strip()
        raise RuntimeError(message or f"hpwh exited with code {result.returncode}")

    try:
        results = json.loads(results_filepath.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise RuntimeError(f"{results_filepath} is not valid JSON ({error}).") from error
    section, key = ("cce", "CCE") if test == "CCE" else ("24_hr_test", "EF")
    try:
        rating, designation = results[section][key], results[section]["designation"]
    except (KeyError, TypeError) as error:
        raise RuntimeError(f"{results_filepath} has no '{section}' rating ({error!r}).") from error
    if not isinstance(rating, (int, float)) or not math.isfinite(rating):
        raise RuntimeError(f"{results_filepath} has a non-numeric '{section}' rating: {rating!r}.")
    return round(rating, DECIMAL_PLACES), designation


def measure_metrics(config_filepath):
    """Run all configured tests, write the summary, and return the number of failed tests."""
    config = load_config(config_filepath)
    app = find_app(config["build_dir"])
    output_dir = config["output_dir"].resolve()
    print(f"Using {app}")

    n_failed = 0
    rows = []
    for model in config["models"]:
        row = {"model": model.stem}
        for test in config["tests"]:
            try:
                row[test], row["draw_profile"] = measure(
                    app, model, test, config["draw_profile"], output_dir / model.stem / test
                )
                print(f"{model.stem} {test}: {row[test]:.4f}")
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                n_failed += 1
                print(f"{model.stem} {test}: FAILED: {error}", file=sys.stderr)
        rows.append(row)

    output_dir.mkdir(parents=True, exist_ok=True)
    summary_filepath = output_dir / "summary.csv"
    with open(summary_filepath, "w", newline="", encoding="utf-8") as summary_file:
        writer = csv.DictWriter(summary_file, ["model", "draw_profile", *config["tests"]])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {summary_filepath}")

    if config["units"]:
        ratings = {row["model"]: row for row in rows}
        fields = list(dict.fromkeys(key for unit in config["units"] for key in unit))
        fields += [key for key in ["draw_profile", *config["tests"]] if key not in fields]
        report_filepath = output_dir / "report.csv"
        with open(report_filepath, "w", newline="", encoding="utf-8") as report_file:
            writer = csv.DictWriter(report_file, fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows({**ratings.get(unit.get("model"), {}), **unit} for unit in config["units"])
        print(f"Wrote {report_filepath}")
    return n_failed


# main
if __name__ == "__main__":
    if len(sys.argv) != 2:  # noqa: PLR2004
        sys.exit("usage: measure_metrics.py <configuration file>")
    try:
        sys.exit(1 if measure_metrics(Path(sys.argv[1])) else 0)
    except (OSError, ValueError) as error:
        sys.exit(f"Error: {error}")
