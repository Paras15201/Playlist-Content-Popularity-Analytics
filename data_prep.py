"""
data_processing.py
====================================================================
Playlist Content, Popularity & Release Format Analytics
Data Processing & Analytical Backend

This module contains ALL data loading, validation, cleaning,
feature engineering, and analytical computation logic for the
Playlist Content & Popularity Analytics platform.

The Streamlit interface (app.py) imports functions from this
module and never performs raw data manipulation itself.

Author: Playlist Analytics Project
====================================================================
"""

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")

# ====================================================================
# CONSTANTS
# ====================================================================

REQUIRED_COLUMNS = [
    "date",
    "position",
    "song",
    "artist",
    "popularity",
    "duration_ms",
    "album_type",
    "total_tracks",
    "is_explicit",
    "album_cover_url",
]

MIN_POSITION = 1
MAX_POSITION = 50
EXPECTED_SNAPSHOT_SIZE = 50

# Default input/output paths used when this module is run directly
# (`python data_processing.py`). app.py does NOT rely on these -
# it calls run_full_pipeline() directly on whatever file the user
# uploads/selects in the dashboard.
DEFAULT_INPUT_PATH = "Atlantic_France.csv"
DEFAULT_OUTPUT_PATH = "Atlantic_France_processed.csv"

# Documented, data-driven thresholds are computed at runtime from the
# dataset's own distribution (see `compute_dynamic_thresholds`). The
# constants below are only used as a safety fallback if the dataset is
# too small/degenerate to compute quantiles reliably.
FALLBACK_DURATION_BINS_MIN = (0, 2.5, 4.0, np.inf)       # minutes
FALLBACK_ALBUM_SIZE_BINS = (0, 5, 15, np.inf)             # tracks
FALLBACK_POPULARITY_BINS = (0, 40, 70, 100)               # score


# ====================================================================
# 1. DATA LOADING
# ====================================================================

def load_data(file_path):
    """
    Load the playlist snapshot dataset from a CSV file.

    Handles missing files, malformed CSVs, missing required columns,
    and returns a cleaned, minimally-typed DataFrame plus a report
    dictionary describing what happened during loading.

    Parameters
    ----------
    file_path : str or Path
        Path to the playlist CSV file.

    Returns
    -------
    df : pd.DataFrame or None
        The loaded dataframe, or None if loading failed.
    report : dict
        A dictionary with keys:
            - success (bool)
            - message (str)
            - rows_loaded (int)
            - missing_columns (list)
    """
    report = {
        "success": False,
        "message": "",
        "rows_loaded": 0,
        "missing_columns": [],
    }

    path = Path(file_path)

    if not path.exists():
        report["message"] = (
            f"Dataset file not found at '{file_path}'. "
            "Please verify the file exists and the path is correct."
        )
        return None, report

    try:
        df = pd.read_csv(path)
    except pd.errors.EmptyDataError:
        report["message"] = "The dataset file is empty."
        return None, report
    except pd.errors.ParserError as exc:
        report["message"] = f"Could not parse the CSV file. Error: {exc}"
        return None, report
    except Exception as exc:  # noqa: BLE001 - surface any read error clearly
        report["message"] = f"Unexpected error while reading the file: {exc}"
        return None, report

    if df.empty:
        report["message"] = "The dataset contains no rows."
        return None, report

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        report["missing_columns"] = missing_cols
        report["message"] = (
            "Dataset is missing required column(s): "
            f"{', '.join(missing_cols)}."
        )
        return None, report

    report["success"] = True
    report["rows_loaded"] = len(df)
    report["message"] = f"Successfully loaded {len(df):,} rows."
    return df, report


# ====================================================================
# 2. DATA VALIDATION & PREPARATION
# ====================================================================

