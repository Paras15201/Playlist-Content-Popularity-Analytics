"""
app.py
====================================================================
Playlist Content, Popularity & Release Format Analytics
Interactive Streamlit Dashboard

All data processing / analytical logic lives in data_processing.py.
This file is responsible ONLY for the Streamlit interface: layout,
filters, charts, and presentation.
====================================================================
"""

import io

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
import streamlit as st

import data_processing as dp

# ====================================================================
# PAGE CONFIG & GLOBAL STYLE
# ====================================================================

st.set_page_config(
    page_title="Playlist Content & Popularity Analytics",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="expanded",
)

sns.set_theme(style="whitegrid")
PALETTE = {
    "primary": "#1DB954",     # streaming-green accent
    "dark": "#191414",
    "accent": "#5B3CC4",
    "warn": "#E85D4B",
    "muted": "#8E8E93",
}
sns.set_palette([PALETTE["primary"], PALETTE["accent"], PALETTE["warn"], PALETTE["muted"], "#3C93C4"])

st.markdown(
    """
    <style>
    .stMetric {
        background-color: #f7f7f9; color: #191414;
        padding: 12px; border-radius: 10px;
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] { color: #191414 !important; }
    .insight-box {
        background-color: #f0f7f2; color: #191414; border-left: 4px solid #1DB954;
        padding: 10px 16px; border-radius: 6px; margin-bottom: 8px;
    }
    .limitation-box {
        background-color: #fdf3f0; color: #191414; border-left: 4px solid #E85D4B;
        padding: 10px 16px; border-radius: 6px; margin-bottom: 8px; font-size: 0.9em;
    }
    section[data-testid="stSidebar"] {
        min-width: 330px;
        max-width: 330px;
    }
    .sidebar-brand {
        padding: 8px 0 18px;
        border-bottom: 1px solid rgba(25, 20, 20, 0.16);
        margin-bottom: 18px;
    }
    .sidebar-brand-title {
        font-size: 1.35rem;
        font-weight: 750;
        line-height: 1.2;
        color: #191414;
    }
    .sidebar-brand-subtitle {
        font-size: 0.78rem;
        color: #6b6b73;
        margin-top: 5px;
    }
    .cohort-card {
        background: rgba(29, 185, 84, 0.12);
        border: 1px solid rgba(29, 185, 84, 0.28);
        border-radius: 8px;
        padding: 12px 13px;
        margin: 14px 0;
    }
    .cohort-label {
        font-size: 0.68rem;
        text-transform: uppercase;
        letter-spacing: 0.7px;
        color: #5f665f;
    }
    .cohort-value {
        font-size: 1.05rem;
        font-weight: 700;
        color: #191414;
        margin-top: 3px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

DATA_PATH = "Atlantic_France.csv"


# ====================================================================
# CACHED DATA LOADING
# ====================================================================

@st.cache_data(show_spinner="Loading and processing playlist data...")
def load_pipeline(path):
    df, reports = dp.run_full_pipeline(path)
    return df, reports


def fig_download_button(fig, filename, key):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight")
    st.download_button("Download chart (PNG)", buf.getvalue(), file_name=filename,
                        mime="image/png", key=key)


def df_download_button(df, filename, label, key):
    csv = df.to_csv(index=True).encode("utf-8")
    st.download_button(label, csv, file_name=filename, mime="text/csv", key=key)


def show_insights(insight_list, title="Business Insights"):
    st.markdown(f"**{title}**")
    for line in insight_list:
        st.markdown(f"<div class='insight-box'>{line}</div>", unsafe_allow_html=True)


def association_disclaimer():
    st.markdown(
        "<div class='limitation-box'>⚠️ <b>Note:</b> All relationships shown are "
        "<b>observed statistical associations</b> in this dataset, not proven causal "
        "effects. Sample sizes and confounding factors are not controlled for.</div>",
        unsafe_allow_html=True,
    )


# ====================================================================
# LOAD DATA
# ====================================================================

raw_df, pipeline_reports = load_pipeline(DATA_PATH)

if raw_df is None:
    st.error(f"⚠️ {pipeline_reports['load']['message']}")
    st.info(
        "Place the dataset CSV (with columns: "
        f"{', '.join(dp.REQUIRED_COLUMNS)}) in the app directory as "
        f"`{DATA_PATH}`, or update `DATA_PATH` in app.py."
    )
    st.stop()

MIN_DATE = raw_df["date"].min().date()
MAX_DATE = raw_df["date"].max().date()
ALL_ARTISTS = sorted(raw_df["artist"].unique().tolist())
MIN_POP, MAX_POP = int(raw_df["popularity"].min()), int(raw_df["popularity"].max())

# ====================================================================
# SIDEBAR - CONTROL CENTER
# ====================================================================

with st.sidebar:
    st.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-brand-title">Playlist Intelligence</div>
            <div class="sidebar-brand-subtitle">France content analytics control center</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("Every module responds to the active playlist view.")

    if "dashboard_module" not in st.session_state:
        st.session_state.dashboard_module = "Overview & Executive"

    st.markdown("### 📊 Analytics Modules")
    with st.expander("🏠 Overview & Executive", expanded=True):
        if st.button(
            "🏠  Overview & Executive",
            use_container_width=True,
            type="primary" if st.session_state.dashboard_module == "Overview & Executive" else "secondary",
        ):
            st.session_state.dashboard_module = "Overview & Executive"
            st.rerun()

    with st.expander("🎵 Content & Format", expanded=True):
        for module_name, icon in [
            ("Content & Compliance", "✅"),
            ("Release & Duration", "💿"),
            ("Album Structure", "🏗️"),
        ]:
            if st.button(
                f"{icon}  {module_name}",
                use_container_width=True,
                type="primary" if st.session_state.dashboard_module == module_name else "secondary",
                key=f"module_{module_name}",
            ):
                st.session_state.dashboard_module = module_name
                st.rerun()

    with st.expander("🏆 Rank & Discovery", expanded=False):
        for module_name, icon in [
            ("Rank-Tier Profiles", "🏆"),
            ("Date-Wise Analysis", "📅"),
            ("Content Profile Explorer", "🔎"),
        ]:
            if st.button(
                f"{icon}  {module_name}",
                use_container_width=True,
                type="primary" if st.session_state.dashboard_module == module_name else "secondary",
                key=f"module_{module_name}",
            ):
                st.session_state.dashboard_module = module_name
                st.rerun()

    dashboard_module = st.session_state.dashboard_module

    st.markdown("### 🎛️ Filter Workspace")

    with st.expander("📅 Snapshot Coverage", expanded=True):
        date_range = st.date_input(
            "Date Range", value=(MIN_DATE, MAX_DATE), min_value=MIN_DATE, max_value=MAX_DATE,
        )
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = MIN_DATE, MAX_DATE

with st.sidebar:
    with st.expander("🏆 Rank & Content Segmentation", expanded=True):
        rank_tier_choice = st.multiselect(
            "Rank Tier", options=["Top 10", "Top 25", "Top 50"], default=["Top 10", "Top 25", "Top 50"],
        )
        explicit_choice = st.radio("Explicit Content", options=["All", "Explicit", "Clean"], index=0)
        album_type_choice = st.multiselect(
            "Album Type", options=sorted(raw_df["album_type"].unique().tolist()),
            default=sorted(raw_df["album_type"].unique().tolist()),
        )
        duration_cat_choice = st.multiselect(
            "Duration Category", options=["Short", "Medium", "Long"], default=["Short", "Medium", "Long"],
        )

    with st.expander("🎤 Artist & Popularity", expanded=False):
        artist_choice = st.multiselect("Artist (leave empty = all)", options=ALL_ARTISTS, default=[])
        pop_range = st.slider("Popularity Range", min_value=MIN_POP, max_value=MAX_POP,
                              value=(MIN_POP, MAX_POP))

with st.sidebar.expander("ℹ️ About the thresholds used"):
    th = pipeline_reports["thresholds"]
    st.write(f"- **Duration:** Short < {th['duration_min_low']} min ≤ Medium < {th['duration_min_high']} min ≤ Long")
    st.write(f"- **Album Size:** Small < {th['album_size_low']} ≤ Medium < {th['album_size_high']} ≤ Large")
    st.write(f"- **Popularity:** Low < {th['popularity_low']} ≤ Medium < {th['popularity_high']} ≤ High")
    st.caption("Thresholds are computed dynamically from dataset terciles (33rd/66th percentiles).")

# ====================================================================
# APPLY FILTERS
# ====================================================================

df = raw_df.copy()
df = df[(df["date"].dt.date >= start_date) & (df["date"].dt.date <= end_date)]
if rank_tier_choice:
    df = df[df["rank_tier"].isin(rank_tier_choice)]
if explicit_choice == "Explicit":
    df = df[df["is_explicit"]]
elif explicit_choice == "Clean":
    df = df[~df["is_explicit"]]
if album_type_choice:
    df = df[df["album_type"].isin(album_type_choice)]
if duration_cat_choice:
    df = df[df["duration_category"].isin(duration_cat_choice)]
if artist_choice:
    df = df[df["artist"].isin(artist_choice)]
df = df[(df["popularity"] >= pop_range[0]) & (df["popularity"] <= pop_range[1])]

with st.sidebar:
    st.markdown(
        f"""
        <div class="cohort-card">
            <div class="cohort-label">Active Playlist View</div>
            <div class="cohort-value">{len(df):,} tracks matched</div>
            <div class="cohort-label">{len(df) / len(raw_df) * 100:.1f}% of source snapshots</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(f"Selected module: {dashboard_module}. Use the matching tab below to open it.")
    with st.expander("📁 Dataset & Report Actions", expanded=False):
        filtered_export = dp.prepare_display_table(df) if not df.empty else df
        st.download_button(
            "⬇️ Download Filtered Playlist",
            data=filtered_export.to_csv(index=False).encode("utf-8"),
            file_name="filtered_playlist_data.csv",
            mime="text/csv",
            disabled=df.empty,
            key="sidebar_filtered_download",
        )
        st.caption(f"{len(df):,} records • {df.shape[1]} analytical columns")

if df.empty:
    st.warning("No data matches the current filter combination. Try widening your filters.")
    st.stop()

# ====================================================================
# TABS / NAVIGATION
# ====================================================================

tabs = st.tabs([
    "🏠 Overview", "🔞 Explicit Content", "💿 Album Format", "⏱️ Duration",
    "🏆 Rank-Tier", "🏗️ Album Structure", "✅ Compliance Summary",
    "📅 Date-Wise", "🔎 Content Profile Explorer",
])

# ====================================================================
# TAB 0: OVERVIEW
# ====================================================================

with tabs[0]:
    st.title("🎧 Playlist Content, Popularity & Release Format Analytics")
    st.markdown(
        "An interactive analytics platform exploring how **rank, popularity, album "
        "structure, song duration, explicit content, and release format** relate to "
        "one another within a daily Top-50 playlist context."
    )

    with st.expander("📖 Project Overview, Objectives & Methodology", expanded=False):
        st.markdown("""
**Problem Statement**
Streaming playlists curate a constantly shifting mix of songs. Understanding *what
kind* of content tends to occupy top playlist positions — in terms of duration,
explicitness, release format, and album structure — helps explain content trends
and informs curation, marketing, and release strategy.

**Objectives**
- Quantify how song attributes (duration, explicitness, album format/size) relate to playlist rank and popularity.
- Identify whether content patterns differ across Top 10 / Top 25 / Top 50 tiers.
- Track how playlist composition changes across snapshot dates.
- Surface a data-driven "preferred content profile" for this playlist context.

**Analytical Methodology**
1. Data validation & cleaning (type checks, duplicate/range validation).
2. Missing-value handling (median imputation for numeric, "Unknown" for categorical).
3. Feature engineering (rank tiers, duration/album/popularity categories, artist concentration).
4. Descriptive & comparative EDA across filters and tiers.
5. Correlation analysis (Spearman/Pearson) between structural attributes and popularity/position.
6. Dynamic, filter-aware insight generation (no hard-coded conclusions).

**Key Analytical Questions**
- Are explicit tracks over- or under-represented at the top of the playlist?
- Do singles or albums dominate high ranks?
- Is there a "sweet spot" song duration for higher popularity?
- Does album size (total_tracks) dilute or concentrate a track's individual popularity?
- How stable is the playlist's content composition over time?

**Expected Outcome:** A reusable analytical framework and live dashboard — not a claim
of causal drivers of popularity, but a rigorous description of **observed associations**.
        """)

    st.subheader("📊 Key Performance Indicators")
    st.caption("Reflects the currently filtered dataset — change filters in the sidebar to update.")
    k = dp.get_kpis(df)
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Tracks", f"{k['total_tracks']:,}")
    c2.metric("Avg Popularity", k["avg_popularity"])
    c3.metric("Avg Duration", f"{k['avg_duration_min']} min")

    c4, c5, c6 = st.columns(3)
    c4.metric("Explicit %", f"{k['explicit_pct']}%")
    c5.metric("Avg Position", k["avg_position"])
    c6.metric("Album Format %", f"{k['album_pct']}%")

    c7, c8 = st.columns(2)
    c7.metric("Unique Artists", f"{k['unique_artists']:,}")
    c8.metric("Unique Songs", f"{k['unique_songs']:,}")

    st.divider()
    st.subheader("💡 Dynamic Insights")
    show_insights(dp.generate_dynamic_insights(df))

    with st.expander("🧪 Data Quality Report (from processing pipeline)"):
        v = pipeline_reports["validation"]
        st.write(f"- Rows loaded: **{pipeline_reports['load']['rows_loaded']:,}**")
        st.write(f"- Rows after cleaning: **{v['rows_after']:,}** ({v['rows_removed']} removed)")
        st.write(f"- Invalid dates removed: {v['invalid_dates_removed']}")
        st.write(f"- Duplicate date+position rows removed: {v['duplicate_date_position_removed']}")
        st.write(f"- Snapshot dates with ≠50 entries: {v['incomplete_snapshot_dates']}")
        st.write(f"- Inconsistent explicit flags standardized: {v['inconsistent_explicit_flags_fixed']}")

    st.subheader("📋 Filtered Data Preview")
    display_table = dp.prepare_display_table(df.sort_values(["date", "position"]))
    st.dataframe(display_table, use_container_width=True, hide_index=True)
    df_download_button(display_table, "filtered_playlist_data.csv", "⬇️ Download Filtered Dataset (CSV)", "dl_overview")

# ====================================================================
# TAB 1: EXPLICIT VS CLEAN CONTENT
# ====================================================================

with tabs[1]:
    st.header("🔞 Explicit vs Clean Content Analysis")
    res = dp.explicit_content_analysis(df)

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(5, 4))
        res["overall_share"].plot(kind="bar", ax=ax, color=[PALETTE["warn"], PALETTE["primary"]])
        ax.set_title("Explicit vs Clean Share")
        ax.set_xlabel("Content Type")
        ax.set_ylabel("Share (%)")
        st.pyplot(fig)
        fig_download_button(fig, "explicit_share.png", "dl_exp1")

    with col2:
        fig, ax = plt.subplots(figsize=(5, 4))
        res["by_rank_tier"].plot(kind="bar", ax=ax, color=PALETTE["accent"])
        ax.set_title("Explicit Content % by Rank Tier")
        ax.set_xlabel("Rank Tier")
        ax.set_ylabel("Explicit Share (%)")
        st.pyplot(fig)
        fig_download_button(fig, "explicit_by_tier.png", "dl_exp2")

    col3, col4 = st.columns(2)
    with col3:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.boxplot(data=df, x="explicit_label", y="popularity", ax=ax,
                    palette=[PALETTE["warn"], PALETTE["primary"]])
        ax.set_title("Popularity: Explicit vs Clean")
        ax.set_xlabel("Content Type")
        ax.set_ylabel("Popularity")
        st.pyplot(fig)
        fig_download_button(fig, "popularity_explicit_box.png", "dl_exp3")

    with col4:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.boxplot(data=df, x="explicit_label", y="duration_min", ax=ax,
                    palette=[PALETTE["warn"], PALETTE["primary"]])
        ax.set_title("Duration: Explicit vs Clean")
        ax.set_xlabel("Content Type")
        ax.set_ylabel("Duration (min)")
        st.pyplot(fig)
        fig_download_button(fig, "duration_explicit_box.png", "dl_exp4")

    st.subheader("Top 10 / Top 25 / Top 50 Comparison")
    tier_summary = dp.rank_tier_summary(df)
    st.dataframe(tier_summary, use_container_width=True)

    show_insights(dp.generate_dynamic_insights(df), title="Explicit-Content Insights")
    association_disclaimer()

