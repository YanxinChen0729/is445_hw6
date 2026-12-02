# IS445 HW6: Streamlit app with two visualizations of the same dataset
# Author: Yanxin Chen
#
# Dataset: Bigfoot Field Researchers Organization (BFRO) sighting reports,
# course copy (bfro_reports_fall2022.csv) from the IS445 data repository.
#
# Use of AI tools: drafted with help from Claude (Anthropic), 2026-12-02.
# See LLM_USAGE.md in this repo for prompts and validation.

import altair as alt
import pandas as pd
import streamlit as st

DATA_URL = (
    "https://raw.githubusercontent.com/UIUC-iSchool-DataViz/"
    "is445_data/main/bfro_reports_fall2022.csv"
)

st.set_page_config(page_title="Bigfoot Reports in the US", layout="wide")


# ---------------------------------------------------------------------------
# Data loading and cleaning (done once, cached)
# ---------------------------------------------------------------------------
@st.cache_data
def load_data():
    raw = pd.read_csv(DATA_URL)
    df = raw.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["year"] = df["date"].dt.year
    return raw, df


raw, df = load_data()

# Plot 1 uses only reports that have a date, from 1950 on (before 1950 there
# are only a handful of reports per decade).
dated = df.dropna(subset=["year"]).copy()
dated["year"] = dated["year"].astype(int)
timeline = dated[dated["year"] >= 1950]
n_no_date = df["year"].isna().sum()
n_before_1950 = (dated["year"] < 1950).sum()

# Plot 2 uses every report (the state is always filled in).
SEASON_ORDER = ["Spring", "Summer", "Fall", "Winter", "Unknown"]
CLASS_ORDER = ["Class A", "Class B", "Class C"]

# ---------------------------------------------------------------------------
# Page header
# ---------------------------------------------------------------------------
st.title("Bigfoot Sighting Reports in the United States")
st.markdown(
    f"""
This app looks at **{len(df):,} reports** submitted to the
[Bigfoot Field Researchers Organization (BFRO)](https://www.bfro.net/), using the
course copy of the data
([`bfro_reports_fall2022.csv`]({DATA_URL})).
Each row is one report, with where and when it happened, the season, and BFRO's
classification (**Class A** = clear sighting, **Class B** = something heard or seen
less clearly, **Class C** = second-hand account).

These are *reports*, not confirmed sightings: they tell us where and when people
reported something, not where Bigfoot lives.
"""
)

# ---------------------------------------------------------------------------
# Plot 1: reports over time, with a brush linked to a season breakdown
# ---------------------------------------------------------------------------
st.header("1. When were reports made?")
st.caption(
    "Drag across the top chart to select a range of years. "
    "The bottom chart then shows which seasons those reports came from. "
    "Double-click to clear the selection."
)

brush = alt.selection_interval(encodings=["x"])

per_year = (
    alt.Chart(timeline)
    .mark_bar(color="#4C78A8")
    .encode(
        x=alt.X("year:O", title="Year of report",
                axis=alt.Axis(values=list(range(1950, 2019, 5)), labelAngle=0)),
        y=alt.Y("count():Q", title="Number of reports"),
        opacity=alt.condition(brush, alt.value(1.0), alt.value(0.3)),
        tooltip=[alt.Tooltip("year:O", title="Year"),
                 alt.Tooltip("count():Q", title="Reports")],
    )
    .add_params(brush)
    .properties(width=800, height=260,
                title="Reports peaked in the mid-2000s, then fell off")
)

by_season = (
    alt.Chart(timeline)
    .mark_bar()
    .encode(
        x=alt.X("count():Q", title="Number of reports in the selected years"),
        y=alt.Y("season:N", sort=SEASON_ORDER, title="Season"),
        color=alt.Color(
            "season:N",
            sort=SEASON_ORDER,
            scale=alt.Scale(domain=SEASON_ORDER,
                            range=["#59A14F", "#E15759", "#F28E2B", "#4E79A7", "#BAB0AC"]),
            legend=None,
        ),
        tooltip=[alt.Tooltip("season:N", title="Season"),
                 alt.Tooltip("count():Q", title="Reports")],
    )
    .transform_filter(brush)
    .properties(width=800, height=180,
                title="Season of the reports in the selected years")
)

st.altair_chart(
    alt.vconcat(per_year, by_season)
    .configure_axis(labelFontSize=13, titleFontSize=14)
    .configure_title(fontSize=16, anchor="start")
)

