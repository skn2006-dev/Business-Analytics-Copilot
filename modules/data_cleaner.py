"""Explicit, auditable cleaning operations performed on a copy of the input."""

from __future__ import annotations

from typing import Any

import pandas as pd
from pandas.api.types import is_numeric_dtype


def _record(
    issue: str,
    column: str,
    affected: int,
    method: str,
    before: object,
    after: object,
    reason: str,
) -> dict[str, object]:
    return {
        "Issue detected": issue,
        "Column": column,
        "Records affected": int(affected),
        "Cleaning method": method,
        "Before value/count": before,
        "After value/count": after,
        "Reason": reason,
    }


def _iqr_bounds(series: pd.Series) -> tuple[float, float] | None:
    values = pd.to_numeric(series, errors="coerce").dropna()
    if values.empty:
        return None
    q1, q3 = values.quantile([0.25, 0.75])
    iqr = q3 - q1
    return float(q1 - 1.5 * iqr), float(q3 + 1.5 * iqr)


def clean_data(
    original: pd.DataFrame, config: dict[str, Any]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply approved operations and return a separate result and an audit log."""
    data = original.copy(deep=True)
    log: list[dict[str, object]] = []

    for column, target in config.get("conversions", {}).items():
        if column not in data:
            continue
        before_type = str(data[column].dtype)
        before = int(data[column].notna().sum())
        if target == "numerical":
            converted = pd.to_numeric(data[column], errors="coerce")
            after_type = str(converted.dtype)
            invalid = int((data[column].notna() & converted.isna()).sum())
            data[column] = converted
            log.append(
                _record(
                    "Incorrect data type",
                    column,
                    before,
                    "Convert to numeric",
                    f"{before_type}; {before} populated values",
                    f"{after_type}; {invalid} values could not be parsed",
                    "The selected text column contains values that look numeric. Unparseable values are retained as missing and counted here.",
                )
            )
        elif target == "date":
            converted = pd.to_datetime(data[column], errors="coerce", format="mixed")
            invalid = int((data[column].notna() & converted.isna()).sum())
            data[column] = converted
            log.append(
                _record(
                    "Incorrect data type",
                    column,
                    before,
                    "Convert to date",
                    f"{before_type}; {before} populated values",
                    f"{converted.dtype}; {invalid} values could not be parsed",
                    "The selected column looks date-like. Values that could not be parsed are counted and become missing.",
                )
            )
        else:
            raise ValueError(f"Unsupported conversion type: {target}")

    for column, action in config.get("text_actions", {}).items():
        if column not in data:
            continue
        original_values = data[column].copy()
        transformed = data[column].map(
            lambda value: value.strip()
            if action.get("trim", True) and isinstance(value, str)
            else value
        )
        case_action = action.get("case", "keep")
        if case_action != "keep":
            if case_action not in {"lower", "upper", "title"}:
                raise ValueError(f"Unsupported text formatting action: {case_action}")
            transform = {
                "lower": str.lower,
                "upper": str.upper,
                "title": str.title,
            }[case_action]
            transformed = transformed.map(
                lambda value: transform(value) if isinstance(value, str) else value
            )
        changed = int(original_values.ne(transformed).fillna(False).sum())
        if changed:
            data[column] = transformed
            methods = []
            if action.get("trim", True):
                methods.append("Trim whitespace")
            if case_action != "keep":
                methods.append(f"Convert case to {case_action}")
            log.append(
                _record(
                    "Inconsistent text",
                    column,
                    changed,
                    " and ".join(methods),
                    f"{changed} values differed",
                    f"{changed} values standardized",
                    "Standardizes selected text formatting while preserving the original values in the uploaded dataset.",
                )
            )

    for column, action in config.get("missing", {}).items():
        if column not in data or action == "leave":
            continue
        missing_count = int(data[column].isna().sum())
        if not missing_count:
            continue
        before = f"{missing_count} missing values"
        if action == "drop_rows":
            data = data.dropna(subset=[column]).copy()
            log.append(
                _record(
                    "Missing values",
                    column,
                    missing_count,
                    "Drop rows missing this value",
                    before,
                    f"{int(data[column].isna().sum())} missing values",
                    "Rows are removed only because this column was explicitly selected for row removal.",
                )
            )
        elif action == "drop_column":
            affected = len(data)
            data = data.drop(columns=[column])
            log.append(
                _record(
                    "Missing values",
                    column,
                    affected,
                    "Drop column",
                    before,
                    "Column removed",
                    "The column was explicitly selected for removal because it contains missing values.",
                )
            )
        else:
            series = data[column]
            if action == "mean":
                if not is_numeric_dtype(series):
                    raise ValueError(f"Mean imputation requires a numeric column: {column}")
                replacement = series.mean()
                method = "Mean imputation"
                reason = "The mean is a simple choice for numeric values without strong skew or influential extremes."
            elif action == "median":
                if not is_numeric_dtype(series):
                    raise ValueError(f"Median imputation requires a numeric column: {column}")
                replacement = series.median()
                method = "Median imputation"
                reason = "The median is less sensitive to extreme values than the mean."
            elif action == "mode":
                modes = series.mode(dropna=True)
                if modes.empty:
                    raise ValueError(f"Cannot calculate a mode for {column}; choose another strategy.")
                replacement = modes.iloc[0]
                method = "Mode imputation"
                reason = "The most frequent observed value fills missing categorical values."
            elif action == "custom":
                replacement = config.get("custom_missing", {}).get(column)
                if replacement is None:
                    raise ValueError(f"Enter a replacement value for {column}.")
                if is_numeric_dtype(series):
                    try:
                        replacement = float(replacement)
                    except (TypeError, ValueError) as exc:
                        raise ValueError(f"Replacement for {column} must be numeric.") from exc
                method = "Custom replacement"
                reason = "Uses the replacement value explicitly entered by the user."
            else:
                raise ValueError(f"Unsupported missing-value strategy: {action}")
            data[column] = series.fillna(replacement)
            log.append(
                _record(
                    "Missing values",
                    column,
                    missing_count,
                    method,
                    before,
                    f"{int(data[column].isna().sum())} missing values",
                    reason,
                )
            )

    if config.get("remove_duplicates", False):
        duplicate_count = int(data.duplicated().sum())
        if duplicate_count:
            before_rows = len(data)
            data = data.drop_duplicates().copy()
            log.append(
                _record(
                    "Duplicate rows",
                    "All columns",
                    duplicate_count,
                    "Remove exact duplicates",
                    f"{before_rows} rows; {duplicate_count} duplicates",
                    f"{len(data)} rows; 0 duplicates",
                    "Exact duplicate records were removed only after the user enabled this operation.",
                )
            )

    for column, action in config.get("outliers", {}).items():
        if column not in data or action == "retain":
            continue
        bounds = _iqr_bounds(data[column])
        if bounds is None:
            continue
        lower, upper = bounds
        values = pd.to_numeric(data[column], errors="coerce")
        mask = values.notna() & ((values < lower) | (values > upper))
        count = int(mask.sum())
        if not count:
            continue
        if action == "cap":
            data[column] = values.clip(lower=lower, upper=upper)
            log.append(
                _record(
                    "Potential outliers (IQR)",
                    column,
                    count,
                    "Cap at 1.5×IQR bounds",
                    f"{count} values outside [{lower:.6g}, {upper:.6g}]",
                    f"{int(((data[column] < lower) | (data[column] > upper)).sum())} values outside bounds",
                    "Limits extreme values to the conventional IQR fences while retaining every row.",
                )
            )
        elif action == "remove":
            before_rows = len(data)
            data = data.loc[~mask].copy()
            log.append(
                _record(
                    "Potential outliers (IQR)",
                    column,
                    before_rows - len(data),
                    "Remove rows outside 1.5×IQR bounds",
                    f"{count} values outside [{lower:.6g}, {upper:.6g}]",
                    f"{len(data)} rows remain",
                    "Rows were removed only because the user explicitly selected removal.",
                )
            )
        else:
            raise ValueError(f"Unsupported outlier action: {action}")

    selected_drops = [column for column in config.get("drop_columns", []) if column in data]
    for column in selected_drops:
        affected = len(data)
        non_missing = int(data[column].notna().sum())
        data = data.drop(columns=[column])
        log.append(
            _record(
                "Irrelevant or identifier column",
                column,
                affected,
                "Drop column",
                f"{non_missing} populated values",
                "Column removed",
                "The column was explicitly selected for removal; possible identifiers are not automatically discarded.",
            )
        )

    report = pd.DataFrame(
        log,
        columns=[
            "Issue detected",
            "Column",
            "Records affected",
            "Cleaning method",
            "Before value/count",
            "After value/count",
            "Reason",
        ],
    )
    return data, report
