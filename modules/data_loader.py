"""Dataset loading and validation."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def load_dataset(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """Load a CSV or Excel file and validate its tabular shape."""
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError("Choose a CSV, XLSX, or XLS file.")
    if not file_bytes:
        raise ValueError("The uploaded file is empty.")

    try:
        if suffix == ".csv":
            try:
                data = pd.read_csv(BytesIO(file_bytes), encoding="utf-8-sig", low_memory=False)
            except UnicodeDecodeError:
                data = pd.read_csv(BytesIO(file_bytes), encoding="cp1252", low_memory=False)
        else:
            data = pd.read_excel(BytesIO(file_bytes), engine="openpyxl" if suffix == ".xlsx" else None)
    except MemoryError as exc:
        raise ValueError(
            "The file exceeds available memory. Try exporting a smaller CSV or removing unused rows and columns."
        ) from exc
    except ImportError as exc:
        raise ValueError(
            "This Excel format needs an additional reader. Install the project requirements and try again."
        ) from exc
    except (OSError, ValueError, UnicodeError, pd.errors.ParserError) as exc:
        raise ValueError(f"Could not read {filename}: {exc}") from exc

    if data.empty and len(data.columns) == 0:
        raise ValueError("The file does not contain a header row or columns.")
    if len(data.columns) == 0:
        raise ValueError("The file does not contain any columns.")
    if data.empty:
        raise ValueError("The file contains column names but no data records.")
    if data.columns.duplicated().any():
        duplicates = data.columns[data.columns.duplicated()].astype(str).tolist()
        raise ValueError(
            "Column names must be unique before analysis. Repeated names: "
            + ", ".join(duplicates)
        )
    return data
