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
    "Reports": "description",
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
    ("Export", ("Export Results", "Reports")),
)

TOP_NAVIGATION = (
    ("Overview", "Home"),
    ("Workspace", "Dataset Upload"),
    ("Analysis", "Exploratory Data Analysis"),
    ("Insights", "Business Insights"),
    ("Reports", "Reports"),
)

DARK_MODE_STYLES = """
:root {
  --bac-background: #111827;
  --bac-surface: #182235;
  --bac-surface-muted: #1e293b;
  --bac-heading: #e5edf7;
  --bac-text: #e5edf7;
  --bac-muted: #a7b5c8;
  --bac-border: #34445c;
  --bac-primary: #60a5fa;
  --bac-accent: #2dd4bf;
  --bac-accent-text: #2dd4bf;
  --bac-primary-soft: #1e3a5f;
  --bac-sidebar-background: #182235;
  color-scheme: dark;
}
.stApp, [data-testid="stAppViewContainer"] { background: var(--bac-background) !important; color: var(--bac-text); }
[data-testid="stSidebar"] { background: var(--bac-sidebar-background) !important; border-right-color: var(--bac-border) !important; }
.stApp h1, .stApp h2, .stApp h3,
.stApp p, .stApp label { color: var(--bac-text); }
[data-testid="stVerticalBlockBorderWrapper"] { background: var(--bac-surface) !important; border-color: var(--bac-border) !important; }
.stMetric { background: transparent !important; }
.stApp input, .stApp textarea, .stApp [data-baseweb="select"] > div { background: var(--bac-surface-muted) !important; color: var(--bac-text) !important; border-color: var(--bac-border) !important; }
.stApp [data-testid="stFileUploaderDropzone"] { background: var(--bac-surface-muted) !important; border-color: var(--bac-border) !important; }
.stApp [data-testid="stAlert"] { background: var(--bac-surface-muted); color: var(--bac-text); }
.st-key-bac_global_header { background: var(--bac-background); }
.st-key-bac_global_header .stButton > button[kind="primary"] { background: var(--bac-primary-soft) !important; }
.st-key-bac_top_navigation .stButton > button[kind="primary"] { box-shadow: inset 0 -2px 0 var(--bac-primary); }
.bac-sidebar-divider { border-color: var(--bac-border); }
.bac-nav-group, .bac-sidebar-status-label, .bac-page-description,
.bac-hero-copy, .bac-status-note { color: var(--bac-muted) !important; }
.bac-eyebrow, .bac-step-number { color: var(--bac-accent-text); }
.bac-step-number { background: #183c3d; }
.bac-secondary-link { color: var(--bac-primary); }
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
    with st.container(key="bac_global_header", gap="small"):
        brand, tools = st.columns(
            [1.15, 1.45],
            gap="medium",
            vertical_alignment="center",
        )
        with brand:
            with st.container(
                horizontal=True,
                vertical_alignment="center",
                gap="small",
                key="bac_brand",
            ):
                st.markdown(":material/analytics:")
                st.markdown("**Business Analytics Copilot**")
        with tools:
            with st.container(
                horizontal=True,
                horizontal_alignment="right",
                vertical_alignment="center",
                gap="small",
                wrap=True,
                key="bac_header_actions",
            ):
                st.toggle(
                    "Theme",
                    key="ui_dark_mode",
                    help="Switch between light and dark themes.",
                )
                with st.popover("Help", icon=":material/help_outline:"):
                    st.subheader("How to use your workspace")
                    st.write(
                        "Upload a CSV or Excel file, review its profile and quality checks, "
                        "then select and apply cleaning actions before exploring the results."
                    )
                    st.caption("Your uploaded data remains in this browser session.")
                st.link_button(
                    "GitHub",
                    "https://github.com/skn2006-dev/Business-Analytics-Copilot",
                    icon=":material/code:",
                    help="Open the Business Analytics Copilot repository.",
                    key="bac_github",
                )
                with st.popover(
                    "Profile",
                    icon=":material/person:",
                    help="Open the workspace profile.",
                    key="bac_profile",
                ):
                    st.subheader("Workspace profile")
                    st.caption("Local session · no account connected")
        with st.container(key="bac_top_navigation"):
            nav_columns = st.columns(len(TOP_NAVIGATION), gap="small")
            for column, (label, destination) in zip(nav_columns, TOP_NAVIGATION):
                with column:
                    is_active = current_page == destination or (
                        destination == "Reports" and current_page == "Export Results"
                    )
                    column.button(
                        label,
                        type="primary" if is_active else "tertiary",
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
            st.markdown("**Business Analytics Copilot**")
        st.caption("Your intelligent data analysis workspace.")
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
                with st.container(key=f"bac_feature_card_{start + offset}"):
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