# ====================================================================
# TAB 2: ALBUM FORMAT
# ====================================================================

with tabs[2]:
    st.header("💿 Album Format Analysis")
    res = dp.album_format_analysis(df)

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(5, 4))
        res["type_distribution"].plot(kind="bar", ax=ax, color=PALETTE["primary"])
        ax.set_title("Album Type Distribution")
        ax.set_xlabel("Album Type")
        ax.set_ylabel("Share (%)")
        st.pyplot(fig)
        fig_download_button(fig, "album_type_dist.png", "dl_alb1")

    with col2:
        fig, ax = plt.subplots(figsize=(5, 4))
        res["type_by_rank_tier"].plot(kind="bar", stacked=True, ax=ax)
        ax.set_title("Album Type by Rank Tier")
        ax.set_xlabel("Rank Tier")
        ax.set_ylabel("Share (%)")
        ax.legend(title="Album Type", bbox_to_anchor=(1.02, 1), loc="upper left")
        st.pyplot(fig)
        fig_download_button(fig, "album_type_by_tier.png", "dl_alb2")

    col3, col4 = st.columns(2)
    with col3:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.boxplot(data=df, x="album_type", y="popularity", ax=ax)
        ax.set_title("Popularity by Album Type")
        ax.set_xlabel("Album Type")
        ax.set_ylabel("Popularity")
        st.pyplot(fig)
        fig_download_button(fig, "popularity_by_album_type.png", "dl_alb3")

    with col4:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.violinplot(data=df, x="album_size_category", y="popularity", ax=ax,
                        order=["Small", "Medium", "Large"])
        ax.set_title("Popularity by Album Size Category")
        ax.set_xlabel("Album Size Category")
        ax.set_ylabel("Popularity")
        st.pyplot(fig)
        fig_download_button(fig, "popularity_by_album_size.png", "dl_alb4")

    show_insights(dp.generate_dynamic_insights(df), title="Album Format Insights")
    association_disclaimer()

