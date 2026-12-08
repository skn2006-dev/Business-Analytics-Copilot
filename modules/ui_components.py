"""Reusable Streamlit presentation components for the application."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import streamlit as st


PAGE_LABELS = {
    "Dataset Upload": "Upload dataset",
    "Exploratory Data Analysis": "Exploratory data analysis",
}

PAGE_ICONS = {
    "Home": "home",
    "Dataset Upload": "upload_file",
    "Data Overview": "table_chart",
    "Data Quality": "fact_check",
    "Data Cleaning": "cleaning_services",
    "Cleaning Report": "assignment",
    "Exploratory Data Analysis": "monitoring",
    "Statistical Analysis": "query_stats",
    "AI Recommendations": "lightbulb",
    "Business Insights": "insights",
    "Export Results": "download",
}

NAVIGATION_GROUPS = (
    ("Workspace", ("Home", "Dataset Upload", "Data Overview", "Data Quality")),
    (
        "Data analysis",
        (
            "Data Cleaning",
            "Cleaning Report",
            "Exploratory Data Analysis",
            "Statistical Analysis",
        ),
    ),
    ("Intelligence", ("AI Recommendations", "Business Insights")),
    ("Export", ("Export Results",)),
)

TOP_NAVIGATION = (
    ("Overview", "Home"),
    ("Workspace", "Dataset Upload"),
    ("Analysis", "Exploratory Data Analysis"),
    ("Insights", "Business Insights"),
    ("Reports", "Export Results"),
)

DARK_MODE_STYLES = """
:root {
  --bac-bg: #111827;
  --bac-surface: #182235;
  --bac-surface-soft: #1e293b;
  --bac-text: #e5edf7;
  --bac-muted: #a7b5c8;
  --bac-border: #34445c;
  --bac-primary: #2dd4bf;
  --bac-primary-contrast: #102a36;
  color-scheme: dark;
}
.stApp, [data-testid="stAppViewContainer"] { background: var(--bac-bg) !important; color: var(--bac-text); }
[data-testid="stSidebar"] { background: var(--bac-surface) !important; border-right-color: var(--bac-border) !important; }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label,
.stApp [data-testid="stMarkdownContainer"] p,
.stApp h1, .stApp h2, .stApp h3 { color: var(--bac-text); }
.stMetric, [data-testid="stVerticalBlockBorderWrapper"] { background: var(--bac-surface) !important; border-color: var(--bac-border) !important; }
.stApp input, .stApp textarea, .stApp [data-baseweb="select"] > div { background: var(--bac-surface-soft) !important; color: var(--bac-text) !important; border-color: var(--bac-border) !important; }
.stApp [data-testid="stFileUploaderDropzone"] { background: var(--bac-surface-soft) !important; border-color: var(--bac-border) !important; }
.stApp [data-testid="stAlert"] { background: var(--bac-surface-soft); color: var(--bac-text); }
.stApp .stButton > button[kind="primary"] { color: var(--bac-primary-contrast) !important; }
.bac-avatar { background: #243b58; color: #cfe4ff; }
"""


def apply_brand_styles(style_path: Path, *, dark_mode: bool) -> None:
    css = style_path.read_text(encoding="utf-8") if style_path.exists() else ""
    overrides = DARK_MODE_STYLES if dark_mode else ""
    st.markdown(f"<style>{css}\n{overrides}</style>", unsafe_allow_html=True)


def display_page_name(page: str) -> str:
    icon = PAGE_ICONS.get(page, "circle")
    label = PAGE_LABELS.get(page, page)
    return f":material/{icon}: {label}"


def render_top_navigation(
    current_page: str, on_navigate: Callable[[str], None]
) -> None:
    with st.container(key="bac_global_header"):
        brand, tools = st.columns([1.6, 1.4], vertical_alignment="center")
        with brand:
            with st.container(
                horizontal=True,
                vertical_alignment="center",
                gap="small",
                key="bac_brand",
            ):
                st.markdown(":material/analytics:")
                st.markdown("**Business Analytics**  \nCopilot")
        with tools:
            toggle, help_column, avatar = st.columns(
                [1.6, 0.9, 0.5], vertical_alignment="center", gap="small"
            )
            with toggle:
                st.toggle(
                    "Theme",
                    key="ui_dark_mode",
                    help="Switch between light and dark themes.",
                )
            with help_column:
                with st.popover("Help", icon=":material/help_outline:"):
                    st.subheader("How to use your workspace")
                    st.write(
                        "Upload a CSV or Excel file, review its profile and quality checks, "
                        "then select and apply cleaning actions before exploring the results."
                    )
                    st.caption("Your uploaded data remains in this browser session.")
            with avatar:
                st.markdown(
                    '<div class="bac-avatar" aria-label="Business Analytics profile">BA</div>',
                    unsafe_allow_html=True,
                )
        with st.container(key="bac_top_navigation"):
            nav_columns = st.columns(len(TOP_NAVIGATION), gap="small")
            for column, (label, destination) in zip(nav_columns, TOP_NAVIGATION):
                with column:
                    column.button(
                        label,
                        type="primary" if current_page == destination else "tertiary",
                        width="stretch",
                        key=f"topnav_{destination.lower().replace(' ', '_')}",
                        on_click=on_navigate,
                        args=(destination,),
                    )


def render_sidebar_navigation(
    current_page: str,
    pages: Sequence[str],
    has_dataset: bool,
    dataset_name: str | None,
    on_navigate: Callable[[str], None],
    row_count: int = 0,
    column_count: int = 0,
) -> None:
    with st.sidebar:
        with st.container(
            horizontal=True,
            vertical_alignment="center",
            gap="small",
            key="bac_sidebar_brand",
        ):
            st.markdown(":material/analytics:")
            st.markdown("**Business Analytics**  \nCopilot")
        st.caption("Your intelligent data analysis workspace")
        st.markdown('<div class="bac-sidebar-divider"></div>', unsafe_allow_html=True)

        valid_pages = set(pages)
        for group, group_pages in NAVIGATION_GROUPS:
            st.markdown(f'<div class="bac-nav-group">{group}</div>', unsafe_allow_html=True)
            options = [page for page in group_pages if page in valid_pages]
            for page in options:
                st.button(
                    PAGE_LABELS.get(page, page),
                    icon=f":material/{PAGE_ICONS.get(page, 'circle')}:",
                    type="primary" if page == current_page else "tertiary",
                    width="stretch",
                    key=f"side_nav_{page.lower().replace(' ', '_')}",
                    on_click=on_navigate,
                    args=(page,),
                )

        st.markdown('<div class="bac-sidebar-status-label">Dataset status</div>', unsafe_allow_html=True)
        with st.container(border=True, key="bac_dataset_status"):
            if has_dataset:
                st.badge("Dataset ready", icon=":material/check_circle:", color="green")
                st.markdown(f"**{dataset_name or 'Uploaded dataset'}**")
                st.caption(f"{row_count:,} rows · {column_count:,} columns")
            else:
                st.badge("No dataset loaded", icon=":material/cloud_off:", color="gray")
                st.caption("Upload a file to begin your analysis.")


def render_page_intro(
    title: str,
    description: str,
    *,
    eyebrow: str | None = None,
    icon: str | None = None,
) -> None:
    if eyebrow:
        st.markdown(f'<div class="bac-eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
    st.title(title, icon=f":material/{icon}:" if icon else None)
    if description:
        st.markdown(f'<p class="bac-page-description">{description}</p>', unsafe_allow_html=True)


def render_metric_cards(
    metrics: Sequence[tuple[str, str, str | None]], *, columns_per_row: int = 3
) -> None:
    for start in range(0, len(metrics), columns_per_row):
        row_metrics = metrics[start : start + columns_per_row]
        columns = st.columns(len(row_metrics), gap="medium")
        for column, (label, value, help_text) in zip(columns, row_metrics):
            with column:
                with st.container(border=True):
                    st.metric(label, value, help=help_text)


def render_feature_cards(
    cards: Sequence[tuple[str, str, str]], *, columns_per_row: int = 2
) -> None:
    for start in range(0, len(cards), columns_per_row):
        row_cards = cards[start : start + columns_per_row]
        columns = st.columns(len(row_cards), gap="medium")
        for offset, (column, card) in enumerate(zip(columns, row_cards)):
            icon, title, description = card
            with column:
                with st.container(border=True, key=f"bac_feature_card_{start + offset}"):
                    st.markdown(f":material/{icon}:")
                    st.markdown(f"**{title}**")
                    st.caption(description)


def render_text_cards(
    items: Sequence[str],
    *,
    columns_per_row: int = 2,
    key_prefix: str = "text",
) -> None:
    for start in range(0, len(items), columns_per_row):
        row_items = items[start : start + columns_per_row]
        columns = st.columns(len(row_items), gap="medium")
        for index, (column, item) in enumerate(zip(columns, row_items)):
            with column:
                with st.container(
                    border=True,
                    key=f"bac_{key_prefix}_card_{start + index}",
                ):
                    st.write(item)