def validate_and_clean_data(df):
    """
    Validate and clean the raw playlist dataframe.

    Performs:
        - date parsing (handles DD-MM-YYYY and other common formats)
        - position range validation (1-50)
        - snapshot size checks (~50 entries per date)
        - duplicate date+position detection and removal
        - full-row duplicate removal
        - popularity / duration_ms / total_tracks range sanity checks
        - is_explicit boolean standardization
        - album_type label standardization
        - duration_min derived column

    Nothing is silently dropped without being reflected in the
    returned validation report, and only duplicate or structurally
    invalid rows are removed - not simply "unusual" values.

    Parameters
    ----------
    df : pd.DataFrame
        Raw dataframe as loaded by `load_data`.

    Returns
    -------
    clean_df : pd.DataFrame
    validation_report : dict
    """
    report = {}
    df = df.copy()
    rows_before = len(df)

    # --- Date parsing -------------------------------------------------
    # The source data uses DD-MM-YYYY. dayfirst=True handles this while
    # still tolerating ISO-formatted dates if present.
    df["date"] = pd.to_datetime(df["date"], dayfirst=True, errors="coerce")
    invalid_dates = df["date"].isna().sum()
    df = df.dropna(subset=["date"])

    # --- Full duplicate rows ------------------------------------------
    full_duplicates = df.duplicated().sum()
    df = df.drop_duplicates()

    # --- Duplicate song-position within the same date -----------------
    dup_mask = df.duplicated(subset=["date", "position"], keep="first")
    duplicate_date_position = int(dup_mask.sum())
    df = df.loc[~dup_mask]

    # --- Position range validation -------------------------------------
    invalid_position_mask = ~df["position"].between(MIN_POSITION, MAX_POSITION)
    invalid_position_count = int(invalid_position_mask.sum())
    df = df.loc[~invalid_position_mask]

    # --- Snapshot size check (report only, do not remove) --------------
    snapshot_sizes = df.groupby(df["date"].dt.date).size()
    incomplete_snapshots = snapshot_sizes[snapshot_sizes != EXPECTED_SNAPSHOT_SIZE]

    # --- Popularity validation (0-100 expected) -------------------------
    df["popularity"] = pd.to_numeric(df["popularity"], errors="coerce")
    invalid_popularity = int((~df["popularity"].between(0, 100)).sum())
    df["popularity"] = df["popularity"].clip(lower=0, upper=100)

    # --- Duration validation --------------------------------------------
    df["duration_ms"] = pd.to_numeric(df["duration_ms"], errors="coerce")
    invalid_duration = int((df["duration_ms"] <= 0).sum())
    # Zero/negative durations are treated as missing rather than dropped,
    # then imputed later in `handle_missing_values`.
    df.loc[df["duration_ms"] <= 0, "duration_ms"] = np.nan

    # --- total_tracks validation -----------------------------------------
    df["total_tracks"] = pd.to_numeric(df["total_tracks"], errors="coerce")
    invalid_total_tracks = int((df["total_tracks"] <= 0).sum())
    df.loc[df["total_tracks"] <= 0, "total_tracks"] = np.nan

    # --- is_explicit standardization --------------------------------------
    df["is_explicit"] = (
        df["is_explicit"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map({"true": True, "false": False, "1": True, "0": False,
              "yes": True, "no": False})
    )
    inconsistent_explicit = int(df["is_explicit"].isna().sum())
    df["is_explicit"] = df["is_explicit"].fillna(False)

    # --- album_type standardization ----------------------------------------
    df["album_type"] = (
        df["album_type"].astype(str).str.strip().str.lower()
    )
    known_album_types = {"single", "album", "compilation"}
    df.loc[~df["album_type"].isin(known_album_types), "album_type"] = "unknown"
    df["album_type"] = df["album_type"].str.title()

    # --- derived duration_min column ---------------------------------------
    df["duration_min"] = df["duration_ms"] / 60000

    rows_after = len(df)

    report.update({
        "rows_before": rows_before,
        "rows_after": rows_after,
        "rows_removed": rows_before - rows_after,
        "invalid_dates_removed": int(invalid_dates),
        "full_duplicate_rows_removed": int(full_duplicates),
        "duplicate_date_position_removed": duplicate_date_position,
        "invalid_position_rows_removed": invalid_position_count,
        "incomplete_snapshot_dates": len(incomplete_snapshots),
        "incomplete_snapshot_detail": incomplete_snapshots.to_dict(),
        "invalid_popularity_values_clipped": invalid_popularity,
        "invalid_duration_values_flagged": invalid_duration,
        "invalid_total_tracks_flagged": invalid_total_tracks,
        "inconsistent_explicit_flags_fixed": inconsistent_explicit,
    })

    return df.reset_index(drop=True), report


# ====================================================================
# 3. MISSING VALUE HANDLING
# ====================================================================

def handle_missing_values(df):
    """
    Identify and impute missing values without introducing unrealistic
    values.

    Numerical columns (duration_ms, duration_min, total_tracks,
    popularity) are imputed using the median. This is more robust to
    the skewed distributions typical of streaming/popularity data than
    the mean.

    Categorical columns (song, artist, album_type) use a meaningful
    "Unknown" placeholder rather than an arbitrary mode, so that
    listeners are never silently reassigned to a real artist/song they
    did not perform.

    album_cover_url keeps valid URLs and replaces missing ones with an
    empty string so the dashboard can check `if url:` safely.

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    df : pd.DataFrame
    missing_value_report : dict
    """
    df = df.copy()
    missing_before = df.isna().sum()

    numeric_cols = ["popularity", "duration_ms", "duration_min", "total_tracks"]
    for col in numeric_cols:
        if df[col].isna().any():
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)

    categorical_cols = ["song", "artist", "album_type"]
    for col in categorical_cols:
        df[col] = df[col].fillna("Unknown")
        df[col] = df[col].replace("", "Unknown")

    df["album_cover_url"] = df["album_cover_url"].fillna("")

    missing_after = df.isna().sum()

    report = {
        "missing_before": missing_before[missing_before > 0].to_dict(),
        "missing_after": missing_after[missing_after > 0].to_dict(),
        "imputation_method": {
            "numeric": "median imputation",
            "categorical": "'Unknown' placeholder",
            "album_cover_url": "empty string (dashboard-safe)",
        },
    }
    return df, report