# ====================================================================
# TAB 3: SONG DURATION
# ====================================================================

with tabs[3]:
    st.header("⏱️ Song Duration Analysis")
    res = dp.duration_analysis(df)

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.histplot(df["duration_min"], bins=30, kde=True, ax=ax, color=PALETTE["primary"])
        ax.set_title("Song Duration Distribution")
        ax.set_xlabel("Duration (min)")
        ax.set_ylabel("Count")
        st.pyplot(fig)
        fig_download_button(fig, "duration_hist.png", "dl_dur1")

    with col2:
        fig, ax = plt.subplots(figsize=(5, 4))
        res["category_distribution"].reindex(["Short", "Medium", "Long"]).plot(
            kind="bar", ax=ax, color=PALETTE["accent"])
        ax.set_title("Duration Category Distribution")
        ax.set_xlabel("Category")
        ax.set_ylabel("Share (%)")
        st.pyplot(fig)
        fig_download_button(fig, "duration_category_dist.png", "dl_dur2")

    col3, col4 = st.columns(2)
    with col3:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.scatterplot(data=df, x="duration_min", y="popularity", hue="rank_tier",
                         alpha=0.5, ax=ax)
        ax.set_title("Duration vs Popularity")
        ax.set_xlabel("Duration (min)")
        ax.set_ylabel("Popularity")
        st.pyplot(fig)
        fig_download_button(fig, "duration_vs_popularity.png", "dl_dur3")

    with col4:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.boxplot(data=df, x="rank_tier", y="duration_min", ax=ax,
                     order=["Top 10", "Top 25", "Top 50"])
        ax.set_title("Duration by Rank Tier")
        ax.set_xlabel("Rank Tier")
        ax.set_ylabel("Duration (min)")
        st.pyplot(fig)
        fig_download_button(fig, "duration_by_tier.png", "dl_dur4")

    corr = dp.duration_vs_popularity_correlation(df)
    if corr:
        st.subheader("📈 Statistical Correlation")
        cc1, cc2 = st.columns(2)
        cc1.metric("Duration ↔ Popularity (Pearson r)", corr["duration_popularity_pearson_r"],
                    help=f"p-value = {corr['duration_popularity_pearson_p']}")
        cc2.metric("Duration ↔ Position (Spearman r)", corr["duration_position_spearman_r"],
                    help=f"p-value = {corr['duration_position_spearman_p']}")

    show_insights(dp.generate_dynamic_insights(df), title="Duration Insights")
    association_disclaimer()

