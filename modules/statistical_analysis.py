"""Descriptive statistics and correlation calculations."""

from __future__ import annotations

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pandas.api.types import is_numeric_dtype


def descriptive_statistics(data: pd.DataFrame) -> pd.DataFrame:
    """Calculate numeric summaries and modes for all columns."""
    rows: list[dict[str, object]] = []
    for column in data.columns:
        values = data[column].dropna()
        mode_values = values.mode(dropna=True) if not values.empty else pd.Series(dtype=object)
        row: dict[str, object] = {
            "Column": column,
            "Count": int(values.size),
            "Missing": int(data[column].isna().sum()),
            "Mean": None,
            "Median": None,
            "Mode": ", ".join(map(str, mode_values.head(3).tolist())) if not mode_values.empty else None,
            "Standard deviation": None,
            "Variance": None,
            "Minimum": None,
            "Maximum": None,
        }
        if is_numeric_dtype(data[column]) and values.size:
            row.update(
                {
                    "Mean": float(values.mean()),
                    "Median": float(values.median()),
                    "Standard deviation": float(values.std()) if values.size > 1 else 0.0,
                    "Variance": float(values.var()) if values.size > 1 else 0.0,
                    "Minimum": float(values.min()),
                    "Maximum": float(values.max()),
                }
            )
        rows.append(row)
    return pd.DataFrame(rows)


def correlation_matrix(data: pd.DataFrame) -> pd.DataFrame:
    """Return pairwise Pearson correlations for numeric columns."""
    numeric = data.select_dtypes(include="number")
    if numeric.shape[1] < 2:
        return pd.DataFrame()
    return numeric.corr(method="pearson")


def explain_distribution(data: pd.DataFrame, column: str) -> str:
    """Describe a numeric distribution using its actual summary statistics."""
    values = pd.to_numeric(data[column], errors="coerce").dropna()
    if values.empty:
        return f"{column} has no usable numeric observations."
    mean = float(values.mean())
    median = float(values.median())
    skew = float(values.skew()) if len(values) > 2 else 0.0
    shape = "roughly symmetric" if abs(skew) < 0.5 else (
        "right-skewed" if skew > 0 else "left-skewed"
    )
    return (
        f"{column} has {len(values):,} numeric observations. Its mean is {mean:,.4g} "
        f"and its median is {median:,.4g}; the distribution is {shape} "
        f"(skewness {skew:.2f})."
    )


def seaborn_distribution_figure(data: pd.DataFrame, column: str) -> plt.Figure | None:
    """Create a statistical histogram with a KDE when the sample supports it."""
    values = pd.to_numeric(data[column], errors="coerce").dropna()
    if values.empty:
        return None
    figure, axis = plt.subplots(figsize=(8, 4))
    sns.histplot(
        values,
        bins="auto",
        kde=values.size > 2 and values.nunique() > 1,
        color="#0F766E",
        ax=axis,
    )
    axis.set(title=f"Observed distribution of {column}", xlabel=column, ylabel="Records")
    figure.tight_layout()
    return figure
