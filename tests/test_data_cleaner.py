import pandas as pd
import pytest

from modules.data_cleaner import clean_data
from modules.data_loader import load_dataset
from modules.data_profiler import profile_columns
from modules.data_quality import detect_outliers, identify_irrelevant_columns
from modules.export_reports import excel_bytes
from modules.business_insights import generate_business_insights


def test_cleaning_preserves_source_and_reports_missing_and_duplicates():
    source = pd.DataFrame(
        {
            "age": [20.0, None, 30.0, 30.0],
            "group": [" A ", "B", "B", "B"],
        }
    )
    snapshot = source.copy(deep=True)

    cleaned, report = clean_data(
        source,
        {
            "missing": {"age": "median"},
            "remove_duplicates": True,
            "text_actions": {"group": {"trim": True, "case": "keep"}},
        },
    )

    pd.testing.assert_frame_equal(source, snapshot)
    assert cleaned["age"].isna().sum() == 0
    assert cleaned["group"].tolist() == ["A", "B"]
    assert len(cleaned) == 2
    assert report["Records affected"].sum() == 4
    assert set(report["Issue detected"]) == {"Missing values", "Inconsistent text", "Duplicate rows"}


def test_custom_replacement_and_drop_rows_use_real_affected_counts():
    source = pd.DataFrame({"score": [1.0, None, 3.0], "team": ["x", None, "y"]})

    cleaned, report = clean_data(
        source,
        {
            "missing": {"score": "custom", "team": "drop_rows"},
            "custom_missing": {"score": "2.5"},
        },
    )

    assert cleaned["score"].tolist() == [1.0, 3.0]
    assert len(cleaned) == 2
    score_row = report.loc[report["Column"] == "score"].iloc[0]
    team_row = report.loc[report["Column"] == "team"].iloc[0]
    assert score_row["Records affected"] == 1
    assert team_row["Records affected"] == 1


def test_invalid_numeric_replacement_fails_explicitly():
    source = pd.DataFrame({"score": [1.0, None]})
    with pytest.raises(ValueError, match="must be numeric"):
        clean_data(
            source,
            {"missing": {"score": "custom"}, "custom_missing": {"score": "unknown"}},
        )


def test_outlier_retained_by_default_and_only_removed_when_selected():
    source = pd.DataFrame({"value": [1, 2, 2, 3, 100]})

    retained, retained_report = clean_data(source, {"outliers": {"value": "retain"}})
    removed, removed_report = clean_data(source, {"outliers": {"value": "remove"}})

    assert retained.equals(source)
    assert retained_report.empty
    assert len(removed) == 4
    assert removed_report.iloc[0]["Records affected"] == 1


def test_outlier_capping_and_user_selected_type_conversions_are_audited():
    source = pd.DataFrame(
        {
            "value": [1, 2, 2, 3, 100],
            "numeric_text": ["1.5", "2.5", "3.5", "4.5", "5.5"],
            "date_text": ["2025-01-01", "2025-02-01", "2025-03-01", "2025-04-01", "2025-05-01"],
        }
    )

    cleaned, report = clean_data(
        source,
        {
            "conversions": {"numeric_text": "numerical", "date_text": "date"},
            "outliers": {"value": "cap"},
        },
    )

    assert pd.api.types.is_numeric_dtype(cleaned["numeric_text"])
    assert pd.api.types.is_datetime64_any_dtype(cleaned["date_text"])
    assert cleaned["value"].max() < 100
    assert len(cleaned) == len(source)
    assert report["Records affected"].sum() == 11


def test_column_profile_and_irrelevant_column_candidates_are_observed():
    data = pd.DataFrame({"constant": [7, 7, None], "record_id": [1, 2, 3]})

    profile = profile_columns(data)
    suggestions = identify_irrelevant_columns(data)

    assert profile.loc[profile["Column name"] == "constant", "Unique values"].iloc[0] == 1
    assert suggestions["constant"] == ["constant"]
    assert "record_id" in suggestions["possible_id"]
    assert detect_outliers(data).empty


def test_business_insights_use_observed_group_means_and_time_periods():
    data = pd.DataFrame(
        {
            "date": ["2025-01-01", "2025-01-15", "2025-02-01", "2025-02-15"],
            "category": ["A", "B", "A", "B"],
            "amount": [10, 30, 20, 50],
        }
    )

    insights = generate_business_insights(data)

    assert any("Average amount is highest" in insight for insight in insights)
    assert any("Monthly amount total changed" in insight for insight in insights)
    assert any("does not establish a cause" in insight for insight in insights)


def test_csv_loader_rejects_empty_or_unsupported_files():
    with pytest.raises(ValueError, match="Choose a CSV"):
        load_dataset(b"a,b\n1,2\n", "data.json")
    with pytest.raises(ValueError, match="empty"):
        load_dataset(b"", "data.csv")
    with pytest.raises(ValueError, match="no data records"):
        load_dataset(b"column_a,column_b\n", "headers_only.csv")


def test_excel_export_round_trips_through_the_dataset_loader():
    source = pd.DataFrame({"category": ["A", "B"], "amount": [10.5, 20.0]})

    loaded = load_dataset(excel_bytes(source), "analysis.xlsx")

    pd.testing.assert_frame_equal(loaded, source)

