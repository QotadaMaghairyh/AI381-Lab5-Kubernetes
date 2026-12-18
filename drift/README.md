# AI381 Lab 5 · Input drift

Download [drift.html](drift.html) and open it locally with JavaScript enabled. Expand a row to compare distributions. The table rounds the three smallest scores to zero. [metrics.json](metrics.json) contains the unrounded Evidently results.

**Evidently flagged 3 of 5 features (60%).** This exceeds the default dataset threshold of 50%. The comparison uses 960 training inputs and 240 synthetic request bodies. No traffic goes to the cluster.

## Reproduce from the repository root

The Codespace has Python 3.12.3 without ensurepip. Use the existing host pip with its `--python` option to install the [pinned dependencies](requirements.txt) into a separate environment.

```bash
df -h . /tmp
venv=$(mktemp -d)/env
/usr/bin/python3.12 -m venv --without-pip "$venv"
python -m pip --python "$venv" install --no-cache-dir pip -r drift/requirements.txt
"$venv/bin/python" -m pip check
# Only a fresh checkout needs local artifacts for the FastAPI module import.
if [ ! -e models/model.joblib ] && [ ! -e models/metadata.json ]; then
  "$venv/bin/python" -m src.train.train
fi
PYTHONHASHSEED=0 EVIDENTLY_DO_NOT_TRACK=1 "$venv/bin/python" -m drift.report
cmp drift/metrics.json reports/drift/metrics.json
```

Use the starter's trusted local model and metadata with the default `MODEL_DIR`. The script checks the training data hash against that metadata. Resolve incomplete or mismatched artifacts before running. The app loads its model on import, even though the script only needs its request schema and metadata.

Outputs go to `reports/drift/` by default. Pass `--out PATH` for another directory. `reference.csv` contains training inputs. Each line in `requests.jsonl` is a complete JSON body for POST `/predict`. The script validates every row with the actual [Customer model](../src/app/main.py) in strict mode. Compare the data and metric files across runs. HTML rendering metadata can vary. The fixed Python hash seed stabilizes category iteration and the last digits of floating-point sums on this environment.

## Population and intervention

[Training](../src/train/train.py) uses `data/churn_v1.csv` (1,200 rows, SHA-256 prefix `8685886ae7ce`). The 1,500-row v2 file uses `monthly_fee` and was outside this model's training data. The script reproduces the stratified 80/20 split with seed 42. The label serves only for stratification. The comparison uses the [five raw model inputs](../src/schema.py), excluding identifiers and labels.

Start from the disjoint holdout so the unchanged features retain natural sampling variation. NumPy's generator uses seed 38105 to simulate a campaign attracting new customers on flexible, more expensive plans.

- Redraw tenure uniformly from 0 through 12 months with probability 0.65. This changed 145 values.
- Raise monthly charges on DSL and fiber plans by 15%, rounded to cents. This changed 190 values.
- Switch each annual or two-year contract to month-to-month with probability 0.5. This changed 61 values.
- Keep support calls and internet service unchanged as controls. Interventions can overlap.

## Feature results

The table shows numeric means and category shares. The middle column of samples shows the original holdout before intervention. Evidently tests training against shifted requests.

| Feature | Training | Holdout | Shifted | Test | p-value | Drift |
|---|---:|---:|---:|---|---:|---|
| tenure_months | 36.292 | 35.729 | 16.442 | KS | 5.75491e-44 | Yes |
| monthly_charges | 66.211 | 66.511 | 75.387 | KS | 4.76342e-8 | Yes |
| support_calls | 1.414 | 1.417 | 1.417 | KS | 0.999999 | No |
| contract (monthly share) | 53.75% | 50.00% | 75.42% | χ² | 1.01113e-10 | Yes |
| internet_service (fiber share) | 42.81% | 46.67% | 46.67% | χ² | 0.286132 | No |

Evidently 0.7.23 selected these tests with the default `DataDriftPreset()` and explicit feature types. The two-sample Kolmogorov–Smirnov test compares empirical cumulative distributions (flag at p ≤ 0.05). Pearson's chi-square test compares counts across **all** categories with expected counts from the training proportions scaled to 240 (p < 0.05). The dataset rule uses the share flagged, ≥ 0.5. No thresholds were tuned.

A p-value measures evidence against equal distributions. Use the summaries and charts to assess the magnitude. Small samples, ties in discrete numeric inputs and multiple unadjusted tests limit inference. Marginal tests can miss changes in relationships. Schema validity alone cannot establish realistic customer combinations. This simulated **input drift** says nothing conclusive about live traffic. Prediction drift would require comparing model output distributions. Establishing degradation requires fresh outcomes and performance measurements such as AUC or F1. The original holdout labels cannot establish outcomes after these interventions.