st.caption(
    f"Not shown: {n_no_date:,} reports with no date, and {n_before_1950:,} reports "
    f"from before 1950."
)

# TODO (Elsie): rewrite this paragraph in your own words before submitting.
st.markdown(
    """
**About this visualization.** *(draft)*
The top chart highlights how the number of reports changed over time: reports
grow slowly from the 1950s, jump around 2000, peak in 2004, and decline after that.
The bottom chart lets you check whether the season mix changes over time: summer has
the most reports in every decade, and fall is second in every decade from the 1960s
on, possibly because that is when more people are outdoors.
*Design choices:* years are on an ordinal x-axis because each bar is a count for one
year; I used bars instead of a line so that a brushed range of years is easy to see.
The brush is linked to the season chart, which uses a horizontal bar chart in a fixed
season order (spring to winter) rather than sorted by size, so the order stays the
same as the selection changes. Each season has its own color, but the season is also
written on the axis, so the chart does not depend on color alone.
*With more time:* I would show reports per year as a share of all reports, add a
note on the chart explaining the jump around 2000 (after checking what caused it), and
compare report counts with outdoor recreation data.
"""
)

# ---------------------------------------------------------------------------
# Plot 2: where were reports made? (states, by classification)
# ---------------------------------------------------------------------------
st.header("2. Where were reports made?")

n_states = st.slider("Number of states to show", min_value=5, max_value=25, value=15)
classes = st.multiselect(
    "Report classifications to include",
    options=CLASS_ORDER,
    default=CLASS_ORDER,
)

subset = df[df["classification"].isin(classes)]
state_counts = (
    subset.groupby("state").size().sort_values(ascending=False).head(n_states)
)
top_states = state_counts.index.tolist()
plot2_data = subset[subset["state"].isin(top_states)]

if plot2_data.empty:
    st.info("Pick at least one classification to see the chart.")
else:
    by_state = (
        alt.Chart(plot2_data)
        .mark_bar()
        .encode(
            x=alt.X("count():Q", title="Number of reports"),
            y=alt.Y("state:N", sort=top_states, title=None),
            color=alt.Color(
                "classification:N",
                title="Classification",
                scale=alt.Scale(domain=CLASS_ORDER,
                                range=["#1f5fa8", "#8ab4e6", "#f2a541"]),
            ),
            order=alt.Order("classification:N", sort="ascending"),
            tooltip=[alt.Tooltip("state:N", title="State"),
                     alt.Tooltip("classification:N", title="Classification"),
                     alt.Tooltip("count():Q", title="Reports")],
        )
        .properties(
            width=800, height=max(200, 24 * len(top_states)),
            title=f"{top_states[0]} has more Bigfoot reports than any other state",
        )
    )
    st.altair_chart(by_state)

# TODO (Elsie): rewrite this paragraph in your own words before submitting.
st.markdown(
    f"""
**About this visualization.** *(draft)*
This chart highlights which states have the most reports. Washington is far ahead
({state_counts.iloc[0] if len(state_counts) else 0:,} reports with the current filters),
followed by California, Florida and Ohio, so reports are not only a Pacific Northwest
story. *Design choices:* I used a horizontal bar chart sorted from most to fewest reports,
because state names are long and are easier to read on the y-axis, and sorted bars make
the ranking clear. Bars are stacked by classification, with two shades of blue for
Class A and B (related categories) and orange for the rare Class C. The slider and the
classification filter let readers choose how many states to compare and whether to look
only at clear sightings (Class A).
*With more time:* these are raw counts, so states with more people (or more forest) will
have more reports; I would divide by state population or forest area, and add a map.
"""
)

# ---------------------------------------------------------------------------
# Overlap with Homework #5
# ---------------------------------------------------------------------------
st.header("Overlap with Homework #5")
st.markdown(
    """
There is no overlap with Homework #5: I completed this homework first, and these
plots, this dataset and this write-up were made new for Homework #6.
"""
)

st.header("About")
st.markdown(
    """
**Data:** BFRO reports, IS445 course copy
(https://github.com/UIUC-iSchool-DataViz/is445_data). The original data were collected
by the Bigfoot Field Researchers Organization (https://www.bfro.net/).

**Made by:** Yanxin Chen, for IS445 Data Visualization (Fall 2026).

**Use of AI tools:** this app was drafted with help from Claude (Anthropic) on
2026-12-02. Prompts, the AI-generated parts, and how I checked them are listed in
`LLM_USAGE.md` in this app's GitHub repository.
"""
)