# ====================================================================
# 4. FEATURE ENGINEERING
# ====================================================================

def compute_dynamic_thresholds(df):
    """
    Compute data-driven thresholds for duration, album size, and
    popularity categories using tercile (33rd/66th percentile) splits.

    Using quantiles of the actual dataset (rather than fixed constants)
    ensures the "Short/Medium/Long" and similar buckets are meaningful
    for this specific playlist's distribution, and are documented here
    for transparency.

    Returns
    -------
    thresholds : dict
    """
    thresholds = {}

    if df["duration_min"].notna().sum() >= 3:
        q1, q2 = df["duration_min"].quantile([1 / 3, 2 / 3])
        thresholds["duration_min_low"] = round(float(q1), 2)
        thresholds["duration_min_high"] = round(float(q2), 2)
    else:
        thresholds["duration_min_low"] = FALLBACK_DURATION_BINS_MIN[1]
        thresholds["duration_min_high"] = FALLBACK_DURATION_BINS_MIN[2]

    if df["total_tracks"].notna().sum() >= 3:
        q1, q2 = df["total_tracks"].quantile([1 / 3, 2 / 3])
        thresholds["album_size_low"] = round(float(q1), 1)
        thresholds["album_size_high"] = round(float(q2), 1)
    else:
        thresholds["album_size_low"] = FALLBACK_ALBUM_SIZE_BINS[1]
        thresholds["album_size_high"] = FALLBACK_ALBUM_SIZE_BINS[2]

    if df["popularity"].notna().sum() >= 3:
        q1, q2 = df["popularity"].quantile([1 / 3, 2 / 3])
        thresholds["popularity_low"] = round(float(q1), 1)
        thresholds["popularity_high"] = round(float(q2), 1)
    else:
        thresholds["popularity_low"] = FALLBACK_POPULARITY_BINS[1]
        thresholds["popularity_high"] = FALLBACK_POPULARITY_BINS[2]

    return thresholds


