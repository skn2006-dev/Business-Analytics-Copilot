"""Data quality checks that report evidence without changing the source data."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
from pandas.api.types import is_numeric_dtype

from modules.data_profiler import classify_columns


def detect_convertible_columns(data: pd.DataFrame) -> dict[str, list[str]]:
    """Find text columns that appear safely convertible to numbers or dates."""
    candidates: dict[str, list[str]] = {"numerical": [], "date": []}
    for column in data.columns:
        series = data[column]
        if is_numeric_dtype(series) or not series.notna().any():
            continue
        values = series.dropna().astype(str).str.strip()
        numeric = pd.to_numeric(values, errors="coerce")
        if len(values) and numeric.notna().mean() >= 0.8:
            candidates["numerical"].append(column)
            continue
        parsed = pd.to_datetime(values.head(10_000), errors="coerce", format="mixed")
        if len(parsed) and parsed.notna().mean() >= 0.8 and parsed.nunique() > 1:
            candidates["date"].append(column)
    return candidates


def detect_outliers(data: pd.DataFrame) -> pd.DataFrame:
    """Calculate IQR and absolute Z-score outlier counts for numeric columns."""
    records: list[dict[str, object]] = []
    numeric_columns = classify_columns(data)["numerical"]
    for column in numeric_columns:
        values = pd.to_numeric(data[column], errors="coerce").dropna()
        if len(values) < 4:
            continue
        q1, q3 = values.quantile([0.25, 0.75])
        iqr = q3 - q1
        iqr_count = int(((values < q1 - 1.5 * iqr) | (values > q3 + 1.5 * iqr)).sum())
        std = float(values.std())
        z_count = (
            int((np.abs((values - values.mean()) / std) > 3).sum()) if std > 0 else 0
        )
        if iqr_count or z_count:
            records.append(
                {
                    "Column": column,
                    "IQR outliers": iqr_count,
                    "Z-score outliers (|z| > 3)": z_count,
                    "Rows analyzed": len(values),
                }
            )
    return pd.DataFrame(
        records,
        columns=["Column", "IQR outliers", "Z-score outliers (|z| > 3)", "Rows analyzed"],
    )


def identify_irrelevant_columns(data: pd.DataFrame) -> dict[str, list[str]]:
    """Suggest constant and possible identifier columns; never remove them."""
    constants: list[str] = []
    identifiers: list[str] = []
    for column in data.columns:
        series = data[column]
        populated = series.dropna()
        if populated.empty:
            continue
        unique_count = int(populated.nunique())
        if unique_count <= 1:
            constants.append(column)
            continue
        normalized = re.sub(r"[^a-z0-9]+", "_", str(column).strip().lower())
        name_suggests_id = bool(re.search(r"(^|_)(id|key|identifier|uuid)($|_)", normalized))
        mostly_unique = unique_count / len(populated) >= 0.95
        if name_suggests_id or mostly_unique:
            identifiers.append(column)
    return {"constant": constants, "possible_id": identifiers}


def quality_issues(data: pd.DataFrame) -> pd.DataFrame:
    """Summarize missingness, duplicates, formatting, conversion, and outliers."""
    rows: list[dict[str, object]] = []

    def add(issue: str, column: str, count: int, detail: str) -> None:
        rows.append(
            {
                "Issue": issue,
                "Column": column,
                "Affected records": count,
                "Detail": detail,
            }
        )

    for column in data.columns:
        series = data[column]
        missing = int(series.isna().sum())
        if missing:
            add("Missing values", str(column), missing, f"{missing / max(len(data), 1):.1%} of rows")
        if series.dtype == object or isinstance(series.dtype, pd.StringDtype):
            text = series.dropna().astype(str)
            trimmed = text.str.strip()
            whitespace_count = int(text.ne(trimmed).sum())
            if whitespace_count:
                add("Leading/trailing spaces", str(column), whitespace_count, "Text values include surrounding whitespace")
            lowered = trimmed.str.lower()
            inconsistent_groups = int((lowered.value_counts() > 1).sum())
            case_variants = int(
                sum(max(len(set(group)), 0) for _, group in trimmed.groupby(lowered))
            )
            if inconsistent_groups and case_variants > inconsistent_groups:
                add(
                    "Inconsistent capitalization",
                    str(column),
                    case_variants - inconsistent_groups,
                    "Values differ only by letter case",
                )

    duplicates = int(data.duplicated().sum())
    if duplicates:
        add("Duplicate rows", "All columns", duplicates, "Exact duplicate records")

    for kind, columns in detect_convertible_columns(data).items():
        for column in columns:
            add(
                "Possible type conversion",
                column,
                int(data[column].notna().sum()),
                f"Text values look convertible to {kind}",
            )

    for record in detect_outliers(data).to_dict("records"):
        count = int(record["IQR outliers"])
        if count:
            add("Potential outliers (IQR)", str(record["Column"]), count, "Review before choosing a treatment")

    for category, columns in identify_irrelevant_columns(data).items():
        for column in columns:
            add(
                "Constant column" if category == "constant" else "Possible identifier",
                column,
                int(data[column].notna().sum()),
                "Review relevance; removal requires user approval",
            )
    return pd.DataFrame(rows, columns=["Issue", "Column", "Affected records", "Detail"])