# ====================================================================
# TAB 4: RANK-TIER CONTENT ANALYSIS
# ====================================================================

with tabs[4]:
    st.header("🏆 Rank-Tier Content Analysis")
    st.markdown("Comparing content attributes across **Top 10 / Top 25 / Top 50**.")

    tier_summary = dp.rank_tier_summary(df)
    st.dataframe(
        tier_summary.style.background_gradient(cmap="Greens", subset=["avg_popularity"]),
        use_container_width=True,
    )
    df_download_button(tier_summary, "rank_tier_summary.csv", "⬇️ Download Rank-Tier Summary (CSV)", "dl_rt")

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(5, 4))
        tier_summary["avg_popularity"].plot(kind="bar", ax=ax, color=PALETTE["primary"])
        ax.set_title("Average Popularity by Rank Tier")
        ax.set_xlabel("Rank Tier")
        ax.set_ylabel("Avg Popularity")
        st.pyplot(fig)
        fig_download_button(fig, "avg_popularity_by_tier.png", "dl_rt1")

    with col2:
        fig, ax = plt.subplots(figsize=(5, 4))
        tier_summary["explicit_share_pct"].plot(kind="bar", ax=ax, color=PALETTE["warn"])
        ax.set_title("Explicit Share (%) by Rank Tier")
        ax.set_xlabel("Rank Tier")
        ax.set_ylabel("Explicit Share (%)")
        st.pyplot(fig)
        fig_download_button(fig, "explicit_share_by_tier.png", "dl_rt2")

    show_insights(dp.generate_dynamic_insights(df), title="Rank-Tier Insights")