def engineer_features(df):
    """
    Create all derived analytical columns described in the project
    specification. Every derived column is documented inline.

    Derived columns created
    ------------------------
    duration_min          : duration_ms / 60000 (already present from
                             cleaning step, kept here for completeness)
    duration_category      : Short / Medium / Long, using dataset-tercile
                             thresholds from `compute_dynamic_thresholds`
    rank_tier               : Top 10 / Top 25 / Top 50, based on position
    explicit_label           : "Explicit" / "Clean" readable label
    album_size_category      : Small / Medium / Large, using dataset-tercile
                             thresholds on total_tracks
    popularity_category      : Low / Medium / High Popularity, using
                             dataset-tercile thresholds on popularity
    artist_track_count       : number of tracks by this artist in the dataset
    artist_share_pct         : that artist's share (%) of all tracks in the
                             dataset - a simple concentration measure
    album_track_share_pct    : total_tracks for this row's album relative to
                             the maximum total_tracks observed (0-100%) -
                             a proxy for how "diluted" an album entry is

    Parameters
    ----------
    df : pd.DataFrame
        Cleaned dataframe (post validation & missing-value handling).

    Returns
    -------
    df : pd.DataFrame
    thresholds : dict
        The thresholds used, for display/documentation in the dashboard.
    """
    df = df.copy()
    thresholds = compute_dynamic_thresholds(df)

    # --- A. Duration in minutes (already created in cleaning step) -----
    df["duration_min"] = df["duration_min"].round(2)

    # --- B. Duration category --------------------------------------------
    low, high = thresholds["duration_min_low"], thresholds["duration_min_high"]
    df["duration_category"] = pd.cut(
        df["duration_min"],
        bins=[-np.inf, low, high, np.inf],
        labels=["Short", "Medium", "Long"],
    )

    # --- C. Rank tier -------------------------------------------------------
    df["rank_tier"] = np.select(
        [df["position"] <= 10, df["position"] <= 25],
        ["Top 10", "Top 25"],
        default="Top 50",
    )
    df["rank_tier"] = pd.Categorical(
        df["rank_tier"], categories=["Top 10", "Top 25", "Top 50"], ordered=True
    )

    # --- D. Explicit content flag (readable label) --------------------------
    df["explicit_label"] = df["is_explicit"].map({True: "Explicit", False: "Clean"})

    # --- E. Album size category ------------------------------------------
    low_a, high_a = thresholds["album_size_low"], thresholds["album_size_high"]
    df["album_size_category"] = pd.cut(
        df["total_tracks"],
        bins=[-np.inf, low_a, high_a, np.inf],
        labels=["Small", "Medium", "Large"],
    )

    # --- F. Popularity category ------------------------------------------
    low_p, high_p = thresholds["popularity_low"], thresholds["popularity_high"]
    df["popularity_category"] = pd.cut(
        df["popularity"],
        bins=[-np.inf, low_p, high_p, np.inf],
        labels=["Low Popularity", "Medium Popularity", "High Popularity"],
    )

    # --- G. Artist concentration -------------------------------------------
    artist_counts = df["artist"].value_counts()
    df["artist_track_count"] = df["artist"].map(artist_counts)
    df["artist_share_pct"] = (df["artist_track_count"] / len(df) * 100).round(3)

    # --- H. Album concentration / dilution proxy ----------------------------
    max_tracks = df["total_tracks"].max() if df["total_tracks"].max() > 0 else 1
    df["album_track_share_pct"] = (df["total_tracks"] / max_tracks * 100).round(2)

    return df, thresholds


# ====================================================================
# 5. FULL PIPELINE
# ====================================================================

def run_full_pipeline(file_path):
    """
    Convenience wrapper that runs load -> validate/clean -> impute ->
    engineer, and bundles every report into a single dictionary.

    Returns
    -------
    df : pd.DataFrame or None
    reports : dict
    """
    reports = {}

    df, load_report = load_data(file_path)
    reports["load"] = load_report
    if df is None:
        return None, reports

    df, validation_report = validate_and_clean_data(df)
    reports["validation"] = validation_report

    df, missing_report = handle_missing_values(df)
    reports["missing_values"] = missing_report

    df, thresholds = engineer_features(df)
    reports["thresholds"] = thresholds

    return df, reports


# ====================================================================
# 6. EXPLORATORY DATA ANALYSIS HELPERS
# ====================================================================

