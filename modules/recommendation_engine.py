"""Heuristic, data-driven suggestions for follow-up analysis."""

from __future__ import annotations

import re

import pandas as pd

from modules.data_profiler import classify_columns


def _label_kind(column: str) -> str | None:
    name = re.sub(r"[^a-z0-9]+", " ", column.lower())
    patterns = {
        "amount": r"\b(amount|sales|revenue|profit|cost|price|spend|value|balance|income)\b",
        "quantity": r"\b(quantity|qty|units|volume|count|number)\b",
        "rating": r"\b(rating|score|satisfaction|stars)\b",
    }
    return next((kind for kind, pattern in patterns.items() if re.search(pattern, name)), None)


def generate_recommendations(data: pd.DataFrame) -> dict[str, list[str]]:
    """Create suggestions strictly from the uploaded columns and observed data."""
    groups = classify_columns(data)
    numeric = groups["numerical"]
    categories = groups["categorical"]
    dates = groups["date"]
    text = groups["text"]
    measures = [column for column in numeric if _label_kind(str(column))]
    selected_measures = measures or numeric[:3]

    kpis = [
        f"Average {column} ({data[column].mean():,.4g})"
        for column in selected_measures
        if data[column].notna().any()
    ]
    if numeric:
        kpis.extend(
            [
                f"Median {numeric[0]} ({data[numeric[0]].median():,.4g})",
                f"Range of {numeric[0]} ({data[numeric[0]].min():,.4g} to {data[numeric[0]].max():,.4g})",
            ]
        )
    if not kpis:
        kpis.append("Record count and missing-value rate by column")

    comparisons: list[str] = []
    for measure in selected_measures:
        for category in categories[:3]:
            grouped = data.groupby(category, dropna=False)[measure].mean().dropna()
            if not grouped.empty:
                comparisons.append(f"Compare average {measure} across {category}")
        if dates:
            comparisons.append(f"Track {measure} over {dates[0]}")

    charts: list[str] = []
    if numeric:
        charts.append(f"Histogram and box plot for {numeric[0]}")
        if len(numeric) > 1:
            charts.append(f"Scatter plot of {numeric[0]} versus {numeric[1]}")
            charts.append("Correlation heatmap for numerical columns")
    if categories:
        charts.append(f"Frequency chart for {categories[0]}")
    if dates and numeric:
        charts.append(f"Time-series chart of {numeric[0]} by {dates[0]}")

    questions: list[str] = []
    if numeric and categories:
        questions.append(f"How does {numeric[0]} vary across {categories[0]}?")
    if dates and numeric:
        questions.append(f"How has {numeric[0]} changed over time in {dates[0]}?")
    if len(numeric) > 1:
        questions.append(f"Are {numeric[0]} and {numeric[1]} associated?")
    if categories:
        questions.append(f"Which values occur most often in {categories[0]}?")
    if numeric:
        questions.append(f"Which records have the highest and lowest {numeric[0]}?")
    questions.append("Which columns have the most missing data, and does missingness cluster by row?")

    techniques = ["Descriptive statistics and frequency analysis"]
    if len(numeric) > 1:
        techniques.append("Pearson correlation for linear associations between numeric columns")
    if numeric and categories:
        techniques.append("Grouped summaries; consider a t-test or ANOVA only when the study design supports it")
    if dates and numeric:
        techniques.append("Time aggregation and period-over-period comparison")
    if text:
        techniques.append("Review high-cardinality text fields before grouping or modeling")

    relationships = []
    for measure in selected_measures:
        for category in categories[:3]:
            relationships.append(f"{measure} by {category}")
        if dates:
            relationships.append(f"{measure} over {dates[0]}")
    if not relationships and len(numeric) > 1:
        relationships.append(f"{numeric[0]} compared with {numeric[1]}")

    insights: list[str] = []
    if numeric:
        insights.append(
            f"Inspect the observed spread of {numeric[0]} (minimum {data[numeric[0]].min():,.4g}, "
            f"maximum {data[numeric[0]].max():,.4g}); check outliers before interpreting averages."
        )
    if categories:
        top = data[categories[0]].value_counts(dropna=False).head(1)
        if not top.empty:
            insights.append(
                f"The most frequent value in {categories[0]} is {top.index[0]!s} "
                f"({int(top.iloc[0]):,} records)."
            )

    return {
        "kpis": kpis,
        "comparisons": comparisons or ["Compare row counts and missingness across the available columns"],
        "charts": charts or ["Bar chart of row counts or column-level missingness"],
        "questions": questions,
        "techniques": techniques,
        "relationships": relationships or ["Review missingness and category frequencies"],
        "potential_insights": insights or ["Review observed category frequencies and missing-value patterns."],
    }
