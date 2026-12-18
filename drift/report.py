"""Generate schema-checked synthetic requests and run Evidently offline."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from evidently import DataDefinition, Dataset, Report
from evidently.presets import DataDriftPreset
from sklearn.model_selection import train_test_split

from src import schema
from src.app.main import Customer, meta
from src.train.train import DATA_FILE

SEED = 38105


def populations():
    source = Path(DATA_FILE)
    if hashlib.sha256(source.read_bytes()).hexdigest()[:12] != meta["data_sha256"]:
        raise ValueError("The local model metadata does not match the training CSV")
    df = schema.validate(pd.read_csv(source))
    reference, held_out = train_test_split(df[schema.FEATURES], test_size=0.2, random_state=42, stratify=df[schema.TARGET])
    rng = np.random.default_rng(SEED)
    current = held_out.copy()
    # Simulate recent acquisition, higher connected-plan prices and more flexible contracts.
    recent = rng.random(len(current)) < 0.65
    current.loc[recent, "tenure_months"] = rng.integers(0, 13, size=recent.sum())
    connected = current["internet_service"] != "none"
    current.loc[connected, "monthly_charges"] = (current.loc[connected, "monthly_charges"] * 1.15).round(2)
    flexible = (current["contract"] != "month-to-month") & (rng.random(len(current)) < 0.5)
    current.loc[flexible, "contract"] = "month-to-month"
    return reference, held_out, current


def validate(frame):
    if set(Customer.model_fields) != set(frame.columns):
        raise ValueError("Model features and POST /predict fields differ")
    return [Customer.model_validate(row, strict=True).model_dump() for row in frame.to_dict("records")]


def main(output: Path):
    reference, held_out, current = populations()
    validate(reference)
    requests = validate(current)
    output.mkdir(parents=True, exist_ok=True)
    reference.to_csv(output / "reference.csv", index=False)
    with (output / "requests.jsonl").open("w", encoding="utf-8") as stream:
        for row in requests:
            print(json.dumps(row, allow_nan=False), file=stream)
    definition = DataDefinition(numerical_columns=schema.NUMERIC, categorical_columns=schema.CATEGORICAL)
    report = Report([DataDriftPreset()])
    snapshot = report.run(
        current_data=Dataset.from_pandas(pd.DataFrame(requests), data_definition=definition),
        reference_data=Dataset.from_pandas(reference.reset_index(drop=True), data_definition=definition),
        name="AI381 | Training inputs vs synthetic prediction requests",
    )
    snapshot.save_html(str(output / "drift.html"))
    results = snapshot.dict()
    (output / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")
    print("Reference rows", len(reference), "Valid requests", len(requests))
    print("Changed fields", (current != held_out).sum().to_dict())
    for name, df in (("Reference", reference), ("Held out", held_out), ("Shifted", current)):
        print(name, df[schema.NUMERIC].mean().round(3).to_dict())
        for col in schema.CATEGORICAL:
            print(col, df[col].value_counts().to_dict())
    for metric in results["metrics"]:
        print(metric["metric_name"], metric["value"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("reports/drift"))
    main(parser.parse_args().out)
