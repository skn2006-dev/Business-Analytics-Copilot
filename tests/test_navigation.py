from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest


def test_reports_navigation_opens_existing_exports_page():
    app_path = Path(__file__).parents[1] / "streamlit_app.py"
    app = AppTest.from_file(str(app_path), default_timeout=15)
    app.session_state["source_data"] = pd.DataFrame(
        {"team": ["North", "South"], "revenue": [120, 180]}
    )
    app.session_state["source_name"] = "sample.csv"
    app.run()
    assert not app.exception

    app.button(key="side_nav_reports").click().run()

    assert not app.exception
    assert app.title[0].value == "Reports"
    assert any("Exports use the cleaned copy" in caption.value for caption in app.caption)