def get_kpis(df):
    """Compute headline KPI values for the currently filtered dataframe."""
    if df.empty:
        return {
            "total_tracks": 0, "avg_popularity": 0, "avg_duration_min": 0,
            "explicit_pct": 0, "avg_position": 0, "album_pct": 0,
            "unique_artists": 0, "unique_songs": 0,
        }
    return {
        "total_tracks": len(df),
        "avg_popularity": round(df["popularity"].mean(), 1),
        "avg_duration_min": round(df["duration_min"].mean(), 2),
        "explicit_pct": round(df["is_explicit"].mean() * 100, 1),
        "avg_position": round(df["position"].mean(), 1),
        "album_pct": round((df["album_type"] == "Album").mean() * 100, 1),
        "unique_artists": df["artist"].nunique(),
        "unique_songs": df["song"].nunique(),
    }


def position_distribution(df):
    return df["position"].value_counts().sort_index()


def popularity_distribution_stats(df):
    return df["popularity"].describe()


def duration_distribution_stats(df):
    return df["duration_min"].describe()


def rank_tier_summary(df):
    """
    Aggregate KPI-style metrics per rank tier - used by Module 4
    (Rank-Tier Content Analysis) and Module 11 concentration analysis.
    """
    if df.empty:
        return pd.DataFrame()
    agg = df.groupby("rank_tier", observed=True).agg(
        avg_popularity=("popularity", "mean"),
        avg_duration_min=("duration_min", "mean"),
        explicit_share_pct=("is_explicit", lambda s: s.mean() * 100),
        avg_album_size=("total_tracks", "mean"),
        top_artist_concentration_pct=("artist_share_pct", "max"),
        track_count=("song", "count"),
    ).round(2)
    return agg


def explicit_content_analysis(df):
    """
    Explicit vs clean breakdown: overall share, by rank tier, popularity
    comparison, duration comparison.
    """
    results = {}
    if df.empty:
        return results

    results["overall_share"] = df["explicit_label"].value_counts(normalize=True) * 100
    results["by_rank_tier"] = (
        df.groupby("rank_tier", observed=True)["is_explicit"]
        .mean()
        .mul(100)
        .round(2)
    )
    results["popularity_by_explicit"] = (
        df.groupby("explicit_label", observed=True)["popularity"].mean().round(2)
    )
    results["duration_by_explicit"] = (
        df.groupby("explicit_label", observed=True)["duration_min"].mean().round(2)
    )
    return results


def album_format_analysis(df):
    """Single vs Album vs Compilation representation and impact metrics."""
    results = {}
    if df.empty:
        return results

    results["type_distribution"] = df["album_type"].value_counts(normalize=True) * 100
    results["type_by_rank_tier"] = pd.crosstab(
        df["rank_tier"], df["album_type"], normalize="index"
    ) * 100
    results["popularity_by_type"] = (
        df.groupby("album_type", observed=True)["popularity"].mean().round(2)
    )
    results["duration_by_type"] = (
        df.groupby("album_type", observed=True)["duration_min"].mean().round(2)
    )
    results["size_distribution"] = df["album_size_category"].value_counts(normalize=True) * 100
    return results


def duration_analysis(df):
    """Duration preference analysis across categories, popularity, and rank."""
    results = {}
    if df.empty:
        return results

    results["category_distribution"] = df["duration_category"].value_counts(normalize=True) * 100
    results["popularity_by_category"] = (
        df.groupby("duration_category", observed=True)["popularity"].mean().round(2)
    )
    results["position_by_category"] = (
        df.groupby("duration_category", observed=True)["position"].mean().round(2)
    )
    results["category_by_rank_tier"] = pd.crosstab(
        df["rank_tier"], df["duration_category"], normalize="index"
    ) * 100
    return results


def content_attribute_concentration(df):
    """
    Compare content attributes (explicit share, avg popularity, avg
    duration, album type mix, avg album size, artist concentration)
    across Top 10 / Top 25 / Top 50 to derive a "preferred content
    profile" for the filtered playlist context.
    """
    if df.empty:
        return pd.DataFrame()

    rows = []
    for tier in ["Top 10", "Top 25", "Top 50"]:
        subset = df[df["rank_tier"] == tier]
        if subset.empty:
            continue
        top_artist = (
            subset["artist"].value_counts().idxmax() if not subset.empty else "N/A"
        )
        rows.append({
            "Rank Tier": tier,
            "Explicit Share (%)": round(subset["is_explicit"].mean() * 100, 1),
            "Avg Popularity": round(subset["popularity"].mean(), 1),
            "Avg Duration (min)": round(subset["duration_min"].mean(), 2),
            "Most Common Format": subset["album_type"].mode().iloc[0]
                if not subset["album_type"].mode().empty else "N/A",
            "Avg Album Size": round(subset["total_tracks"].mean(), 1),
            "Top Artist": top_artist,
            "Top Artist Share (%)": round(
                (subset["artist"] == top_artist).mean() * 100, 1
            ),
        })
    return pd.DataFrame(rows)


