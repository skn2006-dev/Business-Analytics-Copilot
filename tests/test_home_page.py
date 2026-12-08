from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

from modules.data_loader import SUPPORTED_EXTENSIONS


def test_home_summary_metrics_reflect_the_active_dataset():
    app_path = Path(__file__).parents[1] / "streamlit_app.py"
    app = AppTest.from_file(str(app_path), default_timeout=15).run()
    assert not app.exception

    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Total Datasets"] == "0"
    assert metrics["Total Rows"] == "0"
    assert metrics["Supported Formats"] == str(len(SUPPORTED_EXTENSIONS))
    assert len(app.metric) == 3
    assert not app.dataframe
    assert not any(
        "From data to confident decisions" in header.value
        or "A guided analysis workflow" in header.value
        for header in app.subheader
    )

    app.session_state["source_data"] = pd.DataFrame(
        {"region": ["North", "South", "West"], "revenue": [120, 180, 90]}
    )
    app.session_state["source_name"] = "sample.csv"
    app.run()
    assert not app.exception

    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Total Datasets"] == "1"
    assert metrics["Total Rows"] == "3"
    assert any("sample.csv" in markdown.value for markdown in app.markdown)


def test_home_upload_action_opens_dataset_upload():
    app_path = Path(__file__).parents[1] / "streamlit_app.py"
    app = AppTest.from_file(str(app_path), default_timeout=15).run()
    assert not app.exception

    app.button(key="home_start_upload").click().run()

    assert not app.exception
    assert app.title[0].value == "Upload a dataset"