# ====================================================================
# TAB 5: ALBUM STRUCTURE IMPACT
# ====================================================================

with tabs[5]:
    st.header("🏗️ Album Structure Impact Analysis")
    res = dp.album_structure_impact(df)

    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.histplot(df["total_tracks"], bins=30, ax=ax, color=PALETTE["accent"])
        ax.set_title("Album Size (Total Tracks) Distribution")
        ax.set_xlabel("Total Tracks")
        ax.set_ylabel("Count")
        st.pyplot(fig)
        fig_download_button(fig, "album_size_dist.png", "dl_as1")

    with col2:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.scatterplot(data=df, x="total_tracks", y="popularity", hue="album_type", alpha=0.5, ax=ax)
        ax.set_title("Album Size vs Popularity")
        ax.set_xlabel("Total Tracks")
        ax.set_ylabel("Popularity")
        st.pyplot(fig)
        fig_download_button(fig, "album_size_vs_popularity.png", "dl_as2")

    col3, col4 = st.columns(2)
    with col3:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.scatterplot(data=df, x="total_tracks", y="position", alpha=0.4, color=PALETTE["primary"], ax=ax)
        ax.invert_yaxis()
        ax.set_title("Album Size vs Playlist Position")
        ax.set_xlabel("Total Tracks")
        ax.set_ylabel("Position (1 = top)")
        st.pyplot(fig)
        fig_download_button(fig, "album_size_vs_position.png", "dl_as3")

    with col4:
        fig, ax = plt.subplots(figsize=(5, 4))
        sns.countplot(data=df, x="album_type", hue="album_size_category", ax=ax)
        ax.set_title("Album Type vs Album Size")
        ax.set_xlabel("Album Type")
        ax.set_ylabel("Count")
        st.pyplot(fig)
        fig_download_button(fig, "album_type_vs_size.png", "dl_as4")

    if "by_size_category" in res:
        st.subheader("Album Size Category Breakdown")
        st.dataframe(res["by_size_category"], use_container_width=True)

        st.subheader("📈 Correlation (Spearman)")
        cc1, cc2 = st.columns(2)
        cc1.metric("Album Size ↔ Popularity", res["total_tracks_vs_popularity"]["spearman_r"],
                    help=f"p-value = {res['total_tracks_vs_popularity']['p_value']}")
        cc2.metric("Album Size ↔ Position", res["total_tracks_vs_position"]["spearman_r"],
                    help=f"p-value = {res['total_tracks_vs_position']['p_value']}")

        larger_effect = res["total_tracks_vs_popularity"]["spearman_r"]
        direction = "less" if larger_effect < 0 else "more"
        st.markdown(
            f"<div class='insight-box'>Tracks from larger albums appear to be "
            f"associated with <b>{direction}</b> popularity on average in the "
            f"current filter (Spearman r = {larger_effect}) — consistent with an "
            f"album 'dilution' effect when r is negative.</div>",
            unsafe_allow_html=True,
        )
    association_disclaimer()

