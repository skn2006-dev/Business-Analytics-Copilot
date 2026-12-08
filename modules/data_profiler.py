"""Dataset type detection and column-level profiling."""

from __future__ import annotations

import pandas as pd
from pandas.api.types import (
    is_bool_dtype,
    is_datetime64_any_dtype,
    is_numeric_dtype,
)


def _looks_like_date(series: pd.Series) -> bool:
    values = series.dropna()
    if values.empty or is_numeric_dtype(series):
        return False
    sample = values.astype(str).head(10_000)
    parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
    return bool(parsed.notna().mean() >= 0.8 and parsed.nunique() > 1)


def classify_columns(data: pd.DataFrame) -> dict[str, list[str]]:
    """Classify columns as numerical, categorical, date, or free-text."""
    groups: dict[str, list[str]] = {
        "numerical": [],
        "categorical": [],
        "date": [],
        "text": [],
    }
    for column in data.columns:
        series = data[column]
        if is_datetime64_any_dtype(series) or _looks_like_date(series):
            groups["date"].append(column)
        elif is_numeric_dtype(series) and not is_bool_dtype(series):
            groups["numerical"].append(column)
        elif is_bool_dtype(series):
            groups["categorical"].append(column)
        else:
            non_missing = int(series.notna().sum())
            unique_count = int(series.nunique(dropna=True))
            if non_missing and unique_count > max(50, non_missing * 0.5):
                groups["text"].append(column)
            else:
                groups["categorical"].append(column)
    return groups


def profile_columns(data: pd.DataFrame) -> pd.DataFrame:
    """Return descriptive statistics for each column where they apply."""
    result: list[dict[str, object]] = []
    for column in data.columns:
        series = data[column]
        non_missing = series.dropna()
        row: dict[str, object] = {
            "Column name": column,
            "Data type": str(series.dtype),
            "Missing count": int(series.isna().sum()),
            "Missing percentage": (
                round(float(series.isna().mean() * 100), 2) if len(series) else 0.0
            ),
            "Unique values": int(series.nunique(dropna=True)),
            "Mean": None,
            "Median": None,
            "Minimum": None,
            "Maximum": None,
            "Standard deviation": None,
        }
        if is_numeric_dtype(series) and not is_bool_dtype(series) and not non_missing.empty:
            values = pd.to_numeric(non_missing, errors="coerce").dropna()
            if not values.empty:
                row.update(
                    {
                        "Mean": float(values.mean()),
                        "Median": float(values.median()),
                        "Minimum": float(values.min()),
                        "Maximum": float(values.max()),
                        "Standard deviation": (
                            float(values.std()) if len(values) > 1 else 0.0
                        ),
                    }
                )
        elif not non_missing.empty and (
            is_datetime64_any_dtype(series) or _looks_like_date(series)
        ):
            dates = (
                non_missing
                if is_datetime64_any_dtype(series)
                else pd.to_datetime(non_missing, errors="coerce", format="mixed")
            ).dropna()
            if not dates.empty:
                row["Minimum"] = dates.min()
                row["Maximum"] = dates.max()
        result.append(row)
    return pd.DataFrame(result)