def datewise_analysis(df):
    """
    Aggregate metrics by snapshot date - used for trend charts in
    Module 7 (Date-wise Analysis). Only meaningful when the filtered
    data spans more than one date.
    """
    if df.empty:
        return pd.DataFrame()

    agg = df.groupby(df["date"].dt.date).agg(
        avg_popularity=("popularity", "mean"),
        avg_duration_min=("duration_min", "mean"),
        explicit_share_pct=("is_explicit", lambda s: s.mean() * 100),
        album_share_pct=("album_type", lambda s: (s == "Album").mean() * 100),
        single_share_pct=("album_type", lambda s: (s == "Single").mean() * 100),
        track_count=("song", "count"),
    ).round(2)
    agg.index.name = "date"
    return agg


def artist_concentration_analysis(df, top_n=15):
    """Top artists by track frequency and their share of the filtered data."""
    if df.empty:
        return pd.DataFrame()
    counts = df["artist"].value_counts().head(top_n)
    share = (counts / len(df) * 100).round(2)
    return pd.DataFrame({"Artist": counts.index, "Track Count": counts.values,
                          "Share of Playlist (%)": share.values})


def album_structure_impact(df):
    """
    Analyze relationship between album structure (total_tracks,
    album_type) and popularity/position, including correlation stats.
    """
    results = {}
    if df.empty or len(df) < 3:
        results["correlation_note"] = "Insufficient data for correlation analysis."
        return results

    corr_pop, p_pop = stats.spearmanr(df["total_tracks"], df["popularity"])
    corr_pos, p_pos = stats.spearmanr(df["total_tracks"], df["position"])

    results["total_tracks_vs_popularity"] = {"spearman_r": round(corr_pop, 3), "p_value": round(p_pop, 4)}
    results["total_tracks_vs_position"] = {"spearman_r": round(corr_pos, 3), "p_value": round(p_pos, 4)}
    results["by_size_category"] = (
        df.groupby("album_size_category", observed=True)
        .agg(avg_popularity=("popularity", "mean"), avg_position=("position", "mean"),
             track_count=("song", "count"))
        .round(2)
    )
    return results


def duration_vs_popularity_correlation(df):
    """Pearson/Spearman correlation between duration and popularity/position."""
    if df.empty or len(df) < 3:
        return None
    pearson_r, pearson_p = stats.pearsonr(df["duration_min"], df["popularity"])
    spearman_r, spearman_p = stats.spearmanr(df["position"], df["duration_min"])
    return {
        "duration_popularity_pearson_r": round(pearson_r, 3),
        "duration_popularity_pearson_p": round(pearson_p, 4),
        "duration_position_spearman_r": round(spearman_r, 3),
        "duration_position_spearman_p": round(spearman_p, 4),
    }