# ====================================================================
# TAB 6: CONTENT COMPLIANCE SUMMARY
# ====================================================================

with tabs[6]:
    st.header("✅ Content Compliance Summary")
    k = dp.get_kpis(df)

    c1, c2 = st.columns(2)
    c1.metric("Explicit Content %", f"{k['explicit_pct']}%")
    c2.metric("Clean Content %", f"{round(100 - k['explicit_pct'], 1)}%")

    res_exp = dp.explicit_content_analysis(df)
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Explicit Share by Rank Tier")
        st.dataframe(res_exp["by_rank_tier"].rename("Explicit Share (%)"), use_container_width=True)
    with col2:
        st.subheader("Explicit Share by Album Type")
        by_album = df.groupby("album_type", observed=True)["is_explicit"].mean().mul(100).round(2)
        st.dataframe(by_album.rename("Explicit Share (%)"), use_container_width=True)

    st.subheader("Popularity: Explicit vs Clean")
    st.dataframe(res_exp["popularity_by_explicit"].rename("Avg Popularity"), use_container_width=True)

    fig, ax = plt.subplots(figsize=(7, 3.5))
    colors = [PALETTE["primary"] if v < 50 else PALETTE["warn"] for v in
              [df["is_explicit"].mean() * 100]]
    ax.barh(["Explicit Content Share"], [df["is_explicit"].mean() * 100], color=colors)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Percent (%)")
    ax.set_title("Overall Explicit Content Indicator")
    st.pyplot(fig)
    fig_download_button(fig, "compliance_indicator.png", "dl_comp")

    show_insights(dp.generate_dynamic_insights(df), title="Compliance Insights")

