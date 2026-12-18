"""Write the ENERGY STAR water heater fields read by match_qpl.py from a downloaded JSON file to a CSV file."""

import csv
import json
import sys

FIELDS = [
    "brand_name",
    "model_number",
    "fuel",
    "date_available_on_market",
    "draw_pattern",
    "storage_volume_gallons",
    "first_hour_rating_gallons",
    "uniform_energy_factor_uef",
    "electric_input_kw",
    "tank_height_inches",
    "tank_diameter_inches",
    "recovery_efficiency",
    "heat_pump_type",
]

json_path, csv_path = sys.argv[1:3]
records = json.load(open(json_path, encoding="utf-8"))
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(records)
print(len(records), "records written")