def generate_dynamic_insights(df):
    """
    Generate plain-language, data-driven insight strings from the
    currently filtered dataframe. No conclusion is hard-coded - every
    statement is computed from `df` at call time.
    """
    insights = []
    if df.empty:
        return ["No data available for the selected filters."]

    fmt_counts = df["album_type"].value_counts()
    if not fmt_counts.empty:
        insights.append(
            f"The most common release format is **{fmt_counts.idxmax()}** "
            f"({fmt_counts.max() / len(df) * 100:.1f}% of filtered tracks)."
        )

    dur_counts = df["duration_category"].value_counts()
    if not dur_counts.empty:
        insights.append(
            f"**{dur_counts.idxmax()}**-length songs are the most common duration "
            f"category ({dur_counts.max() / len(df) * 100:.1f}% of tracks)."
        )

    explicit_pct = df["is_explicit"].mean() * 100
    insights.append(
        f"Explicit content makes up **{explicit_pct:.1f}%** of the filtered tracks; "
        f"clean content makes up {100 - explicit_pct:.1f}%."
    )

    tier_pop = df.groupby("rank_tier", observed=True)["popularity"].mean()
    if not tier_pop.empty:
        best_tier = tier_pop.idxmax()
        insights.append(
            f"**{best_tier}** shows the highest average popularity score "
            f"({tier_pop.max():.1f}) among rank tiers in the current filter."
        )

    artist_counts = df["artist"].value_counts()
    if not artist_counts.empty:
        insights.append(
            f"**{artist_counts.idxmax()}** is the most represented artist, "
            f"appearing {artist_counts.max()} time(s) "
            f"({artist_counts.max() / len(df) * 100:.1f}% of filtered tracks)."
        )

    album_type_mode = df["album_type"].mode()
    avg_size = df["total_tracks"].mean()
    if not album_type_mode.empty:
        insights.append(
            f"The dominant album structure is **{album_type_mode.iloc[0]}** format "
            f"with an average of {avg_size:.1f} tracks per album."
        )

    return insights


def get_column_display_names():
    """
    Mapping from raw internal column names to user-friendly display
    names, used by app.py so no internal/technical field names leak
    into the dashboard tables.
    """
    return {
        "date": "Date",
        "position": "Position",
        "song": "Song",
        "artist": "Artist",
        "popularity": "Popularity",
        "duration_min": "Duration (min)",
        "album_type": "Album Type",
        "total_tracks": "Album Size",
        "explicit_label": "Content",
        "rank_tier": "Rank Tier",
        "duration_category": "Duration Category",
        "album_size_category": "Album Size Category",
        "popularity_category": "Popularity Category",
        "artist_share_pct": "Artist Share (%)",
    }


def prepare_display_table(df, columns=None):
    """
    Return a display-ready copy of df with renamed, user-friendly
    columns and internal/technical fields dropped.
    """
    if columns is None:
        columns = [
            "date", "position", "song", "artist", "popularity",
            "duration_min", "album_type", "total_tracks", "explicit_label",
            "rank_tier",
        ]
    display_df = df[columns].copy()
    if "date" in display_df.columns:
        display_df["date"] = display_df["date"].dt.strftime("%Y-%m-%d")
    display_df = display_df.rename(columns=get_column_display_names())
    return display_df


# ====================================================================
# 7. STANDALONE EXECUTION - AUTO-SAVE PROCESSED DATA
# ====================================================================

def process_and_save(input_path=DEFAULT_INPUT_PATH, output_path=DEFAULT_OUTPUT_PATH):
    """
    Run the full pipeline on `input_path` and automatically write the
    cleaned, feature-engineered dataset to `output_path` as a CSV.

    This is the function executed when the module is run directly
    (`python data_processing.py`), so the processed dataset is
    regenerated and saved every time the pipeline logic changes -
    no separate script or manual export step required.

    Parameters
    ----------
    input_path : str
        Path to the raw playlist CSV.
    output_path : str
        Path where the cleaned/engineered CSV will be written.

    Returns
    -------
    df : pd.DataFrame or None
        The processed dataframe, or None if the pipeline failed.
    reports : dict
        All reports produced by the pipeline stages.
    """
    print(f"Loading and processing '{input_path}' ...")
    df, reports = run_full_pipeline(input_path)

    if df is None:
        print("Pipeline failed - no output file was written.")
        print(f"Reason: {reports['load']['message']}")
        return None, reports

    df.to_csv(output_path, index=False)

    print(f"Loaded rows:                {reports['load']['rows_loaded']:,}")
    print(f"Rows after cleaning:        {reports['validation']['rows_after']:,}")
    print(f"Rows removed (dupes/etc.):  {reports['validation']['rows_removed']:,}")
    print(f"Feature columns added:      {len(df.columns) - len(REQUIRED_COLUMNS)}")
    print(f"Thresholds used:            {reports['thresholds']}")
    print(f"Processed data saved to:    '{output_path}'  ({df.shape[0]:,} rows x {df.shape[1]} cols)")

    return df, reports


if __name__ == "__main__":
    import sys

    in_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT_PATH
    out_path = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUTPUT_PATH
    process_and_save(in_path, out_path)