# ====================================================================
# TAB 7: DATE-WISE ANALYSIS
# ====================================================================

with tabs[7]:
    st.header("📅 Date-Wise Playlist Analysis")
    n_dates = df["date"].dt.date.nunique()

    if n_dates <= 1:
        st.info("Only one snapshot date is present in the current filter — widen the "
                 "date range in the sidebar to see trends over time.")
    else:
        dw = dp.datewise_analysis(df)
        st.caption(f"Showing trends across {n_dates} snapshot dates.")

        col1, col2 = st.columns(2)
        with col1:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.plot(dw.index, dw["avg_popularity"], marker="o", color=PALETTE["primary"], markersize=3)
            ax.set_title("Average Popularity Over Time")
            ax.set_xlabel("Date")
            ax.set_ylabel("Avg Popularity")
            plt.xticks(rotation=45)
            st.pyplot(fig)
            fig_download_button(fig, "avg_popularity_trend.png", "dl_dw1")

        with col2:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.plot(dw.index, dw["explicit_share_pct"], marker="o", color=PALETTE["warn"], markersize=3)
            ax.set_title("Explicit Content Share Over Time")
            ax.set_xlabel("Date")
            ax.set_ylabel("Explicit Share (%)")
            plt.xticks(rotation=45)
            st.pyplot(fig)
            fig_download_button(fig, "explicit_share_trend.png", "dl_dw2")

        col3, col4 = st.columns(2)
        with col3:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.plot(dw.index, dw["avg_duration_min"], marker="o", color=PALETTE["accent"], markersize=3)
            ax.set_title("Average Duration Over Time")
            ax.set_xlabel("Date")
            ax.set_ylabel("Avg Duration (min)")
            plt.xticks(rotation=45)
            st.pyplot(fig)
            fig_download_button(fig, "avg_duration_trend.png", "dl_dw3")

        with col4:
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.plot(dw.index, dw["album_share_pct"], marker="o", label="Album", color=PALETTE["primary"], markersize=3)
            ax.plot(dw.index, dw["single_share_pct"], marker="o", label="Single", color=PALETTE["warn"], markersize=3)
            ax.set_title("Album Type Composition Over Time")
            ax.set_xlabel("Date")
            ax.set_ylabel("Share (%)")
            ax.legend()
            plt.xticks(rotation=45)
            st.pyplot(fig)
            fig_download_button(fig, "album_composition_trend.png", "dl_dw4")

        st.subheader("Snapshot Comparison Table")
        st.dataframe(dw, use_container_width=True)
        df_download_button(dw, "datewise_summary.csv", "⬇️ Download Date-Wise Summary (CSV)", "dl_dw_table")

        latest_date = sorted(df["date"].dt.date.unique())[-1]
        top_today = df[(df["date"].dt.date == latest_date) & (df["position"] <= 10)].sort_values("position")
        st.subheader(f"Top 10 on Most Recent Filtered Date ({latest_date})")
        st.dataframe(dp.prepare_display_table(top_today), use_container_width=True, hide_index=True)

    show_insights(dp.generate_dynamic_insights(df), title="Date-Wise Insights")

