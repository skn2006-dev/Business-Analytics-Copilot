"""Business Analytics Copilot — upload, understand, clean, and analyze data."""

from __future__ import annotations

import hashlib
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import streamlit as st

from modules.business_insights import generate_business_insights
from modules.data_cleaner import clean_data
from modules.data_loader import load_dataset
from modules.data_profiler import classify_columns, profile_columns
from modules.data_quality import (
    detect_convertible_columns,
    detect_outliers,
    identify_irrelevant_columns,
    quality_issues,
)
from modules.eda import (
    category_figure,
    correlation_figure,
    distribution_figure,
    scatter_figure,
    time_series_figure,
)
from modules.export_reports import excel_bytes, summary_pdf_bytes
from modules.recommendation_engine import generate_recommendations
from modules.statistical_analysis import (
    correlation_matrix,
    descriptive_statistics,
    explain_distribution,
    seaborn_distribution_figure,
)
from modules.ui_components import (
    apply_brand_styles,
    render_feature_cards,
    render_metric_cards,
    render_page_intro,
    render_sidebar_navigation,
    render_text_cards,
    render_top_navigation,
)


st.set_page_config(
    page_title="Business Analytics Copilot",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="expanded",
)

for key, default in {
    "source_data": None,
    "cleaned_data": None,
    "cleaning_report": pd.DataFrame(),
    "source_name": None,
    "source_size_bytes": 0,
    "source_signature": None,
    "last_chart": None,
    "upload_widget_version": 0,
    "ui_dark_mode": False,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

if "active_page" not in st.session_state:
    st.session_state.active_page = "Home"

PAGES = [
    "Home",
    "Dataset Upload",
    "Data Overview",
    "Data Quality",
    "Data Cleaning",
    "Cleaning Report",
    "Exploratory Data Analysis",
    "Statistical Analysis",
    "AI Recommendations",
    "Business Insights",
    "Export Results",
    "Reports",
]

style_path = Path(__file__).parent / "assets" / "style.css"
apply_brand_styles(style_path, dark_mode=st.session_state.ui_dark_mode)


def current_data() -> pd.DataFrame | None:
    return st.session_state.source_data


def analysis_data() -> pd.DataFrame | None:
    """Prefer a cleaned result after the user applies cleaning."""
    return st.session_state.cleaned_data if st.session_state.cleaned_data is not None else current_data()


def navigate_to_upload() -> None:
    st.session_state["active_page"] = "Dataset Upload"


def navigate_to(page: str) -> None:
    st.session_state["active_page"] = page


def clear_dataset() -> None:
    st.session_state.source_data = None
    st.session_state.cleaned_data = None
    st.session_state.cleaning_report = pd.DataFrame()
    st.session_state.source_name = None
    st.session_state.source_size_bytes = 0
    st.session_state.source_signature = None
    st.session_state.last_chart = None
    st.session_state.upload_widget_version += 1


def quality_snapshot(data: pd.DataFrame) -> dict[str, int]:
    return {
        "Rows": int(len(data)),
        "Columns": int(len(data.columns)),
        "Duplicate rows": int(data.duplicated().sum()),
        "Missing cells": int(data.isna().sum().sum()),
    }


def show_data_required() -> None:
    st.info("Upload a CSV or Excel dataset to unlock this section.")
    st.button(
        "Go to dataset upload",
        on_click=navigate_to_upload,
        icon=":material/upload_file:",
        key="navigate_to_upload",
    )


def render_home() -> None:
    data = current_data()
    hero_copy, preview = st.columns([1.45, 0.9], gap="large", vertical_alignment="center")
    with hero_copy:
        render_page_intro(
            "Turn raw data into meaningful insights.",
            "",
            eyebrow="AI-powered business intelligence",
        )
        st.markdown(
            '<p class="bac-hero-copy">Upload your dataset, discover data quality issues, '
            'automate cleaning, explore trends, and generate actionable business insights '
            'from one intelligent workspace.</p>',
            unsafe_allow_html=True,
        )
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            st.button(
                "Upload dataset",
                icon=":material/upload_file:",
                type="primary",
                on_click=navigate_to_upload,
                key="home_upload",
            )
            st.markdown(
                '<a class="bac-secondary-link" href="#features">Explore features <span>↓</span></a>',
                unsafe_allow_html=True,
            )

    with preview:
        with st.container(border=True, key="bac_workspace_preview"):
            st.markdown('<div class="bac-preview-label">Workspace preview</div>', unsafe_allow_html=True)
            if data is None:
                st.markdown("### Start with your data")
                st.caption("A clear view of your dataset, quality, and next useful questions.")
                st.badge("Ready for a dataset", icon=":material/cloud_upload:", color="blue")
                st.caption("CSV · Excel (.xlsx) · Excel (.xls)")
            else:
                groups = classify_columns(data)
                st.markdown(f"**{st.session_state.source_name}**")
                st.badge("Analysis workspace ready", icon=":material/check_circle:", color="green")
                st.caption("Your dataset is ready to explore.")
                render_metric_cards(
                    [
                        ("Rows", f"{len(data):,}", None),
                        ("Columns", f"{len(data.columns):,}", None),
                        ("Missing values", f"{int(data.isna().sum().sum()):,}", None),
                        ("Duplicates", f"{int(data.duplicated().sum()):,}", None),
                    ],
                    columns_per_row=2,
                )
                st.caption(
                    f"{len(groups['numerical'])} numerical · "
                    f"{len(groups['categorical'])} categorical · "
                    f"{len(groups['date'])} date columns"
                )

    st.markdown('<div id="features"></div>', unsafe_allow_html=True)
    st.subheader("From data to confident decisions")
    render_feature_cards(
        [
            ("table_view", "Smart data profiling", "Understand your dataset through automated summaries and column analysis."),
            ("cleaning_services", "Intelligent data cleaning", "Identify missing values, duplicates, inconsistent data, and outliers."),
            ("monitoring", "Exploratory data analysis", "Discover patterns through interactive charts and statistical analysis."),
            ("auto_awesome", "AI-powered recommendations", "Receive suggestions for KPIs, visualizations, and further analysis."),
        ],
        columns_per_row=4,
    )

    st.subheader("A guided analysis workflow")
    workflow = [
        ("Upload", "Bring in a CSV or Excel workbook."),
        ("Profile", "Understand the fields and data quality."),
        ("Clean", "Choose and approve every change."),
        ("Analyze", "Explore statistics and interactive charts."),
        ("Discover", "Review evidence-based insights and export."),
    ]
    steps = st.columns(5, gap="small")
    for index, (column, (title, description)) in enumerate(zip(steps, workflow), start=1):
        with column:
            with st.container(key=f"bac_workflow_step_{index}"):
                st.markdown(f'<span class="bac-step-number">{index}</span>', unsafe_allow_html=True)
                st.markdown(f"**{title}**")
                st.caption(description)

    if data is not None:
        st.subheader("Your latest dataset")
        st.caption("The original upload stays unchanged while cleaning creates a separate working copy.")
        st.dataframe(
            data.head(8),
            hide_index=True,
            alt="A preview of the first eight records in the current dataset",
        )


def render_upload() -> None:
    render_page_intro(
        "Upload a dataset",
        "Bring your data into a private, session-based workspace. The original upload is never changed by cleaning actions.",
        eyebrow="Data workspace",
        icon="upload_file",
    )
    st.caption("Supported formats: CSV, Excel workbook (.xlsx), and legacy Excel (.xls).")
    uploader_key = f"dataset_upload_{st.session_state.upload_widget_version}"
    with st.container(border=True, key="bac_upload_area"):
        st.markdown("### :material/cloud_upload: Drop a file to begin")
        st.write("Drag a file into the upload area or browse your device.")
        uploaded = st.file_uploader(
            "Choose a CSV or Excel file",
            type=["csv", "xlsx", "xls"],
            help="Files are processed in memory and remain available while this session is active.",
            key=uploader_key,
        )
    if uploaded is not None:
        payload = uploaded.getvalue()
        signature = hashlib.sha256(payload).hexdigest()
        if signature != st.session_state.source_signature:
            try:
                data = load_dataset(payload, uploaded.name)
            except ValueError as exc:
                previous = (
                    f" The previously loaded dataset ({st.session_state.source_name}) remains active."
                    if current_data() is not None
                    else ""
                )
                st.error(f"{exc}{previous}", icon=":material/error:")
            else:
                st.session_state.source_data = data
                st.session_state.cleaned_data = None
                st.session_state.cleaning_report = pd.DataFrame()
                st.session_state.source_name = uploaded.name
                st.session_state.source_size_bytes = len(payload)
                st.session_state.source_signature = signature
                st.session_state.last_chart = None
                st.success("Dataset uploaded and validated.")

    data = current_data()
    if data is None:
        st.info("No dataset loaded yet. Choose a file above to start your analysis.")
        return
    groups = classify_columns(data)
    if uploaded is not None:
        st.caption(
            f"Loaded dataset size: {st.session_state.source_size_bytes / (1024 * 1024):.2f} MB. "
            "Large workbooks may require substantially more memory while loading."
        )
    st.subheader("Dataset summary")
    render_metric_cards(
        [
            ("Rows", f"{len(data):,}", None),
            ("Columns", f"{len(data.columns):,}", None),
            ("Missing values", f"{int(data.isna().sum().sum()):,}", None),
            ("Duplicate records", f"{int(data.duplicated().sum()):,}", None),
            ("Numerical columns", str(len(groups["numerical"])), None),
            ("Categorical columns", str(len(groups["categorical"])), None),
        ],
        columns_per_row=3,
    )
    with st.container(border=True):
        st.markdown(f"**{st.session_state.source_name}**")
        st.caption(
            f"{st.session_state.source_size_bytes / (1024 * 1024):.2f} MB · "
            f"{len(data):,} records · {len(data.columns):,} fields"
        )
        st.progress(100, text="Dataset ready")
        st.dataframe(
            data.head(10),
            hide_index=True,
            alt="Preview of the first ten uploaded records",
        )
    st.button(
        "Remove current dataset",
        icon=":material/delete_outline:",
        type="secondary",
        on_click=clear_dataset,
        help="Clears the uploaded data, cleaned copy, and cleaning report from this session.",
        key="remove_current_dataset",
    )


def render_overview(data: pd.DataFrame) -> None:
    render_page_intro(
        "Data overview",
        "A concise profile of the rows, fields, data types, and quality signals in your current dataset.",
        eyebrow="Workspace overview",
        icon="table_chart",
    )
    groups = classify_columns(data)
    missing_count = int(data.isna().sum().sum())
    render_metric_cards(
        [
            ("Total rows", f"{len(data):,}", None),
            ("Total columns", f"{len(data.columns):,}", None),
            ("Missing values", f"{missing_count:,}", None),
            ("Duplicate records", f"{int(data.duplicated().sum()):,}", None),
            ("Numerical columns", str(len(groups["numerical"])), None),
            ("Categorical columns", str(len(groups["categorical"])), None),
        ],
        columns_per_row=3,
    )

    left, right = st.columns(2, gap="medium")
    type_counts = pd.DataFrame(
        {
            "Data type": ["Numerical", "Categorical", "Date", "Text"],
            "Columns": [
                len(groups["numerical"]),
                len(groups["categorical"]),
                len(groups["date"]),
                len(groups["text"]),
            ],
        }
    )
    with left:
        with st.container(border=True):
            st.subheader("Column type distribution")
            type_figure = px.bar(
                type_counts.loc[type_counts["Columns"] > 0],
                x="Data type",
                y="Columns",
                color="Data type",
                title="Detected fields by type",
                color_discrete_sequence=["#0D9488", "#2563EB", "#172B4D", "#64748B"],
            )
            type_figure.update_layout(
                template="plotly_white",
                showlegend=False,
                margin=dict(l=12, r=12, t=48, b=12),
            )
            if type_counts["Columns"].sum():
                st.plotly_chart(
                    type_figure,
                    width="stretch",
                    alt="Number of numerical, categorical, date, and text columns",
                )
            else:
                st.caption("No columns are available to classify.")
    with right:
        with st.container(border=True):
            st.subheader("Missing value summary")
            missing = (
                data.isna()
                .sum()
                .rename("Missing values")
                .loc[lambda values: values > 0]
                .sort_values(ascending=False)
                .rename_axis("Column")
                .reset_index()
            )
            if missing.empty:
                st.success("No missing cells were detected.")
            else:
                st.dataframe(
                    missing,
                    hide_index=True,
                    alt="Columns with missing-value counts, sorted from highest to lowest",
                )

    with st.container(border=True):
        st.subheader("Column profile")
        st.dataframe(
            profile_columns(data),
            hide_index=True,
            alt="Statistics and detected data types for every dataset column",
        )
    with st.container(border=True):
        st.subheader("Dataset preview")
        st.dataframe(
            data.head(10),
            hide_index=True,
            alt="First ten records in the current dataset",
        )


def render_quality(data: pd.DataFrame) -> None:
    render_page_intro(
        "Data quality",
        "Review detected issues before cleaning. These checks are diagnostic only; the original upload is not modified.",
        eyebrow="Quality review",
        icon="fact_check",
    )
    issues = quality_issues(data)
    outliers = detect_outliers(data)
    suggestions = identify_irrelevant_columns(data)
    formatting_count = int(
        issues["Issue"].isin(["Leading/trailing spaces", "Inconsistent capitalization"]).sum()
    ) if not issues.empty else 0
    type_count = int(issues["Issue"].eq("Possible type conversion").sum()) if not issues.empty else 0
    render_metric_cards(
        [
            ("Missing cells", f"{int(data.isna().sum().sum()):,}", "Count of missing values across all columns"),
            ("Duplicate records", f"{int(data.duplicated().sum()):,}", "Exact duplicate rows"),
            ("Outlier columns", f"{len(outliers):,}", "Numeric columns with potential outliers"),
            ("Type warnings", f"{type_count:,}", "Text columns that look numeric or date-like"),
            ("Formatting flags", f"{formatting_count:,}", "Whitespace or capitalization patterns"),
            ("Constant columns", f"{len(suggestions['constant']):,}", "Columns with one observed value"),
        ],
        columns_per_row=3,
    )
    if issues.empty:
        st.success("The selected checks found no common data-quality issues.")
    else:
        with st.container(border=True):
            st.subheader("Detected issues")
            st.dataframe(
                issues,
                hide_index=True,
                alt="Detected data-quality issues and their observed affected-record counts",
            )
    left, right = st.columns(2, gap="medium")
    with left:
        with st.container(border=True):
            st.subheader("Potential numerical outliers")
            if outliers.empty:
                st.caption("No IQR or Z-score outlier counts were detected.")
            else:
                st.dataframe(
                    outliers,
                    hide_index=True,
                    alt="IQR and Z-score outlier counts by numerical column",
                )
            st.caption("Outlier rules are screening tools. Review the data before choosing a treatment.")
    with right:
        with st.container(border=True):
            st.subheader("Columns to review")
            st.markdown("**Constant columns**")
            st.caption(", ".join(map(str, suggestions["constant"])) or "None detected")
            st.markdown("**Possible identifiers**")
            st.caption(", ".join(map(str, suggestions["possible_id"])) or "None detected")
            st.caption("Column removal is always a user-approved action.")


def render_cleaning(data: pd.DataFrame) -> None:
    render_page_intro(
        "Data cleaning",
        "Select each operation deliberately. Cleaning starts from the original upload and creates a separate working copy.",
        eyebrow="Review and approve",
        icon="cleaning_services",
    )
    quality = quality_snapshot(data)
    render_metric_cards(
        [
            ("Source rows", f"{quality['Rows']:,}", None),
            ("Source columns", f"{quality['Columns']:,}", None),
            ("Missing cells", f"{quality['Missing cells']:,}", None),
            ("Exact duplicates", f"{quality['Duplicate rows']:,}", None),
        ],
        columns_per_row=4,
    )
    st.info("No operation is applied until you submit this form. Outliers and identifier-like columns stay unchanged by default.")
    groups = classify_columns(data)
    missing_columns = [column for column in data.columns if data[column].isna().any()]
    convertible = detect_convertible_columns(data)
    outliers = detect_outliers(data)
    irrelevant = identify_irrelevant_columns(data)
    text_columns = [
        column for column in data.columns
        if data[column].dtype == object or isinstance(data[column].dtype, pd.StringDtype)
    ]

    with st.form("cleaning_form", border=True):
        st.subheader("Missing values")
        missing_actions: dict[str, str] = {}
        custom_values: dict[str, str] = {}
        if not missing_columns:
            st.caption("No missing values detected.")
        for index, column in enumerate(missing_columns):
            numeric = column in groups["numerical"]
            options = ["Leave unchanged", "Drop rows", "Drop column"]
            if numeric:
                options.extend(["Mean", "Median", "Custom value"])
            else:
                options.extend(["Mode", "Custom value"])
            choice = st.selectbox(
                f"{column} · {int(data[column].isna().sum()):,} missing",
                options,
                key=f"missing_strategy_{index}",
            )
            mapping = {
                "Leave unchanged": "leave",
                "Drop rows": "drop_rows",
                "Drop column": "drop_column",
                "Mean": "mean",
                "Median": "median",
                "Mode": "mode",
                "Custom value": "custom",
            }
            missing_actions[column] = mapping[choice]
            if choice == "Custom value":
                custom_values[column] = st.text_input(
                    f"Replacement for {column}",
                    key=f"missing_custom_{index}",
                )

        st.subheader("Text formatting")
        text_actions: dict[str, dict[str, object]] = {}
        for index, column in enumerate(text_columns):
            with st.expander(f"Format {column}", expanded=False):
                trim = st.checkbox("Trim leading and trailing spaces", key=f"trim_{index}")
                case = st.selectbox(
                    "Capitalization",
                    ["Keep as-is", "Lowercase", "Uppercase", "Title case"],
                    key=f"case_{index}",
                )
                case_value = {
                    "Keep as-is": "keep",
                    "Lowercase": "lower",
                    "Uppercase": "upper",
                    "Title case": "title",
                }[case]
                if trim or case_value != "keep":
                    text_actions[column] = {"trim": trim, "case": case_value}
        if not text_columns:
            st.caption("No text columns need formatting.")

        st.subheader("Data types")
        numeric_candidates = convertible["numerical"]
        date_candidates = convertible["date"]
        numeric_conversions = st.multiselect(
            "Convert number-like text columns",
            numeric_candidates,
            key="numeric_conversions",
        )
        date_conversions = st.multiselect(
            "Convert date-like columns",
            date_candidates,
            key="date_conversions",
        )

        st.subheader("Duplicates and outliers")
        remove_duplicates = st.checkbox("Remove exact duplicate rows", key="remove_duplicates")
        outlier_actions: dict[str, str] = {}
        for index, row in enumerate(outliers.to_dict("records")):
            column = str(row["Column"])
            choice = st.selectbox(
                f"{column} · {int(row['IQR outliers']):,} IQR outliers",
                ["Retain", "Cap at IQR bounds", "Remove affected rows"],
                key=f"outlier_action_{index}",
            )
            outlier_actions[column] = {
                "Retain": "retain",
                "Cap at IQR bounds": "cap",
                "Remove affected rows": "remove",
            }[choice]
        if outliers.empty:
            st.caption("No numerical outlier candidates are available.")

        st.subheader("Constant and possible ID columns")
        candidate_columns = list(dict.fromkeys(irrelevant["constant"] + irrelevant["possible_id"]))
        drop_columns = st.multiselect(
            "Select columns to remove (none selected by default)",
            candidate_columns,
            key="drop_irrelevant_columns",
        )
        st.caption("Identifier-like columns may be important for joining records; review before removing.")

        submitted = st.form_submit_button(
            "Apply selected cleaning",
            type="primary",
            icon=":material/check:",
        )

    if submitted:
        conversions = {column: "numerical" for column in numeric_conversions}
        conversions.update({column: "date" for column in date_conversions})
        config = {
            "missing": missing_actions,
            "custom_missing": custom_values,
            "text_actions": text_actions,
            "conversions": conversions,
            "remove_duplicates": remove_duplicates,
            "outliers": outlier_actions,
            "drop_columns": drop_columns,
        }
        try:
            cleaned, report = clean_data(data, config)
        except ValueError as exc:
            st.error(str(exc), icon=":material/error:")
        else:
            st.session_state.cleaned_data = cleaned
            st.session_state.cleaning_report = report
            st.success(
                f"Cleaning applied to a copy: {len(cleaned):,} rows and "
                f"{len(cleaned.columns):,} columns. The original remains unchanged."
            )
            if report.empty:
                st.info("No selected operations changed the dataset.")
            else:
                st.dataframe(
                    report,
                    hide_index=True,
                    alt="Audit report of cleaning actions and affected records",
                )


def render_cleaning_report(original: pd.DataFrame) -> None:
    render_page_intro(
        "Cleaning report",
        "A transparent audit of the selected operations, with source and cleaned data-quality counts side by side.",
        eyebrow="Change history",
        icon="assignment",
    )
    cleaned = st.session_state.cleaned_data
    report = st.session_state.cleaning_report
    if cleaned is None:
        st.info("No cleaning has been applied yet. Review actions on the Data cleaning page first.")
        return

    before = quality_snapshot(original)
    after = quality_snapshot(cleaned)
    st.subheader("Before and after")
    columns = st.columns(4)
    for column, metric in zip(columns, ["Rows", "Columns", "Duplicate rows", "Missing cells"]):
        with column:
            delta = after[metric] - before[metric]
            with st.container(border=True):
                st.metric(metric, f"{after[metric]:,}", delta=f"{delta:+,} vs source")
                st.caption(f"Original: {before[metric]:,}")
    st.subheader("Cleaning activity report")
    if report.empty:
        st.info("The run completed without changing values, rows, or columns.")
    else:
        with st.container(border=True):
            st.dataframe(
                report,
                hide_index=True,
                alt="Detailed cleaning report including method, reason, and before-and-after counts",
            )


def render_eda(data: pd.DataFrame) -> None:
    render_page_intro(
        "Exploratory data analysis",
        "Choose a visualization and explore the patterns in the columns you select.",
        eyebrow="Explore your data",
        icon="monitoring",
    )
    groups = classify_columns(data)
    chart_types = ["Numerical distribution", "Category frequency", "Scatter plot", "Correlation heatmap", "Time trend"]
    with st.container(border=True):
        chart_type = st.selectbox("Visualization", chart_types, key="eda_chart_type")
    figure = None

    if chart_type == "Numerical distribution":
        if groups["numerical"]:
            column = st.selectbox("Numerical column", groups["numerical"], key="eda_distribution_column")
            style = st.selectbox("Distribution view", ["Histogram", "Box plot"], key="eda_distribution_style")
            figure = distribution_figure(data, column, style)
        else:
            st.info("No numerical columns are available for a distribution plot.")
    elif chart_type == "Category frequency":
        options = groups["categorical"] + groups["text"]
        if options:
            column = st.selectbox("Category or text column", options, key="eda_category_column")
            limit = st.slider("Number of categories to show", 5, 50, 20, key="eda_category_limit")
            figure = category_figure(data, column, limit)
        else:
            st.info("No categorical or text columns are available.")
    elif chart_type == "Scatter plot":
        if len(groups["numerical"]) >= 2:
            x_column = st.selectbox("Horizontal axis", groups["numerical"], key="eda_scatter_x")
            y_options = [column for column in groups["numerical"] if column != x_column]
            y_column = st.selectbox("Vertical axis", y_options, key="eda_scatter_y")
            color_options = ["No grouping"] + groups["categorical"]
            color = st.selectbox("Color by category", color_options, key="eda_scatter_color")
            figure = scatter_figure(
                data,
                x_column,
                y_column,
                None if color == "No grouping" else color,
            )
        else:
            st.info("A scatter plot needs at least two numerical columns.")
    elif chart_type == "Correlation heatmap":
        figure = correlation_figure(data, groups["numerical"])
        if figure is None:
            st.info("A correlation heatmap needs at least two numerical columns.")
    else:
        if groups["date"] and groups["numerical"]:
            date_column = st.selectbox("Date column", groups["date"], key="eda_date_column")
            value_column = st.selectbox("Measure", groups["numerical"], key="eda_time_value")
            frequency = st.selectbox("Time grouping", ["Month", "Year", "Day"], key="eda_time_frequency")
            figure = time_series_figure(data, date_column, value_column, frequency)
        else:
            st.info("A time trend needs at least one date column and one numerical column.")

    if figure is not None:
        dark_mode = bool(st.session_state.ui_dark_mode)
        figure.update_layout(
            template="plotly_dark" if dark_mode else "plotly_white",
            paper_bgcolor="#182235" if dark_mode else "#FFFFFF",
            plot_bgcolor="#182235" if dark_mode else "#FFFFFF",
            font_color="#E5EDF7" if dark_mode else "#1E293B",
        )
        st.session_state.last_chart = figure
        with st.container(border=True, key="bac_eda_chart_panel"):
            st.plotly_chart(
                figure,
                width="stretch",
                theme=None if dark_mode else "streamlit",
                key="eda_plot",
                alt=f"Interactive {chart_type.lower()} based on the selected dataset columns",
            )
            try:
                png = figure.to_image(format="png")
            except (ValueError, RuntimeError, ImportError) as exc:
                st.caption(f"PNG export is unavailable in this environment: {exc}")
            else:
                st.download_button(
                    "Download this chart as PNG",
                    data=png,
                    file_name="business_analytics_chart.png",
                    mime="image/png",
                    icon=":material/download:",
                )


def render_statistics(data: pd.DataFrame) -> None:
    render_page_intro(
        "Statistical analysis",
        "Review descriptive measures, explore linear relationships, and understand distribution shape.",
        eyebrow="Statistical analysis",
        icon="query_stats",
    )
    st.subheader("Descriptive statistics")
    stats = descriptive_statistics(data)
    with st.container(border=True):
        st.dataframe(
            stats,
            hide_index=True,
            alt="Descriptive statistics for each dataset column",
        )
    numeric = classify_columns(data)["numerical"]
    matrix = correlation_matrix(data)
    with st.container(border=True):
        st.subheader("Correlation analysis")
        if matrix.empty:
            st.caption("At least two numerical columns are needed to calculate correlations.")
        else:
            st.dataframe(
                matrix,
                alt="Pearson correlation coefficients between numerical columns",
            )
            st.caption("Correlation measures linear association; it does not establish cause and effect.")
    if numeric:
        with st.container(border=True):
            st.subheader("Distribution analysis")
            column = st.selectbox("Numerical column", numeric, key="statistics_distribution_column")
            st.info(explain_distribution(data, column))
            figure = seaborn_distribution_figure(data, column)
            if figure is not None:
                if st.session_state.ui_dark_mode:
                    figure.patch.set_facecolor("#182235")
                    axis = figure.axes[0]
                    axis.set_facecolor("#182235")
                    axis.tick_params(colors="#E5EDF7")
                    axis.xaxis.label.set_color("#E5EDF7")
                    axis.yaxis.label.set_color("#E5EDF7")
                    axis.title.set_color("#E5EDF7")
                st.pyplot(
                    figure,
                    alt=f"Observed distribution and density of {column}",
                )
                plt.close(figure)


def render_recommendations(data: pd.DataFrame) -> None:
    render_page_intro(
        "AI recommendations",
        "A practical analysis guide based on the columns, data types, and values in your dataset.",
        eyebrow="Intelligence",
        icon="lightbulb",
    )
    st.caption(
        "These suggestions are generated from observed column names, data types, and values. "
        "They are heuristics, not conclusions from an external AI service."
    )
    recommendations = generate_recommendations(data)
    sections = [
        ("Recommended KPIs", "kpis", "monitoring"),
        ("Important comparisons", "comparisons", "compare_arrows"),
        ("Suggested visualizations", "charts", "bar_chart"),
        ("Relationships to investigate", "relationships", "hub"),
        ("Statistical techniques", "techniques", "query_stats"),
        ("Potential observations to validate", "potential_insights", "visibility"),
    ]
    for title, key, icon in sections:
        st.subheader(title, icon=f":material/{icon}:")
        render_text_cards(
            recommendations[key],
            columns_per_row=2,
            key_prefix=f"recommendation_{key}",
        )
    st.subheader("Questions you can ask about your data", icon=":material/forum:")
    render_text_cards(
        recommendations["questions"],
        columns_per_row=2,
        key_prefix="questions",
    )


def render_insights(data: pd.DataFrame) -> None:
    render_page_intro(
        "Business insights",
        "Observed patterns and supporting metrics, calculated from the active dataset.",
        eyebrow="Intelligence",
        icon="insights",
    )
    st.caption(
        "Every statement below is calculated from this dataset. Correlation is descriptive "
        "and must not be interpreted as causation."
    )
    render_text_cards(
        generate_business_insights(data),
        columns_per_row=2,
        key_prefix="insight",
    )


def render_exports(original: pd.DataFrame, *, page: str = "Export Results") -> None:
    render_page_intro(
        "Reports" if page == "Reports" else "Export results",
        "Download the current analysis outputs for sharing, presentation, or further work.",
        eyebrow="Reports",
        icon="download",
    )
    cleaned = st.session_state.cleaned_data
    report = st.session_state.cleaning_report
    export_data = cleaned if cleaned is not None else original
    st.caption(
        "Exports use the cleaned copy when one exists; otherwise they use the uploaded dataset."
    )

    downloads: list[tuple[str, str, str, bytes, str, str]] = [
        (
            "table_chart",
            "Cleaned dataset · CSV",
            "Comma-separated data for spreadsheets and downstream tools.",
            export_data.to_csv(index=False).encode("utf-8-sig"),
            "text/csv",
            "cleaned_dataset.csv",
        ),
        (
            "grid_on",
            "Cleaned dataset · Excel",
            "An Excel workbook ready to review or share.",
            excel_bytes(export_data),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "cleaned_dataset.xlsx",
        ),
        (
            "data_object",
            "Data profile · CSV",
            "Column types, missingness, unique counts, and applicable statistics.",
            profile_columns(export_data).to_csv(index=False).encode("utf-8-sig"),
            "text/csv",
            "data_profile.csv",
        ),
        (
            "assignment",
            "Cleaning activity · CSV",
            "Methods, counts, and reasons from the latest cleaning run.",
            report.to_csv(index=False).encode("utf-8-sig"),
            "text/csv",
            "cleaning_activity_report.csv",
        ),
    ]
    try:
        pdf = summary_pdf_bytes(
            st.session_state.source_name or "uploaded dataset",
            original,
            export_data,
            generate_business_insights(export_data),
            report,
        )
    except RuntimeError as exc:
        st.warning(str(exc))
    else:
        downloads.append(
            (
                "picture_as_pdf",
                "Analysis summary · PDF",
                "A concise report with observed insights and cleaning activity.",
                pdf,
                "application/pdf",
                "analysis_summary.pdf",
            )
        )

    if st.session_state.last_chart is not None:
        try:
            chart_png = st.session_state.last_chart.to_image(format="png")
        except (ValueError, RuntimeError, ImportError) as exc:
            st.caption(f"Chart PNG is unavailable: {exc}")
        else:
            downloads.append(
                (
                    "image",
                    "Chart image · PNG",
                    "The most recently viewed interactive chart as an image.",
                    chart_png,
                    "image/png",
                    "analysis_chart.png",
                )
            )

    for start in range(0, len(downloads), 2):
        row_downloads = downloads[start : start + 2]
        columns = st.columns(len(row_downloads), gap="medium")
        for offset, (column, item) in enumerate(zip(columns, row_downloads)):
            icon, title, description, file_data, mime_type, file_name = item
            with column:
                with st.container(border=True, key=f"bac_export_card_{start + offset}"):
                    st.markdown(f":material/{icon}:")
                    st.subheader(title)
                    st.caption(description)
                    st.download_button(
                        f"Download {file_name}",
                        data=file_data,
                        file_name=file_name,
                        mime=mime_type,
                        icon=":material/download:",
                        width="stretch",
                        key=f"download_{start + offset}",
                    )


page = st.session_state.active_page
render_top_navigation(page, navigate_to)
render_sidebar_navigation(
    page,
    PAGES,
    current_data() is not None,
    st.session_state.source_name,
    navigate_to,
    len(current_data()) if current_data() is not None else 0,
    len(current_data().columns) if current_data() is not None else 0,
)

if page == "Home":
    render_home()
elif page == "Dataset Upload":
    render_upload()
else:
    source = current_data()
    if source is None:
        show_data_required()
    elif page == "Data Overview":
        render_overview(analysis_data())
    elif page == "Data Quality":
        render_quality(current_data())
    elif page == "Data Cleaning":
        render_cleaning(current_data())
    elif page == "Cleaning Report":
        render_cleaning_report(current_data())
    elif page == "Exploratory Data Analysis":
        render_eda(analysis_data())
    elif page == "Statistical Analysis":
        render_statistics(analysis_data())
    elif page == "AI Recommendations":
        render_recommendations(analysis_data())
    elif page == "Business Insights":
        render_insights(analysis_data())
    elif page in {"Export Results", "Reports"}:
        render_exports(current_data(), page=page)
