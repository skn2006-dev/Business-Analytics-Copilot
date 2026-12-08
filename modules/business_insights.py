"""Evidence-based summaries derived from the loaded dataset."""

from __future__ import annotations

import pandas as pd
from pandas.api.types import is_numeric_dtype

from modules.data_profiler import classify_columns
from modules.statistical_analysis import correlation_matrix


def generate_business_insights(data: pd.DataFrame) -> list[str]:
    """Generate concise insights with supporting values and no causal claims."""
    insights: list[str] = []
    if data.empty:
        return ["The dataset has no rows to summarize."]

    duplicate_count = int(data.duplicated().sum())
    missing_columns = data.isna().sum()
    if missing_columns.sum():
        worst_column = str(missing_columns.idxmax())
        worst_count = int(missing_columns.max())
        insights.append(
            f"{worst_column} has the most missing entries: {worst_count:,} "
            f"of {len(data):,} rows ({worst_count / len(data):.1%})."
        )
    else:
        insights.append("No missing cells were found in the uploaded dataset.")
    if duplicate_count:
        insights.append(f"{duplicate_count:,} exact duplicate rows were detected.")
    else:
        insights.append("No exact duplicate rows were detected.")

    groups = classify_columns(data)
    for column in groups["categorical"][:3]:
        counts = data[column].value_counts(dropna=False)
        if not counts.empty:
            value = "(Missing)" if pd.isna(counts.index[0]) else str(counts.index[0])
            insights.append(
                f"The most frequent {column} value is “{value}” "
                f"({int(counts.iloc[0]):,} of {len(data):,} rows, {counts.iloc[0] / len(data):.1%})."
            )

    for metric in groups["numerical"][:2]:
        for category in groups["categorical"][:2]:
            grouped = data.groupby(category, dropna=False)[metric].agg(["mean", "count"]).dropna()
            if grouped.empty:
                continue
            highest = grouped["mean"].idxmax()
            lowest = grouped["mean"].idxmin()
            high_label = "(Missing)" if pd.isna(highest) else str(highest)
            low_label = "(Missing)" if pd.isna(lowest) else str(lowest)
            insights.append(
                f"Average {metric} is highest for {category} = “{high_label}” "
                f"({grouped.loc[highest, 'mean']:,.4g}, n={int(grouped.loc[highest, 'count']):,}) "
                f"and lowest for {category} = “{low_label}” "
                f"({grouped.loc[lowest, 'mean']:,.4g}, n={int(grouped.loc[lowest, 'count']):,}). "
                "This is a descriptive comparison, not evidence that the category caused the difference."
            )

    if groups["date"] and groups["numerical"]:
        date_column = groups["date"][0]
        measure = groups["numerical"][0]
        dated = pd.DataFrame(
            {
                "date": pd.to_datetime(data[date_column], errors="coerce", format="mixed"),
                "value": pd.to_numeric(data[measure], errors="coerce"),
            }
        ).dropna()
        if not dated.empty:
            dated["period"] = dated["date"].dt.to_period("M")
            monthly = dated.groupby("period")["value"].sum().sort_index()
            if len(monthly) > 1:
                first_period, last_period = monthly.index[0], monthly.index[-1]
                first_total, last_total = float(monthly.iloc[0]), float(monthly.iloc[-1])
                if first_total:
                    change = (last_total - first_total) / abs(first_total) * 100
                    comparison = f"{change:+.1f}%"
                else:
                    comparison = "not calculated because the first period total is zero"
                insights.append(
                    f"Monthly {measure} total changed from {first_total:,.4g} in {first_period} "
                    f"to {last_total:,.4g} in {last_period} ({comparison}); this compares the "
                    "observed endpoints and does not establish a cause."
                )

    for column in groups["numerical"][:4]:
        values = pd.to_numeric(data[column], errors="coerce").dropna()
        if values.empty:
            continue
        maximum_index = values.idxmax()
        minimum_index = values.idxmin()
        insights.append(
            f"{column} ranges from {values.min():,.4g} to {values.max():,.4g}; "
            f"mean {values.mean():,.4g}, median {values.median():,.4g} "
            f"({len(values):,} non-missing observations)."
        )
        if values.nunique() > 1:
            insights.append(
                f"The highest observed {column} is {values.loc[maximum_index]:,.4g}; "
                f"the lowest is {values.loc[minimum_index]:,.4g}."
            )

    correlations = correlation_matrix(data)
    if not correlations.empty:
        for left_index, left in enumerate(correlations.columns):
            for right in correlations.columns[left_index + 1 :]:
                value = correlations.loc[left, right]
                if pd.notna(value) and abs(float(value)) >= 0.7:
                    direction = "positive" if value > 0 else "negative"
                    insights.append(
                        f"{left} and {right} have a strong {direction} linear correlation "
                        f"(Pearson r = {value:.2f}). Correlation does not establish causation."
                    )

    return insights or ["No notable patterns could be calculated from the available values."]