# ====================================================================
# TAB 8: CONTENT PROFILE EXPLORER
# ====================================================================

with tabs[8]:
    st.header("🔎 Content Profile Explorer")
    st.markdown("Explore the characteristics of highly ranked content and the "
                "dynamically generated **preferred content profile**.")

    profile_table = dp.content_attribute_concentration(df)
    st.subheader("Preferred Content Profile by Rank Tier")
    st.dataframe(
        profile_table.style.background_gradient(cmap="Greens", subset=["Avg Popularity"]),
        use_container_width=True, hide_index=True,
    )
    df_download_button(profile_table, "content_profile.csv", "⬇️ Download Content Profile (CSV)", "dl_profile")

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("🎤 Top Artists")
        top_artists = dp.artist_concentration_analysis(df, top_n=10)
        st.dataframe(top_artists, use_container_width=True, hide_index=True)
        df_download_button(top_artists, "top_artists.csv", "⬇️ Download Top Artists (CSV)", "dl_artists")

    with col2:
        st.subheader("🎵 Top Songs (by frequency of appearance)")
        top_songs = (
            df.groupby(["song", "artist"], observed=True)
            .agg(appearances=("position", "count"), avg_position=("position", "mean"),
                 avg_popularity=("popularity", "mean"))
            .sort_values("appearances", ascending=False)
            .head(10)
            .round(1)
            .reset_index()
        )
        st.dataframe(top_songs, use_container_width=True, hide_index=True)
        df_download_button(top_songs, "top_songs.csv", "⬇️ Download Top Songs (CSV)", "dl_songs")

    fig, ax = plt.subplots(figsize=(8, 4))
    top_10_artists = df["artist"].value_counts().head(10)
    sns.barplot(x=top_10_artists.values, y=top_10_artists.index, ax=ax, color=PALETTE["primary"])
    ax.set_title("Top 10 Artists by Track Appearances")
    ax.set_xlabel("Appearances")
    ax.set_ylabel("Artist")
    st.pyplot(fig)
    fig_download_button(fig, "top_artists_chart.png", "dl_artist_chart")

    show_insights(dp.generate_dynamic_insights(df), title="Content Profile Insights")
    st.caption(
        "This section describes the content profile of the **currently filtered France "
        "playlist context** — it does not claim this profile generalizes causally to "
        "listener preference nationwide."
    )

# ====================================================================
# FOOTER
# ====================================================================

st.divider()
st.caption(
    "Playlist Content, Popularity & Release Format Analytics · Built with Streamlit, "
    "Pandas, Matplotlib & Seaborn · All findings reflect observed associations in the "
    "dataset, not causal claims."
)