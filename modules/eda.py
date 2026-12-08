"""Interactive EDA chart builders using Plotly."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def distribution_figure(data: pd.DataFrame, column: str, chart_type: str) -> go.Figure:
    """Build a histogram or box plot for a selected numerical column."""
    if chart_type == "Box plot":
        figure = px.box(data, y=column, points="outliers", title=f"Distribution of {column}")
    else:
        figure = px.histogram(data, x=column, nbins=30, title=f"Distribution of {column}")
    figure.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=55, b=20))
    return figure


def category_figure(data: pd.DataFrame, column: str, limit: int = 20) -> go.Figure:
    """Plot the most frequent categories, including missing values as a category."""
    counts = (
        data[column]
        .astype("string")
        .fillna("(Missing)")
        .value_counts()
        .head(limit)
        .rename_axis("Category")
        .reset_index(name="Records")
    )
    figure = px.bar(
        counts.sort_values("Records"),
        x="Records",
        y="Category",
        orientation="h",
        title=f"Most frequent values in {column}",
    )
    figure.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=55, b=20))
    return figure


def scatter_figure(
    data: pd.DataFrame, x_column: str, y_column: str, color_column: str | None = None
) -> go.Figure:
    """Build a numerical scatter plot, sampling very large datasets for responsiveness."""
    plotted = data
    if len(plotted) > 50_000:
        plotted = plotted.sample(n=50_000, random_state=42)
    figure = px.scatter(
        plotted,
        x=x_column,
        y=y_column,
        color=color_column if color_column else None,
        title=f"{y_column} compared with {x_column}",
        opacity=0.7,
    )
    figure.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=55, b=20))
    return figure


def correlation_figure(data: pd.DataFrame, columns: list[str]) -> go.Figure | None:
    """Build a correlation heatmap when at least two numeric columns are available."""
    numeric = data[columns].select_dtypes(include="number")
    if numeric.shape[1] < 2:
        return None
    figure = px.imshow(
        numeric.corr(),
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title="Numerical correlation",
        aspect="auto",
    )
    figure.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=55, b=20))
    return figure


def time_series_figure(
    data: pd.DataFrame, date_column: str, value_column: str, frequency: str
) -> go.Figure:
    """Aggregate a numerical measure by the selected time frequency."""
    frame = data[[date_column, value_column]].copy()
    frame[date_column] = pd.to_datetime(frame[date_column], errors="coerce", format="mixed")
    frame[value_column] = pd.to_numeric(frame[value_column], errors="coerce")
    frame = frame.dropna()
    if frame.empty:
        return px.line(title="No valid date and numeric pairs are available")
    freq_code = {"Day": "D", "Month": "MS", "Year": "YS"}[frequency]
    grouped = (
        frame.set_index(date_column)[value_column]
        .resample(freq_code)
        .sum()
        .rename("Total")
        .reset_index()
    )
    figure = px.line(
        grouped,
        x=date_column,
        y="Total",
        markers=True,
        title=f"{frequency} total {value_column}",
    )
    figure.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=55, b=20))
    return figure
